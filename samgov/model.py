"""Normalize API responses and public SAM.gov CSV extracts without retaining contact data."""
from dataclasses import dataclass, asdict
from datetime import datetime, timezone
import csv
import json
import re
from pathlib import Path
from urllib.parse import urlsplit

def parse_date(value):
    if not value:
        return None
    value = str(value).strip()
    try:
        result = datetime.fromisoformat(value.replace("Z", "+00:00"))
        return result if result.tzinfo else result.replace(tzinfo=timezone.utc)
    except ValueError:
        for pattern in ("%m/%d/%Y", "%m/%d/%Y %I:%M:%S %p", "%b %d, %Y"):
            try:
                return datetime.strptime(value, pattern).replace(tzinfo=timezone.utc)
            except ValueError:
                pass
    return None

def text(value):
    return str(value).strip() if value is not None else ""

def normalized_key(key):
    return re.sub(r"[^a-z0-9]", "", str(key).lower())

@dataclass
class Notice:
    notice_id: str
    title: str
    solicitation: str = ""
    agency: str = ""
    notice_type: str = ""
    posted: str = ""
    deadline: str = ""
    naics: str = ""
    psc: str = ""
    set_aside: str = ""
    set_aside_description: str = ""
    active: str = ""
    state: str = ""
    country: str = ""
    description: str = ""
    description_url: str = ""
    attachments_present: bool = False
    source: str = "SAM.gov public notice"

    @property
    def url(self):
        if re.fullmatch(r"[a-fA-F0-9]{32}", self.notice_id):
            return f"https://sam.gov/opp/{self.notice_id}/view"
        return ""  # synthetic and nonstandard IDs must not pretend to link to SAM.gov

    @classmethod
    def from_record(cls, record, source="SAM.gov public notice"):
        d = {normalized_key(k): v for k, v in record.items()}
        def get(*keys):
            for key in keys:
                v = d.get(normalized_key(key))
                if v not in (None, ""):
                    return v
            return ""
        def get_text(*keys):
            return text(get(*keys))
        pop = get("placeOfPerformance")
        pop = pop if isinstance(pop, dict) else {}
        def loc(field, *fallback):
            v = pop.get(field)
            return text(v.get("code") or v.get("name")) if isinstance(v, dict) else text(v) or get_text(*fallback)
        desc = get_text("description", "descriptionText")
        desc_url = ""
        if desc.startswith(("https://", "http://")):
            u = urlsplit(desc)
            # Only retain official public API description link, without any query or credential.
            if u.hostname == "api.sam.gov" and u.path.endswith("/noticedesc"):
                desc_url = f"https://api.sam.gov{u.path}"
            desc = ""
        nid = get_text("noticeId", "notice_id")
        if not nid:
            raise ValueError("Record is missing NoticeId")
        return cls(
            notice_id=nid, title=get_text("title"), solicitation=get_text("solicitationNumber", "solicitation"),
            agency=get_text("fullParentPathName", "department", "agency"),
            notice_type=get_text("type", "noticeType", "baseType"),
            posted=get_text("postedDate", "posted"), deadline=get_text("responseDeadLine", "reponseDeadLine", "responseDate", "deadline"),
            naics=get_text("naicsCode", "naics"), psc=get_text("classificationCode", "psc"),
            set_aside=get_text("typeOfSetAside", "setAsideCode"), set_aside_description=get_text("typeOfSetAsideDescription", "setAside"),
            active=get_text("active"), state=loc("state", "popState", "state"), country=loc("country", "popCountry", "country"),
            description=desc, description_url=desc_url,
            attachments_present=bool(get("resourceLinks", "attachments")) or get_text("attachments_present").lower() == "true",
            source=source,
        )

def read_notices(path, source="Local public extract"):
    path = Path(path)
    if path.suffix.lower() == ".csv":
        # SAM bulk exports sometimes use Windows encoding.
        try:
            contents = path.read_text(encoding="utf-8-sig")
        except UnicodeDecodeError:
            contents = path.read_text(encoding="cp1252")
        import io
        records = csv.DictReader(io.StringIO(contents))
        return [Notice.from_record(row, source) for row in records]
    raw = json.loads(path.read_text(encoding="utf-8-sig"))
    records = raw.get("opportunitiesData") if isinstance(raw, dict) else raw
    if not isinstance(records, list):
        raise ValueError("Expected list of notices or opportunitiesData array")
    return [Notice.from_record(row, source) for row in records]
