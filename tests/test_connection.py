from contextlib import redirect_stdout, redirect_stderr
from datetime import date
from io import StringIO
import unittest

from samgov.check_connection import check


class ConnectionTests(unittest.TestCase):
    def test_no_key_no_request(self):
        def unexpected(*args, **kwargs):
            self.fail("No client should be created")
        with redirect_stderr(StringIO()):
            self.assertEqual(check(None, client_factory=unexpected), 1)

    def test_one_request_and_no_notice_or_key_in_output(self):
        class FakeClient:
            def __init__(self, key, request_budget):
                assert request_budget == 1
            def get(self, endpoint, params):
                assert params == {"postedFrom": "12/20/2026", "postedTo": "12/27/2026", "limit": 1, "offset": 0}
                return {"totalRecords": 100, "opportunitiesData": [{"noticeId": "example-notice", "title": "DO NOT PRINT ME"}]}
        out = StringIO()
        with redirect_stdout(out), redirect_stderr(out):
            result = check("fake-secret", today=date(2026,12,27), client_factory=FakeClient)
        self.assertEqual(result, 0)
        self.assertIn("100 matching records", out.getvalue())
        self.assertNotIn("fake-secret", out.getvalue())
        self.assertNotIn("DO NOT PRINT ME", out.getvalue())

    def test_empty_results_not_success(self):
        class Empty:
            def __init__(self, *args, **kwargs):
                pass
            def get(self, *args):
                return {"totalRecords": 0, "opportunitiesData": []}
        with redirect_stderr(StringIO()):
            self.assertEqual(check("fake-secret", client_factory=Empty), 1)


if __name__ == "__main__":
    unittest.main()
