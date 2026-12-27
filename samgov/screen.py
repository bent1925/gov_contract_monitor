"""Explainable screening: rank review candidates, never imply certified eligibility."""
from dataclasses import dataclass, asdict
from datetime import datetime, timezone
import math
import re
from .model import parse_date

BIDDABLE = {"solicitation", "combined synopsis/solicitation", "combined synopsis solicitation", "o", "k"}

# Conservative cues only; regex matches require a human to check context, negation and clauses.
RISK_CUES = {
    "security or clearance": r"\b(?:security clearance|secret clearance|top secret|facility clearance|classified information|CUI)\b",
    "special qualification": r"\b(?:licensed contractor|professional engineer|bonding|performance bond|bid bond|FDA approval|ISO 9001|authorized distributors?|authorized resellers?|authorization to resell|brand.name requirement)\b",
    "experience requirement": r"\b(?:past performance|years of experience|similar contracts)\b",
    "origin / manufacturer rules": r"\b(?:Buy American|Trade Agreements Act|domestic end product|nonmanufacturer rule|country of origin|small business manufacturer)\b|52\.219-33",
    "subcontracting restriction": r"\b(?:limitations on subcontracting|self-performance|self perform)\b|52\.219-14",
    "possible sole source": r"\b(?:sole.source|intent to award to|only one responsible source)\b",
    "out-of-scope / controlled goods": r"\b(?:weapons?|ammunition|firearms?|explosives?|controlled substances|hazardous materials|military equipment)\b",
}
# Score intentionally has no empirical probability interpretation.
def _set(x):
    return {str(a).upper() for a in x}

@dataclass
class Assessment:
    notice_id: str
    status: str
    priority: int
    reasons: list
    blockers: list
    unknowns: list
    cues: list
    evidence: list

def assess(n, profile, now=None):
    now = now or datetime.now(timezone.utc)
    reasons, blockers, unknowns, cues, evidence = [], [], [], [], []
    score = 0
    # Explicit contradictions exclude; missing facts demand review.
    if n.notice_type.strip().lower() not in BIDDABLE:
        blockers.append("Not an open solicitation type; may be research, an award, or a forecast.")
    if n.active.lower() in {"no", "false", "inactive", "archived"}:
        blockers.append("Notice marked inactive or archived.")
    elif n.active.lower() not in {"yes", "true", "active"}:
        unknowns.append("Active status not supplied; verify notice.")
    deadline = parse_date(n.deadline)
    if not deadline:
        unknowns.append("Response deadline absent/unparseable.")
    elif deadline <= now:
        blockers.append("Response deadline has passed (verify time zone).")
    else:
        days = (deadline-now).total_seconds() / 86400
        if days < profile.get("min_bid_days", 5):
            blockers.append(f"Only {days:.1f} days to respond; below configured minimum.")
        else:
            score += 20
            reasons.append(f"At least {profile.get('min_bid_days',5)} days to prepare.")
    if not profile.get("registered", False):
        unknowns.append("Active SAM All Awards registration not confirmed; research only until eligibility is verified.")
    aside = n.set_aside.strip().upper()
    if aside:
        if aside in _set(profile.get("confirmed_set_asides", [])):
            score += 10
            reasons.append("Set-aside code present in self-reported profile; verify size and program eligibility.")
        elif aside in {"NONE", "N/A", "UNRESTRICTED", "NO SET ASIDE USED"}:
            reasons.append("Notice indicates no set-aside; verify solicitation.")
        else:
            blockers.append(f"Set-aside {aside} is not confirmed in profile.")
    elif n.set_aside_description and n.set_aside_description.lower() not in {"none", "no set aside used", "unrestricted", "n/a"}:
        unknowns.append("Set-aside description supplied without code; verify eligibility.")
    else:
        unknowns.append("No set-aside code supplied; verify whether unrestricted.")
    if n.country and n.country.upper() not in _set(profile.get("countries", ["USA", "US", "UNITED STATES"])):
        blockers.append(f"Place of performance country {n.country} outside profile.")
    if n.state and profile.get("states") and n.state.upper() not in _set(profile["states"]):
        blockers.append(f"Place of performance {n.state} outside configured service area.")
    if not n.state and not n.country:
        unknowns.append("Place of performance missing; verify shipping/service location.")
    # PSC numeric prefixes generally identify supply classes; no assumptions from NAICS alone.
    psc_match = any(n.psc.upper().startswith(str(p).upper()) for p in profile.get("preferred_psc_prefixes", []) if str(p))
    if psc_match:
        score += 30
        reasons.append(f"Preferred PSC category ({n.psc}).")
    if n.naics and n.naics in profile.get("preferred_naics", []):
        score += 20
        reasons.append(f"Preferred NAICS category ({n.naics}).")
    corpus = f"{n.title}\n{n.description}"
    matches = [k for k in profile.get("keywords", []) if k and re.search(r"(?<!\w)"+re.escape(k)+r"(?!\w)", corpus, re.I)]
    if matches:
        score += min(30, 10*len(matches))
        reasons.append("Matched keywords: " + ", ".join(matches))
    if not (psc_match or matches or n.naics in profile.get("preferred_naics", [])):
        blockers.append("No match to selected capability/category; outside this profile's discovery scope.")
    for name, pattern in RISK_CUES.items():
        match = re.search(pattern, corpus, re.I)
        if match:
            cues.append(name)
            evidence.append(f"{name}: '{match.group(0)}'")
    if "out-of-scope / controlled goods" in cues:
        blockers.append("Controlled or hazardous goods cue; outside prototype scope.")
    if "possible sole source" in cues:
        unknowns.append("Possible noncompetitive acquisition; inspect notice before pursuing.")
    if not n.description:
        unknowns.append("Description not loaded; scope and requirements unverified.")
    if n.attachments_present:
        unknowns.append("Attachments not analyzed; review latest solicitation and amendments.")
    if cues:
        unknowns.append("Risk cues detected; verify applicability and ability to comply.")
    unknowns.append("No verified supplier/fulfillment plan or pricing from notice metadata alone.")
    status = "EXCLUDE" if blockers else ("REVIEW" if cues or not n.description or score < 50 else "SHORTLIST")
    return Assessment(n.notice_id, status, min(100, score), reasons, blockers, unknowns, cues, evidence)

def economics(row, cash_limit, stress_rate=0.15):
    """User-supplied scenario only; assumes all fulfillment costs paid before receipt.
    Separate bid cost incurred regardless of award. No win-rate or price inferred."""
    fields = ("quantity", "unit_cost", "shipping", "labor", "other", "bid_price", "bid_cost")
    if not row:
        return {"status": "UNPRICED"}
    if not all(k in row and row[k] is not None for k in fields) or not str(row.get("source", "")).strip():
        return {"status": "INCOMPLETE", "reason": "All inputs and a sourcing/reference note are required."}
    try:
        q, unit, shipping, labor, other, price, bid_cost = (float(row[k]) for k in fields)
        if not all(math.isfinite(x) and x >= 0 for x in (q,unit,shipping,labor,other,price,bid_cost)) or q <= 0 or price <= 0:
            raise ValueError
        if cash_limit is not None and (not math.isfinite(cash_limit) or cash_limit < 0):
            raise ValueError
        if not math.isfinite(stress_rate) or stress_rate < 0:
            raise ValueError
    except (TypeError, ValueError):
        return {"status": "INCOMPLETE", "reason": "Invalid scenario inputs."}
    delivery = q*unit + shipping + labor + other
    total = delivery + bid_cost
    stressed = delivery*(1+stress_rate) + bid_cost
    profit = price-total
    return {
        "status": "CASH_LIMIT_EXCEEDED" if cash_limit is not None and stressed > cash_limit else ("NEGATIVE_STRESS_PROFIT" if price < stressed else "SCENARIO_ONLY"),
        "source": row["source"], "bid_price": round(price,2),
        "upfront_cash_assumption": round(total,2), "stressed_cash_assumption": round(stressed,2),
        "profit_if_awarded": round(profit,2), "margin_if_awarded_pct": round(profit/price*100,1),
        "stress_profit_if_awarded": round(price-stressed,2),
        "minimum_break_even_bid": round(total,2), "loss_if_not_awarded": round(bid_cost,2),
        "break_even_win_probability_pct": round(bid_cost/(price-delivery)*100,1) if price > delivery and price >= total else None,
        "stress_rate": stress_rate,
    }
