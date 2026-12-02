"""Regression tests for the existing form logic, with the model call replaced by a fake."""
import importlib.util
import unittest
from unittest import mock

HAVE = importlib.util.find_spec("pydantic") is not None

if HAVE:
    from app.models.report import FraudReport
    from app.services import conversation as C
    from app.services.questions import ALERT, QUESTION_TEXT


def fake_turn(**overrides):
    base = {"extracted": {}, "skipped": [], "reaction": "", "question": "", "off_topic": False,
            "alert": None, "needs_review": False, "model": "fake"}
    base.update(overrides)

    async def _fake(**kwargs):
        return base

    return _fake


def nearly_done():
    return FraudReport(
        fraud_type="Money debited", bank_or_payment_app="PhonePe", amount_inr=50000.0,
        transaction_reference="401234567890", incident_date="2026-11-29",
        incident_time="17:00", registered_phone_last4="5678", otp_or_pin_shared="no",
    )


@unittest.skipUnless(HAVE, "pydantic not installed")
class FormFlow(unittest.IsolatedAsyncioTestCase):
    async def test_yes_no_answer_is_read_in_code_without_the_model(self):
        with mock.patch.object(C, "generate_turn", side_effect=AssertionError("no model call")):
            r = await C.process_conversation_answer(
                nearly_done(), "nahi", current_field="contacted_bank", language="hinglish")
        self.assertEqual(r["report"].contacted_bank, "no")
        self.assertEqual(r["path"], "fast")
        self.assertEqual(r["current_field"], "caller_name")  # the optional last question

    async def test_skipping_the_last_question_finishes_the_form(self):
        report = nearly_done().model_copy(update={"contacted_bank": "yes"})
        with mock.patch.object(C, "generate_turn", side_effect=AssertionError("no model call")):
            r = await C.process_conversation_answer(
                report, "skip", current_field="caller_name", language="en")
        self.assertEqual(r["action"], "confirm")
        self.assertIsNone(r["current_field"])

    async def test_secret_is_never_stored_echoed_or_sent_to_the_model(self):
        with mock.patch.object(C, "generate_turn", side_effect=AssertionError("no model call")):
            r = await C.process_conversation_answer(
                nearly_done(), "my otp is 987654", current_field="contacted_bank", language="en")
        self.assertEqual(r["path"], "secret")
        self.assertTrue(r["needs_review"])
        self.assertNotIn("987654", r["response"])
        self.assertNotIn("987654", r["transcript"])
        self.assertNotIn("987654", str(r["report"].model_dump()))

    async def test_model_extraction_is_normalised_and_next_question_comes_from_code(self):
        fake = fake_turn(
            extracted={"fraud_type": "money debited without my knowledge",
                       "bank_or_payment_app": "phone pe", "amount_inr": 50000},
            reaction="I'm so sorry this happened.",
        )
        with mock.patch.object(C, "generate_turn", fake):
            r = await C.process_conversation_answer(
                FraudReport(), "Someone called and money was deducted from my PhonePe account "
                "about fifty thousand", current_field="fraud_type", language="en")
        data = r["report"].model_dump()
        self.assertEqual(data["fraud_type"], "Money debited without my knowledge")
        self.assertEqual(data["bank_or_payment_app"], "PhonePe")
        self.assertEqual(data["amount_inr"], 50000.0)
        self.assertEqual(r["current_field"], "transaction_reference")
        self.assertTrue(r["response"].startswith("I'm so sorry"))
        self.assertIn(QUESTION_TEXT["transaction_reference"]["en"][0], r["response"])

    async def test_yes_no_is_not_guessed_for_a_question_that_was_not_asked(self):
        fake = fake_turn(extracted={"otp_or_pin_shared": "yes"})
        with mock.patch.object(C, "generate_turn", fake):
            r = await C.process_conversation_answer(
                FraudReport(), "it happened yesterday around five in the evening",
                current_field="incident_date", language="en")
        self.assertIsNone(r["report"].otp_or_pin_shared)

    async def test_danger_alert_hands_off_with_112(self):
        with mock.patch.object(C, "generate_turn", fake_turn(alert="danger")):
            r = await C.process_conversation_answer(
                FraudReport(), "they are outside my house and threatening me right now",
                current_field="fraud_type", language="en")
        self.assertEqual(r["action"], "handoff")
        self.assertEqual(r["response"], ALERT["danger"]["en"])

    async def test_three_off_topic_turns_hand_off(self):
        report = FraudReport()
        actions = []
        with mock.patch.object(C, "generate_turn", fake_turn(off_topic=True)):
            for _ in range(3):
                r = await C.process_conversation_answer(
                    report, "tell me a long story about my cricket team please",
                    current_field="bank_or_payment_app", language="en")
                report = r["report"]
                actions.append(r["action"])
        self.assertEqual(actions, ["ask", "ask", "handoff"])

    async def test_empty_transcript_is_rejected(self):
        with self.assertRaises(ValueError):
            await C.process_conversation_answer(FraudReport(), "   ", current_field="fraud_type")


if __name__ == "__main__":
    unittest.main()
