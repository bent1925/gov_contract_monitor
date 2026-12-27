import argparse
from datetime import date, datetime, timedelta, timezone
import json
import os
from pathlib import Path
import sys
from .api import Client, APIError
from .model import Notice, read_notices
from .screen import assess, economics
from .store import load, save
from .report import write_report

def get_json(path):
    return json.loads(Path(path).read_text())

def main(argv=None):
    parser = argparse.ArgumentParser(description="Evidence-first SAM.gov opportunity screening")
    sub = parser.add_subparsers(dest="command", required=True)
    ingest = sub.add_parser("import", help="Import a local authorized public CSV or JSON extract")
    ingest.add_argument("file")
    ingest.add_argument("--db", default="local/notices.sqlite")
    refresh = sub.add_parser("refresh", help="Fetch a posted-date window from the official API")
    refresh.add_argument("--db", default="local/notices.sqlite")
    refresh.add_argument("--days", type=int, default=3, help="Days back from current UTC date; includes today")
    refresh.add_argument("--start", type=date.fromisoformat)
    refresh.add_argument("--end", type=date.fromisoformat)
    refresh.add_argument("--budget", type=int, default=10, help="Maximum API calls for this run, not daily authorization")
    refresh.add_argument("--describe", type=int, default=0, help="Fetch descriptions for up to N best preliminary candidates within budget")
    refresh.add_argument("--profile", default="examples/profile.json")
    report = sub.add_parser("report", help="Build HTML, JSON, and CSV review dossiers")
    report.add_argument("--db", default="local/notices.sqlite")
    report.add_argument("--profile", default="examples/profile.json")
    report.add_argument("--costs", help="Optional JSON mapping of notice IDs to user-entered economics")
    report.add_argument("--out", default="out")
    report.add_argument("--as-of", help="ISO timestamp for reproducible testing, default now")
    demo = sub.add_parser("demo", help="Build dossier from explicitly synthetic examples (no API key)")
    demo.add_argument("--out", default="out/demo")
    args = parser.parse_args(argv)
    try:
        if args.command == "import":
            records = read_notices(args.file)
            save(args.db, records)
            print(f"Imported {len(records)} rows into {args.db}.")
        elif args.command == "refresh":
            if not 0 <= args.days <= 365 or args.describe < 0:
                raise ValueError("--days must be 0–365; --describe must be nonnegative")
            end = args.end or datetime.now(timezone.utc).date()
            start = args.start or end - timedelta(days=args.days)
            client = Client(os.environ.get("SAM_API_KEY"), args.budget)
            rows = [Notice.from_record(row) for row in client.search(start,end)]
            # Save the complete metadata pull first; description failure never invalidates it.
            save(args.db, rows)
            if args.describe:
                profile = get_json(args.profile)
                candidates = [n for n in rows if n.description_url and not n.description and assess(n,profile).status != "EXCLUDE"]
                candidates.sort(key=lambda n: assess(n,profile).priority, reverse=True)
                for n in candidates[:args.describe]:
                    if client.calls >= client.budget:
                        print("Description enrichment stopped at call budget.", file=sys.stderr)
                        break
                    try:
                        n.description = client.describe(n)
                        if n.description:
                            save(args.db,[n])
                    except APIError as err:
                        print(f"Description enrichment stopped: {err}",file=sys.stderr)
                        break
            print(f"Fetched {len(rows)} notice rows using {client.calls} API calls; upserted into {args.db}.")
        else:
            is_demo = args.command == "demo"
            profile = get_json("examples/profile.json" if is_demo else args.profile)
            notices = read_notices("examples/notices.json", "SYNTHETIC demo; not real procurement") if is_demo else load(args.db)
            costs = get_json("examples/costs.json") if is_demo else (get_json(args.costs) if args.costs else {})
            now = datetime.fromisoformat("2026-12-26T12:00:00+00:00") if is_demo else (datetime.fromisoformat(args.as_of.replace("Z","+00:00")) if args.as_of else datetime.now(timezone.utc))
            if now.tzinfo is None:
                now = now.replace(tzinfo=timezone.utc)
            rows = [(n, assess(n,profile,now), economics(costs.get(n.notice_id), profile.get("cash_limit"), profile.get("stress_rate",0.15))) for n in notices]
            for _, screening, cost in rows:
                if cost["status"] == "CASH_LIMIT_EXCEEDED":
                    screening.blockers.append("Stressed upfront cash exceeds configured limit in the user-supplied scenario.")
                    screening.status = "EXCLUDE"
                elif cost["status"] == "NEGATIVE_STRESS_PROFIT" and screening.status != "EXCLUDE":
                    screening.unknowns.append("Proposed price does not cover stressed costs in the user-supplied scenario.")
                    screening.status = "REVIEW"
            order = {"SHORTLIST":0,"REVIEW":1,"EXCLUDE":2}
            rows.sort(key=lambda r: (order[r[1].status], -r[1].priority,r[0].notice_id))
            label = "SYNTHETIC DEMO — fictional notices, profile and prices" if is_demo else "Local notice cache — may be stale; verify current SAM.gov record"
            write_report(rows,args.out,label,now.isoformat())
            print(f"{len(rows)} notices • " + ", ".join(f"{s}: {sum(a.status==s for _,a,_ in rows)}" for s in order))
            print(f"Open {args.out}/report.html (JSON and CSV also written).")
    except (APIError, ValueError, OSError) as err:
        print(f"Error: {err}",file=sys.stderr)
        return 1
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
