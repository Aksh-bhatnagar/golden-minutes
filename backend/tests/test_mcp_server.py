import importlib.util
import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

HAVE = all(importlib.util.find_spec(m) for m in ("mcp", "fastapi", "pydantic"))


@unittest.skipUnless(HAVE, "mcp/fastapi/pydantic not installed")
class McpTools(unittest.TestCase):
    def setUp(self):
        from app.api import admin_routes
        from mcp_server import server

        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)
        for ref, amount in (("G15-AAAAAAAA", 250000), ("G15-BBBBBBBB", 500)):
            (self.dir / f"{ref}.json").write_text(json.dumps({
                "reference": ref, "created_at": f"2026-11-30T10:0{amount % 7}:00+00:00",
                "report": {"amount_inr": amount, "bank_or_payment_app": "PhonePe",
                           "fraud_type": "Money debited"}}))
        self.patches = [mock.patch.object(admin_routes, "REPORTS_DIR", self.dir)]
        for p in self.patches:
            p.start()
        self.server = server

    def tearDown(self):
        for p in self.patches:
            p.stop()
        self.tmp.cleanup()

    def test_list_filters_by_priority(self):
        high = self.server.list_reports(priority="high")
        self.assertEqual([r["reference"] for r in high], ["G15-AAAAAAAA"])
        self.assertEqual(len(self.server.list_reports()), 2)

    def test_status_update_roundtrip(self):
        self.server.set_report_status("G15-BBBBBBBB", "resolved")
        resolved = self.server.list_reports(status="resolved")
        self.assertEqual([r["reference"] for r in resolved], ["G15-BBBBBBBB"])

    def test_bad_reference_and_missing_report(self):
        self.assertIn("error", self.server.get_report("../etc/passwd"))
        self.assertIn("error", self.server.get_report("G15-CCCCCCCC"))
        self.assertIn("error", self.server.set_report_status("G15-CCCCCCCC", "new"))

    def test_search_guidance_returns_sources(self):
        hits = self.server.search_guidance("which number do I call for cyber fraud")
        self.assertTrue(hits and hits[0]["source"])


if __name__ == "__main__":
    unittest.main()
