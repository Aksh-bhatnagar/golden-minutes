import importlib.util
import unittest

HAVE = importlib.util.find_spec("groq") is not None
if HAVE:
    from app.services.llm import contains_sensitive_disclosure, redact_sensitive_secrets

VALID_CARD = "4111 1111 1111 1111"  # standard test number, passes the Luhn check


@unittest.skipUnless(HAVE, "groq not installed")
class Redaction(unittest.TestCase):
    def test_labelled_secrets_are_redacted(self):
        for text in ("my otp is 123456", "UPI PIN: 4821", "cvv 123", "password is hunter2"):
            with self.subTest(text):
                self.assertIn("[REDACTED]", redact_sensitive_secrets(text))
                self.assertTrue(contains_sensitive_disclosure(text))

    def test_card_numbers_need_a_valid_checksum(self):
        self.assertIn("[REDACTED]", redact_sensitive_secrets(f"card {VALID_CARD}"))
        # A transaction ID of the same length must NOT be treated as a card.
        txn = "4012 3456 7890 1234"
        self.assertNotIn("[REDACTED]", redact_sensitive_secrets(txn))
        self.assertFalse(contains_sensitive_disclosure(txn))

    def test_normal_answers_pass_through(self):
        for text in ("fifty thousand rupees", "transaction id 401234567890", "OTP nahi diya"):
            with self.subTest(text):
                self.assertEqual(redact_sensitive_secrets(text), text)
                self.assertFalse(contains_sensitive_disclosure(text))


if __name__ == "__main__":
    unittest.main()
