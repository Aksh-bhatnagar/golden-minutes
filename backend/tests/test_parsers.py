import unittest
from datetime import date, timedelta

from app.services import parsers as P


class SpokenValues(unittest.TestCase):
    def test_amount(self):
        cases = {
            "50 thousand": 50000.0, "1,20,000": 120000.0, "2 lakh": 200000.0,
            "₹5000": 5000.0, "५० हज़ार": 50000.0, "1.5 lakh": 150000.0,
            "dedh lakh": None,  # words, not digits: left for the model
            "4 se 5 hazaar": None,  # a range is not one amount
            "no idea": None,
        }
        for text, want in cases.items():
            with self.subTest(text):
                self.assertEqual(P.parse_amount(text), want)

    def test_last4_and_reference(self):
        self.assertEqual(P.parse_last4("5 6 7 8"), "5678")
        self.assertEqual(P.parse_last4("mera number 98765 43210"), "3210")
        self.assertEqual(P.parse_last4("sat saat nau"), None)
        self.assertEqual(P.parse_reference("4 0 1 2 3 4 5 6 7 8 9 0"), "401234567890")
        self.assertEqual(P.parse_reference("id is UTR12345678AB"), "UTR12345678AB")
        self.assertIsNone(P.parse_reference("123"))

    def test_yes_no(self):
        cases = {"haan": "yes", "yes I did": "yes", "नहीं": "no", "nahi": "no",
                 "pata nahi": "unknown", "not sure": "unknown", "maybe later": None}
        for text, want in cases.items():
            with self.subTest(text):
                self.assertEqual(P.parse_yes_no(text), want)

    def test_dont_know(self):
        for text in ("skip", "छोड़ो", "I don't know", "can't find it", "yaad nahi"):
            with self.subTest(text):
                self.assertTrue(P.is_dont_know(text))
        self.assertFalse(P.is_dont_know("fifty thousand"))


class Normalizers(unittest.TestCase):
    def test_date(self):
        yesterday = (date.today() - timedelta(days=1)).isoformat()
        self.assertEqual(P.normalize_date(yesterday), yesterday)
        self.assertIsNone(P.normalize_date((date.today() + timedelta(days=30)).isoformat()))
        self.assertIsNone(P.normalize_date("not a date"))
        self.assertIsNone(P.normalize_date("2001-01-01"))  # older than five years

    def test_time(self):
        cases = {"17:00": "17:00", "5:30 pm": "17:30", "12 am": "00:00",
                 "9": "09:00", "25:00": None, "10:75": None}
        for text, want in cases.items():
            with self.subTest(text):
                self.assertEqual(P.normalize_time(text), want)

    def test_bank(self):
        self.assertEqual(P.normalize_bank("sbi"), "State Bank of India (SBI)")
        self.assertEqual(P.normalize_bank("Phone Pe"), "PhonePe")
        self.assertEqual(P.normalize_bank("hdfc bank"), "HDFC Bank")
        self.assertEqual(P.normalize_bank("some small bank"), "Some Small Bank")

    def test_normalize_field(self):
        self.assertEqual(P.normalize_field("amount_inr", "5000"), 5000.0)
        self.assertIsNone(P.normalize_field("amount_inr", -1))
        self.assertIsNone(P.normalize_field("amount_inr", "abc"))
        self.assertEqual(P.normalize_field("otp_or_pin_shared", "YES"), "yes")
        self.assertIsNone(P.normalize_field("otp_or_pin_shared", "maybe"))
        self.assertEqual(P.normalize_field("registered_phone_last4", "1234"), "1234")
        self.assertIsNone(P.normalize_field("registered_phone_last4", "12345"))
        self.assertEqual(P.normalize_field("transaction_reference", "ab-12 34/5678"), "AB12345678")
        self.assertIsNone(P.normalize_field("transaction_reference", "123"))
        self.assertEqual(P.normalize_field("caller_name", "rahul sharma 99"), "Rahul Sharma")
        self.assertIsNone(P.normalize_field("fraud_type", "none"))


if __name__ == "__main__":
    unittest.main()
