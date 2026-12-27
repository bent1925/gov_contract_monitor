"""One-request live API smoke check; no notice contents or credentials are printed."""
from datetime import datetime, timedelta, timezone
import os
import sys

from .api import Client, ENDPOINT, APIError
from .model import Notice


def check(key, today=None, client_factory=Client):
    if not key:
        print("SAM_API_KEY is not configured. No request sent.", file=sys.stderr)
        return 1
    today = today or datetime.now(timezone.utc).date()
    try:
        client = client_factory(key, request_budget=1)
        response = client.get(ENDPOINT, {
            "postedFrom": (today - timedelta(days=7)).strftime("%m/%d/%Y"),
            "postedTo": today.strftime("%m/%d/%Y"),
            "limit": 1,
            "offset": 0,
        })
        if not isinstance(response, dict):
            raise ValueError("response")
        total = int(response["totalRecords"])
        rows = response["opportunitiesData"]
        if not isinstance(rows, list) or not rows or total < 1:
            print("No notice returned; live ingestion not yet verified.", file=sys.stderr)
            return 1
        notice = Notice.from_record(rows[0])
        if not notice.notice_id or not notice.title:
            raise ValueError("notice")
    except APIError as exc:
        # Client error messages are sanitized; pass neither request URL nor response body.
        print(f"API check failed: {exc}", file=sys.stderr)
        return 1
    except Exception:
        print("API check failed: unexpected response or parsing error.", file=sys.stderr)
        return 1
    print(f"SAM.gov connection verified. {total:,} matching records; one sample parsed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(check(os.environ.get("SAM_API_KEY")))
