import json
import tempfile
import unittest
from datetime import datetime, date, timezone
from pathlib import Path
from unittest.mock import patch
from urllib.parse import urlsplit, parse_qs
from samgov.model import Notice, read_notices, parse_date
from samgov.api import Client, APIError
from samgov.screen import assess, economics
from samgov.store import save, load
from samgov.__main__ import main

NOW = datetime(2026,12,26,12,tzinfo=timezone.utc)
PROFILE = json.loads(Path("examples/profile.json").read_text())
NOTICES = read_notices("examples/notices.json")

class TestCore(unittest.TestCase):
    def test_screen_priorities(self):
        expected = ["SHORTLIST","REVIEW","EXCLUDE","EXCLUDE","EXCLUDE","SHORTLIST","REVIEW"]
        self.assertEqual([assess(n,PROFILE,NOW).status for n in NOTICES], expected)
        self.assertTrue(any("registration" in x for x in assess(NOTICES[0],PROFILE,NOW).unknowns))
        self.assertIn("special qualification",assess(NOTICES[1],PROFILE,NOW).cues)
        self.assertFalse(NOTICES[6].description)

    def test_expired_and_inactive(self):
        n = Notice("x","office supplies",notice_type="Solicitation",deadline="2026-01-01",active="No")
        assessment = assess(n,PROFILE,NOW)
        self.assertEqual(assessment.status,"EXCLUDE")
        self.assertGreaterEqual(len(assessment.blockers),2)

    def test_missing_facts(self):
        n=Notice("x","office supplies",notice_type="Solicitation")
        assessment=assess(n,PROFILE,NOW)
        self.assertEqual(assessment.status,"REVIEW")
        self.assertTrue(any("deadline" in x for x in assessment.unknowns))

    def test_cost_scenario(self):
        rows=json.loads(Path("examples/costs.json").read_text())
        result=economics(rows["DEMO-01"],10000)
        self.assertEqual(result["profit_if_awarded"],1250)
        self.assertEqual(result["upfront_cash_assumption"],4550)
        self.assertEqual(result["stressed_cash_assumption"],5217.5)
        self.assertAlmostEqual(result["break_even_win_probability_pct"],7.4)
        self.assertEqual(economics(None,10000)["status"],"UNPRICED")
        self.assertEqual(economics({"quantity":9},10000)["status"],"INCOMPLETE")
        self.assertEqual(economics(rows["DEMO-06"],10000)["status"],"CASH_LIMIT_EXCEEDED")

    def test_csv_and_cache(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"sample.csv"
            p.write_text("NoticeId,Title,ResponseDate,SetASideCode,NAICSCode,ClassificationCode,PopState,Active,Description\na,Office supplies,01/15/2027,SBA,424120,7510,CA,Yes,Some description\n")
            n=read_notices(p)[0]
            self.assertEqual((n.notice_id,n.state,n.naics,n.set_aside),("a","CA","424120","SBA"))
            db=Path(tmp)/"cache.sqlite"
            save(db,[n])
            n.title="Updated"
            save(db,[n])
            self.assertEqual(len(load(db)),1)
            self.assertEqual(load(db)[0].title,"Updated")

    def test_api_pagination(self):
        class Response:
            def __init__(self,x): self.x=x
            def __enter__(self): return self
            def __exit__(self,*args): pass
            def read(self,*args): return json.dumps(self.x).encode()
        calls=[]
        def opener(req,timeout):
            q=parse_qs(urlsplit(req.full_url).query)
            calls.append(q)
            return Response({"totalRecords":3,"opportunitiesData":[{"noticeId":"a"},{"noticeId":"b"}] if q["offset"]==["0"] else [{"noticeId":"c"}]})
        c=Client("test", request_budget=2,opener=opener)
        with patch("time.sleep"):
            self.assertEqual(len(c.search(date(2026,12,25),date(2026,12,26),limit=2)),3)
        self.assertEqual(calls[1]["offset"],["1"])
        self.assertEqual(calls[0]["postedFrom"],["12/25/2026"])
        c=Client("test", request_budget=1,opener=opener)
        with self.assertRaises(APIError):
            c.search(date(2026,12,25),date(2026,12,26),limit=2)

    def test_link_safety(self):
        n=Notice.from_record({"noticeId":"a","title":"test","description":"https://api.sam.gov/prod/opportunities/v1/noticedesc?api_key=secret"})
        self.assertEqual(n.description,"")
        self.assertNotIn("secret", n.description_url)
        self.assertEqual(n.url,"")
        n=Notice.from_record({"noticeId":"a","title":"test","description":"https://elsewhere.invalid/description"})
        self.assertEqual(n.description_url,"")

    def test_demo_end_to_end(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(main(["demo","--out",tmp]),0)
            report=json.loads((Path(tmp)/"report.json").read_text())
            self.assertEqual(len(report["records"]),7)
            self.assertIn("SYNTHETIC",report["label"])
            record=next(x for x in report["records"] if x["notice"]["notice_id"]=="DEMO-06")
            self.assertEqual(record["screen"]["status"],"EXCLUDE")
            self.assertTrue((Path(tmp)/"report.html").is_file())
            self.assertTrue((Path(tmp)/"report.csv").is_file())

if __name__=="__main__":
    unittest.main()
