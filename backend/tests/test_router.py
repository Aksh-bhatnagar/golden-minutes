import unittest

from app.agent.router import classify_turn
from evals.eval_routing import CASES


class Router(unittest.TestCase):
    def test_eval_cases(self):
        for text, field, lang, expected in CASES:
            with self.subTest(text):
                self.assertEqual(classify_turn(text, field, lang), expected)

    def test_opening_narrative_is_always_collected(self):
        self.assertEqual(
            classify_turn("Will I get my refund? The police said call 1930", "fraud_type"),
            "collect",
        )

    def test_short_replies_are_collected(self):
        for text in ("yes", "no police", "kya", "haan ji"):
            with self.subTest(text):
                self.assertEqual(classify_turn(text, "contacted_bank"), "collect")

    def test_finished_form_still_routes_questions(self):
        self.assertEqual(classify_turn("will I get my money back?", None), "guidance")


if __name__ == "__main__":
    unittest.main()
