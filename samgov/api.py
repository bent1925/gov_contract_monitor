"""Bounded client for GSA's documented public Opportunities API, not web scraping."""
import json
import time
from urllib.parse import urlencode
from urllib.request import Request, urlopen, build_opener, HTTPRedirectHandler
from urllib.error import HTTPError, URLError

ENDPOINT = "https://api.sam.gov/opportunities/v2/search"

class APIError(RuntimeError):
    pass

class NoRedirect(HTTPRedirectHandler):
    # Never allow the key-bearing request to follow a different destination.
    def redirect_request(self, *args, **kwargs):
        return None

class Client:
    def __init__(self, key, request_budget=10, timeout=30, opener=None):
        if not key:
            raise ValueError("Set SAM_API_KEY in your environment; never commit the key.")
        if request_budget < 1:
            raise ValueError("request budget must be positive")
        self.key = key
        self.budget = request_budget
        self.calls = 0
        self.timeout = timeout
        self.open = opener or build_opener(NoRedirect()).open

    def get(self, endpoint, params):
        if self.calls >= self.budget:
            raise APIError("Request budget exhausted. Narrow the date range or increase your authorized quota.")
        if self.calls:
            time.sleep(0.25)
        self.calls += 1
        url = endpoint + "?" + urlencode(dict(params, api_key=self.key))
        try:
            with self.open(Request(url, headers={"Accept": "application/json", "User-Agent": "sam-gov-opportunity-screen/0.1"}), timeout=self.timeout) as r:
                content = r.read(25_000_001)
                if len(content) > 25_000_000:
                    raise APIError("Response exceeds size limit")
                return json.loads(content)
        except HTTPError as e:
            if e.code == 404:
                # GSA documents 404 for empty results. Distinguish route failures
                # and generic 404s; never report a failed fetch as empty.
                try:
                    message = e.read(4000).decode("utf-8", errors="replace").lower()
                except Exception:
                    message = ""
                if "no data found" in message or "no opportunities found" in message:
                    return {"opportunitiesData": [], "totalRecords": 0}
            raise APIError(f"SAM public API returned HTTP {e.code}. Check key, documented endpoint, quota and dates.") from None
        except (URLError, TimeoutError, OSError, ValueError):
            raise APIError("SAM public API request or JSON decoding failed.") from None

    def search(self, start, end, limit=1000):
        if start > end or (end-start).days > 365:
            raise ValueError("Use a valid posted-date range of at most 365 days")
        if not 1 <= limit <= 1000:
            raise ValueError("limit must be 1–1000")
        params = {"postedFrom": start.strftime("%m/%d/%Y"), "postedTo": end.strftime("%m/%d/%Y"), "limit": limit}
        rows, seen_pages = [], set()
        # Documentation defines offset as page index, starting at zero.
        for offset in range(self.budget):
            page = self.get(ENDPOINT, dict(params, offset=offset))
            if not isinstance(page, dict) or not isinstance(page.get("opportunitiesData"), list):
                raise APIError("Unexpected search response shape")
            data = page["opportunitiesData"]
            try:
                total = int(page["totalRecords"])
            except (KeyError, TypeError, ValueError):
                raise APIError("Missing or invalid totalRecords") from None
            ids = tuple(row.get("noticeId") for row in data)
            if ids in seen_pages or (not data and len(rows) < total):
                raise APIError("Pagination stalled; refusing to silently save incomplete results.")
            seen_pages.add(ids)
            rows.extend(data)
            if len(rows) >= total:
                return rows
        raise APIError("Search incomplete: request budget reached; nothing saved for this refresh.")

    def describe(self, notice):
        # Use the documented URL's path, not arbitrary URLs in notices.
        if not notice.description_url or not notice.notice_id:
            return ""
        from urllib.parse import urlsplit
        if urlsplit(notice.description_url).path not in ("/prod/opportunities/v1/noticedesc", "/opportunities/v1/noticedesc"):
            return ""
        data = self.get(notice.description_url, {"noticeid": notice.notice_id})
        if isinstance(data, dict) and isinstance(data.get("description"), str):
            return data["description"]
        if isinstance(data, str):
            return data
        return ""
