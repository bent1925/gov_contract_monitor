"""Publish an allowlisted, metadata-only snapshot of recent public notices."""
import argparse
from datetime import datetime, timedelta, timezone
import json
import os
from pathlib import Path
import re
import sys

from .api import Client, APIError
from .model import Notice, parse_date, read_notices
from .screen import assess, BIDDABLE

DEFAULT_PROFILE = Path("examples/profile.json")

def clean(value, size=350):
    # Metadata is public, but avoid republishing direct contact strings and URLs.
    value = str(value or "")
    value = re.sub(r"\b[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}\b", "[email omitted]", value)
    value = re.sub(r"https?://\S+", "[link omitted]", value)
    return " ".join(value.split())[:size]

def build_snapshot(notices, profile, now, start, end):
    unique = {n.notice_id:n for n in notices if n.notice_id}
    records = []
    excluded = {"not_solicitation": 0, "inactive": 0, "expired": 0, "invalid_id": 0}
    for original in unique.values():
        if not original.url:
            excluded["invalid_id"] += 1
            continue
        if original.notice_type.lower().strip() not in BIDDABLE:
            excluded["not_solicitation"] += 1
            continue
        if original.active.lower() in {"no", "false", "inactive", "archived"}:
            excluded["inactive"] += 1
            continue
        deadline = parse_date(original.deadline)
        if deadline and deadline <= now:
            excluded["expired"] += 1
            continue
        # Create a *new* object from explicitly selected public metadata;
        # never serialize original notices, contacts, descriptions or attachment URLs.
        n = Notice(
            notice_id=original.notice_id, title=clean(original.title),
            solicitation=clean(original.solicitation,100), agency=clean(original.agency),
            notice_type=clean(original.notice_type,80), posted=clean(original.posted,40),
            deadline=clean(original.deadline,40), naics=clean(original.naics,15),
            psc=clean(original.psc,15), set_aside=clean(original.set_aside,40),
            set_aside_description=clean(original.set_aside_description,120),
            active=clean(original.active,20), state=clean(original.state,30),
            country=clean(original.country,40), attachments_present=original.attachments_present)
        a = assess(n, profile, now)
        if a.status == "EXCLUDE":
            fit = "outside profile"
        else:
            fit = "investigate"
        records.append({
            "id":n.notice_id, "title":n.title, "agency":n.agency, "solicitation":n.solicitation,
            "notice_type":n.notice_type, "posted":n.posted, "deadline":n.deadline,
            "naics":n.naics, "psc":n.psc, "set_aside":n.set_aside,
            "set_aside_description":n.set_aside_description, "active":n.active,
            "state":n.state, "country":n.country, "attachments_present":n.attachments_present,
            "fit":fit, "priority":a.priority, "reasons":a.reasons, "blockers":a.blockers,
            "unknowns":a.unknowns, "cues":a.cues})
    records.sort(key=lambda r:(r["fit"]!="investigate",-r["priority"],r["id"]))
    return {"schema_version":1,"status":"live","source":"SAM.gov public Opportunities API",
        "generated_at":now.isoformat(),"posted_from":start.isoformat(),"posted_to":end.isoformat(),
        "fetched":len(notices),"unique":len(unique),"displayed":len(records),
        "investigate":sum(r["fit"]=="investigate" for r in records),"excluded":excluded,
        "profile":{"name":"First-time commercial supplies entrant",
                   "min_bid_days":profile.get("min_bid_days",5),
                   "preferred_psc_prefixes":profile.get("preferred_psc_prefixes",[]),
                   "preferred_naics":profile.get("preferred_naics",[]),
                   "confirmed_set_asides":profile.get("confirmed_set_asides",[])},
        "records":records}

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--days",type=int,default=3)
    p.add_argument("--budget",type=int,default=8)
    p.add_argument("--out",type=Path,default=Path("public/data/latest.json"))
    p.add_argument("--profile",type=Path,default=DEFAULT_PROFILE)
    args=p.parse_args(argv)
    key=os.environ.get("SAM_API_KEY")
    if not key:
        print("Set SAM_API_KEY; no request made.",file=sys.stderr)
        return 1
    if not 0 <= args.days <= 30 or not 1 <= args.budget <= 8:
        print("Use 0–30 days and a request budget of 1–8.",file=sys.stderr)
        return 1
    try:
        now=datetime.now(timezone.utc)
        end=now.date()
        start=end-timedelta(days=args.days)
        client=Client(key,request_budget=args.budget)
        raw=client.search(start,end)
        # Never publish a partial page pull or an unexplained empty replacement.
        if not raw:
            raise ValueError("empty")
        notices=[Notice.from_record(row) for row in raw]
        profile=json.loads(args.profile.read_text())
        snapshot=build_snapshot(notices,profile,now,start,end)
        payload=json.dumps(snapshot,ensure_ascii=True,separators=(",",":"))
        if key in payload:
            raise ValueError("credential")
        args.out.parent.mkdir(parents=True,exist_ok=True)
        tmp=args.out.with_suffix(".tmp")
        tmp.write_text(payload+"\n",encoding="utf-8")
        tmp.replace(args.out)
        print(f"Published {snapshot['displayed']} current solicitation-type records from {snapshot['fetched']} notices; {snapshot['investigate']} profile leads. Requests used: {client.calls}.")
        return 0
    except APIError as e:
        print(f"Refresh failed; prior snapshot unchanged: {e}",file=sys.stderr)
    except Exception:
        print("Refresh failed; prior snapshot unchanged. Review data shape and configuration.",file=sys.stderr)
    return 1

if __name__=="__main__":
    raise SystemExit(main())
