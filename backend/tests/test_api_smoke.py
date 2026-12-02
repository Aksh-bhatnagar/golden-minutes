import importlib.util
import os
import unittest
from unittest import mock

os.environ.setdefault("ADMIN_API_TOKEN", "test-admin")
HAVE = all(importlib.util.find_spec(m) for m in ("fastapi", "httpx", "pydantic"))


@unittest.skipUnless(HAVE, "fastapi/httpx/pydantic not installed")
class ApiSmoke(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from fastapi.testclient import TestClient

        import main

        cls.client = TestClient(main.app)

    def test_health_and_safety(self):
        self.assertEqual(self.client.get("/api/health").json()["status"], "ok")
        self.assertFalse(self.client.get("/api/safety").json()["official_service"])

    def test_admin_routes_need_the_token(self):
        self.assertEqual(self.client.get("/api/agent/stats").status_code, 401)
        ok = self.client.get("/api/agent/stats", headers={"Authorization": "Bearer test-admin"})
        self.assertEqual(ok.status_code, 200)

    def test_turn_validation(self):
        r = self.client.post("/api/agent/turn", json={"transcript": "", "report": {}})
        self.assertEqual(r.status_code, 422)

    def test_agent_turn_matches_the_old_endpoint_shape_and_records_latency(self):
        from app.api import agent_routes
        from app.core.telemetry import STATS

        class FakeGraph:
            async def ainvoke(self, state):
                assert state["current_field"] == "amount_inr"
                assert state["history"] == [{"role": "assistant", "content": "How much?"}]
                return {"report": state["report"], "response": "Nobody can promise that.",
                        "action": "ask", "path": "guidance", "route": "guidance",
                        "current_field": "amount_inr", "sources": [{"title": "t"}],
                        "language": "en"}

        STATS.reset()
        body = {
            "report": {}, "transcript": "will I get my money back?",
            "current_field": "amount_inr", "language": "en",
            "conversation_history": [{"role": "assistant", "content": "How much?"}],
        }
        with mock.patch.object(agent_routes, "get_graph", lambda: FakeGraph()):
            r = self.client.post("/api/agent/turn", json=body)

        self.assertEqual(r.status_code, 200)
        data = r.json()
        for key in ("report", "response", "action", "current_field", "needs_review",
                    "review_fields", "summary", "model", "language"):  # what the frontend reads
            self.assertIn(key, data)
        self.assertEqual(data["route"], "guidance")
        self.assertEqual(data["sources"], [{"title": "t"}])
        self.assertEqual(STATS.summary()["guidance"]["count"], 1)


if __name__ == "__main__":
    unittest.main()
