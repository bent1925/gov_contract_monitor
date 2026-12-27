import unittest
from datetime import date, datetime, timezone
from samgov.model import Notice
from samgov.public_snapshot import build_snapshot

NOW=datetime(2026,12,27,tzinfo=timezone.utc)
START=date(2026,12,24)
END=date(2026,12,27)
PROFILE={"preferred_psc_prefixes":["75"],"keywords":["office supplies"],"min_bid_days":5}

def create(nid,title="Office supplies",**kwargs):
    return Notice(nid*32,title,notice_type=kwargs.pop("notice_type","Solicitation"),active=kwargs.pop("active","Yes"),
                  deadline=kwargs.pop("deadline","2027-01-12T12:00:00Z"),psc="7510",set_aside="NONE",country="USA",**kwargs)

class SnapshotTests(unittest.TestCase):
    def test_filter_and_allowlist(self):
        records=[create("a",description="PRIVATE DESCRIPTION",description_url="https://example.test/?api_key=secret"),
                 create("b",notice_type="Award Notice"),create("c",active="No"),
                 create("d",deadline="2026-12-26"),create("e",title="Office supplies person@example.com"),
                 Notice("DEMO","Synthetic")]
        s=build_snapshot(records,PROFILE,NOW,START,END)
        self.assertEqual(s["fetched"],6)
        self.assertEqual(s["displayed"],2)
        self.assertEqual(s["excluded"],{"not_solicitation":1,"inactive":1,"expired":1,"invalid_id":1})
        self.assertNotIn("PRIVATE DESCRIPTION",str(s))
        self.assertNotIn("api_key=secret",str(s))
        self.assertNotIn("person@example.com",str(s))
        self.assertTrue(all(r["fit"]=="investigate" for r in s["records"]))
        self.assertTrue(all(not any(k in r for k in ("description","description_url","pointOfContact")) for r in s["records"]))
    def test_dedup(self):
        s=build_snapshot([create("a"),create("a","Updated office supplies")],PROFILE,NOW,START,END)
        self.assertEqual((s["fetched"],s["unique"],s["displayed"]),(2,1,1))
        self.assertEqual(s["records"][0]["title"],"Updated office supplies")

if __name__=="__main__":
    unittest.main()
