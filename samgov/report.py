"""Local, portable review dossier. Escapes all notice text and does not execute it."""
from dataclasses import asdict
from html import escape
from pathlib import Path
import json
import csv

def esc(value):
    return escape(str(value), quote=True)

def write_report(rows, directory, label, generated):
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    records = []
    for n, a, e in rows:
        records.append({"notice": asdict(n), "notice_url": n.url, "screen": asdict(a), "economics": e})
    (directory/"report.json").write_text(json.dumps({"label": label, "generated_at": generated, "records": records}, indent=2), encoding="utf-8")
    # Protect spreadsheet users from formula injection in externally sourced text.
    def cell(v):
        s = str(v)
        return "'" + s if s.lstrip().startswith(("=", "+", "-", "@")) else s
    with (directory/"report.csv").open("w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["status", "priority", "title", "source", "notice_id", "deadline", "PSC", "NAICS", "set_aside", "agency", "economics", "profit_if_awarded", "stressed_cash", "blockers", "unknowns", "url"])
        for n,a,e in rows:
            w.writerow([cell(v) for v in [a.status,a.priority,n.title,n.source,n.notice_id,n.deadline,n.psc,n.naics,n.set_aside,n.agency,e["status"],e.get("profit_if_awarded",""),e.get("stressed_cash_assumption",""),"; ".join(a.blockers),"; ".join(a.unknowns),n.url]])
    counts = {s: sum(a.status == s for _,a,_ in rows) for s in ("SHORTLIST","REVIEW","EXCLUDE")}
    cards = []
    for n,a,e in rows:
        title = f'<a href="{esc(n.url)}" target="_blank" rel="noopener noreferrer">{esc(n.title)}</a>' if n.url else esc(n.title)
        def bullets(items):
            return "<ul>" + "".join(f"<li>{esc(x)}</li>" for x in items) + "</ul>" if items else "—"
        econ = '<p>Not priced. Obtain a compliant supplier quote, delivery costs and a proposed bid price.</p>'
        if e["status"] not in {"UNPRICED", "INCOMPLETE"}:
            def money(k):
                return f'${e[k]:,.2f}'
            econ = f'''<dl class="metrics"><div><dt>Bid scenario</dt><dd>{money("bid_price")}</dd></div><div><dt>Profit if awarded</dt><dd>{money("profit_if_awarded")}</dd></div><div><dt>Stressed upfront cash</dt><dd>{money("stressed_cash_assumption")}</dd></div><div><dt>Stress profit</dt><dd>{money("stress_profit_if_awarded")}</dd></div></dl><p>{esc(e["status"])} · {esc(e["source"])}. <strong>Scenario only, not an expected return or verified quote.</strong></p>'''
        elif e["status"] == "INCOMPLETE":
            econ = f'<p>{esc(e.get("reason","Incomplete scenario"))}</p>'
        cards.append(f'''<article data-status="{a.status}"><div class="top"><div><span class="tag {a.status.lower()}">{a.status}</span><h2>{title}</h2><p>{esc(n.agency or "Agency unknown")} · {esc(n.source)}</p></div><div class="priority">{a.priority}<small>discovery points</small></div></div><div class="meta"><span>Due: <b>{esc(n.deadline or "?")}</b></span><span>PSC: <b>{esc(n.psc or "?")}</b></span><span>NAICS: <b>{esc(n.naics or "?")}</b></span><span>Set-aside: <b>{esc(n.set_aside or "?")}</b></span><span>Location: <b>{esc(' '.join([n.state,n.country]).strip() or "?")}</b></span></div><div class="columns"><section><h3>Why this surfaced</h3>{bullets(a.reasons)}<h3>Exclusions</h3>{bullets(a.blockers)}</section><section><h3>Unverified / review next</h3>{bullets(a.unknowns)}{bullets(a.evidence)}</section></div><details><summary>Fulfillment economics</summary>{econ}</details><details><summary>Notice description</summary><p class="description">{esc(n.description or "Not loaded. Read the official notice and attachments.")}</p></details></article>''')
    doc = f'''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>SAM.gov opportunity screen</title><style>
    :root{{--ink:#192827;--sub:#52605e;--line:#d8e0dd;--paper:#f1f5f3;--green:#176348}}*{{box-sizing:border-box}}body{{margin:0;background:var(--paper);font:15px/1.5 system-ui,sans-serif;color:var(--ink)}}main{{max-width:1120px;padding:44px 24px;margin:auto}}h1{{font-size:clamp(30px,5vw,48px);letter-spacing:-.05em;line-height:1.05;margin:8px 0 12px}}h2{{font-size:21px;margin:8px 0 3px;line-height:1.25}}h3{{font-size:13px;text-transform:uppercase;letter-spacing:.07em;margin:16px 0 5px;color:var(--sub)}}p{{color:var(--sub);margin:6px 0}}a{{color:var(--green)}}header{{margin-bottom:25px}}.eyebrow{{color:var(--green);font-weight:650;font-size:12px;text-transform:uppercase;letter-spacing:.12em}}.counts,.metrics{{display:grid;grid-template-columns:repeat(auto-fit,minmax(130px,1fr));gap:12px;margin:22px 0}}.counts div,.metrics div{{background:white;border:1px solid var(--line);border-radius:10px;padding:13px 16px}}.counts strong{{font-size:30px;display:block}}.counts small,dt{{color:var(--sub)}}dd{{margin:5px 0;font-weight:700;font-size:20px}}.controls{{display:flex;flex-wrap:wrap;gap:10px;align-items:end;margin:20px 0}}label{{display:grid;gap:4px;font-size:13px;font-weight:600}}input,select{{font:inherit;border:1px solid #9caaa6;border-radius:7px;padding:10px;background:white;max-width:100%}}article{{background:white;border:1px solid var(--line);border-radius:12px;margin:12px 0;padding:22px}}article[hidden]{{display:none}}.top{{display:flex;justify-content:space-between;gap:15px}}.tag{{border-radius:4px;font-size:11px;font-weight:700;letter-spacing:.06em;padding:3px 7px}}.shortlist{{background:#dceee3;color:#176348}}.review{{background:#fbefcc;color:#73531b}}.exclude{{background:#ede8e4;color:#644b43}}.priority{{font-size:30px;font-weight:700;text-align:right;line-height:1.1;min-width:100px}}.priority small{{display:block;font-size:11px;color:var(--sub);font-weight:400}}.meta{{display:flex;flex-wrap:wrap;gap:8px 18px;padding:12px 0;border-block:1px solid var(--line);margin:14px 0;color:var(--sub);font-size:13px}}.columns{{display:grid;grid-template-columns:1fr 1fr;gap:20px}}ul{{padding-left:18px;margin:5px 0}}li{{margin:5px 0}}summary{{cursor:pointer;font-weight:650}}details{{border-top:1px solid var(--line);margin-top:16px;padding-top:11px}}.description{{white-space:pre-wrap;overflow-wrap:anywhere}}.banner{{border-left:4px solid var(--green);padding:10px 14px;background:#e5efe9;margin:15px 0}}@media(max-width:620px){{.columns{{grid-template-columns:1fr}}article{{padding:15px}}.priority{{min-width:70px;font-size:24px}}}}
    </style></head><body><main><header><div class="eyebrow">Opportunity discovery · prototype</div><h1>What could we actually fulfill?</h1><p>{esc(label)} · evaluated {esc(generated)}</p><div class="banner">Shortlist is a research lead, not a finding of eligibility, a bid instruction, or a prediction of success. Read the original solicitation, confirm qualification and collect real quotes.</div></header>
    <div class="counts"><div><small>Shortlist</small><strong>{counts["SHORTLIST"]}</strong></div><div><small>Needs review</small><strong>{counts["REVIEW"]}</strong></div><div><small>Excluded</small><strong>{counts["EXCLUDE"]}</strong></div></div>
    <div class="controls"><label>Screen status<select id="status"><option value="ALL">All notices</option><option>SHORTLIST</option><option>REVIEW</option><option>EXCLUDE</option></select></label><label>Search notices<input id="query" type="search" placeholder="Title, category, agency…"></label><p id="count" aria-live="polite"></p></div>
    <section id="results">{''.join(cards)}</section><p id="empty" hidden>No notices match the current filters.</p></main><script>const status=document.querySelector('#status'),query=document.querySelector('#query'),items=[...document.querySelectorAll('article')];function filter(){{let n=0;for(const item of items){{item.hidden=(status.value!=='ALL' && status.value!==item.dataset.status)||!item.textContent.toLowerCase().includes(query.value.toLowerCase());if(!item.hidden)n++;}}document.querySelector('#count').textContent=n+' shown';document.querySelector('#empty').hidden=n!==0;}}status.addEventListener('change',filter);query.addEventListener('input',filter);filter();</script></body></html>'''
    (directory/"report.html").write_text(doc,encoding="utf-8")
