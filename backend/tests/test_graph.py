import importlib.util
import unittest
from types import SimpleNamespace

HAVE = importlib.util.find_spec("langgraph") is not None


@unittest.skipUnless(HAVE, "langgraph not installed")
class GraphTests(unittest.IsolatedAsyncioTestCase):
    def build(self):
        from app.agent.graph import build_graph

        async def collect(**kw):
            asked = kw["current_field"]
            nxt = {"fraud_type": "bank_or_payment_app",
                   "bank_or_payment_app": "amount_inr"}.get(asked)
            report = dict(kw["report"])
            report[asked] = kw["transcript"]
            return {"report": report, "current_field": nxt, "response": f"next:{nxt}",
                    "action": "ask", "needs_review": False, "review_fields": [],
                    "summary": {}, "transcript": kw["transcript"], "model": None,
                    "path": "fast", "language": kw["language"]}

        async def guidance(**kw):
            return SimpleNamespace(text="Nobody can promise that.", grounded=True,
                                   sources=[{"title": "t"}])

        return build_graph(collect=collect, guidance=guidance,
                           is_sensitive=lambda t: False, redact=lambda t: t)

    async def test_answer_goes_through_the_form_logic(self):
        out = await self.build().ainvoke({
            "transcript": "PhonePe", "language": "en", "report": {},
            "current_field": "bank_or_payment_app", "history": []})
        self.assertEqual(out["route"], "collect")
        self.assertEqual(out["current_field"], "amount_inr")
        self.assertEqual(out["report"]["bank_or_payment_app"], "PhonePe")

    async def test_question_is_answered_and_the_form_does_not_advance(self):
        out = await self.build().ainvoke({
            "transcript": "will I get my money back?", "language": "en",
            "report": {"fraud_type": "x"}, "current_field": "amount_inr", "history": []})
        self.assertEqual(out["route"], "guidance")
        self.assertEqual(out["current_field"], "amount_inr")  # unchanged
        self.assertEqual(out["report"], {"fraud_type": "x"})  # unchanged
        self.assertEqual(out["sources"], [{"title": "t"}])
        self.assertTrue(out["response"].startswith("Nobody can promise that."))

    async def test_each_call_is_independent(self):
        """No server-side memory: the same input always gives the same result."""
        g = self.build()
        state = {"transcript": "PhonePe", "language": "en", "report": {},
                 "current_field": "bank_or_payment_app", "history": []}
        a, b = await g.ainvoke(dict(state)), await g.ainvoke(dict(state))
        self.assertEqual(a["current_field"], b["current_field"])
        self.assertEqual(len(b["history"]), 2)


if __name__ == "__main__":
    unittest.main()
