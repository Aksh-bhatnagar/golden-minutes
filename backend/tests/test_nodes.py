import unittest
from types import SimpleNamespace

from app.agent.nodes import make_nodes


def make(collect=None, guidance=None, sensitive=lambda t: False):
    async def default_collect(**kw):
        return {
            "report": {"fraud_type": "x"}, "current_field": "bank_or_payment_app",
            "response": "Which bank?", "action": "ask", "needs_review": False,
            "review_fields": [], "summary": {"ready_for_confirmation": False},
            "transcript": kw["transcript"], "model": None, "path": "fast",
        }

    async def default_guidance(**kw):
        return SimpleNamespace(
            text="Nobody can promise that.", grounded=True,
            sources=[{"title": "Can the money be recovered"}],
        )

    return make_nodes(
        collect=collect or default_collect,
        guidance=guidance or default_guidance,
        is_sensitive=sensitive,
        redact=lambda t: t.replace("1234", "[REDACTED]"),
    )


class NodeTests(unittest.IsolatedAsyncioTestCase):
    async def test_answer_is_routed_to_collect(self):
        n = make()
        state = {"transcript": "PhonePe", "language": "en", "current_field": "bank_or_payment_app"}
        self.assertEqual((await n.route(state))["route"], "collect")

    async def test_question_is_routed_to_guidance(self):
        n = make()
        state = {"transcript": "will I get my money back?", "language": "en",
                 "current_field": "amount_inr"}
        self.assertEqual((await n.route(state))["route"], "guidance")

    async def test_secret_always_goes_to_collect(self):
        n = make(sensitive=lambda t: True)
        state = {"transcript": "will I get my money back? my otp is 1234", "language": "en",
                 "current_field": "amount_inr"}
        self.assertEqual((await n.route(state))["route"], "collect")

    async def test_first_turn_defaults_to_opening_question(self):
        n = make()
        state = {"transcript": "Will I get a refund? Someone took my money", "language": "en"}
        self.assertEqual((await n.route(state))["route"], "collect")  # fraud_type is data

    async def test_collect_updates_persisted_state(self):
        n = make()
        out = await n.collect({"transcript": "hello there friend", "language": "en"})
        self.assertEqual(out["current_field"], "bank_or_payment_app")
        self.assertEqual(out["report"], {"fraud_type": "x"})
        self.assertEqual([m["role"] for m in out["history"]], ["user", "assistant"])
        self.assertEqual(out["sources"], [])

    async def test_collect_passes_state_to_the_form_logic(self):
        seen = {}

        async def spy(**kw):
            seen.update(kw)
            return {"report": {}, "current_field": None, "response": "done", "action": "confirm",
                    "needs_review": False, "review_fields": [], "summary": {}}

        n = make(collect=spy)
        await n.collect({"transcript": "no", "language": "hi", "report": {"a": 1},
                         "current_field": "contacted_bank", "history": [{"role": "user", "content": "q"}]})
        self.assertEqual(seen["current_field"], "contacted_bank")
        self.assertEqual(seen["report"], {"a": 1})
        self.assertEqual(seen["language"], "hi")
        self.assertEqual(len(seen["history"]), 1)

    async def test_guidance_answers_then_reasks_same_question(self):
        n = make()
        state = {"transcript": "will I get my money back?", "language": "en",
                 "current_field": "amount_inr"}
        out = await n.guidance(state)
        self.assertTrue(out["response"].startswith("Nobody can promise that."))
        self.assertIn("how much money", out["response"].lower())
        self.assertEqual(out["path"], "guidance")
        self.assertEqual(out["action"], "ask")
        self.assertNotIn("current_field", out)  # unchanged: still on the same question
        self.assertEqual(out["sources"][0]["title"], "Can the money be recovered")

    async def test_guidance_fallback_is_labelled(self):
        async def none(**kw):
            return SimpleNamespace(text="I'm not sure.", grounded=False, sources=[])

        n = make(guidance=none)
        out = await n.guidance({"transcript": "what about taxes on this loss", "language": "en",
                                "current_field": "amount_inr"})
        self.assertEqual(out["path"], "guidance_fallback")

    async def test_guidance_when_form_is_finished_does_not_reask(self):
        n = make()
        out = await n.guidance({"transcript": "will I get my money back?", "language": "en",
                                "current_field": None})
        self.assertEqual(out["response"], "Nobody can promise that.")

    async def test_history_is_capped_and_redacted(self):
        n = make()
        long_history = [{"role": "user", "content": str(i)} for i in range(30)]
        out = await n.guidance({"transcript": "refund after 1234 days?", "language": "en",
                                "current_field": None, "history": long_history})
        self.assertEqual(len(out["history"]), 10)
        self.assertIn("[REDACTED]", out["history"][-2]["content"])

    async def test_branch_picker(self):
        self.assertEqual(make().pick_branch({"route": "guidance"}), "guidance")


if __name__ == "__main__":
    unittest.main()
