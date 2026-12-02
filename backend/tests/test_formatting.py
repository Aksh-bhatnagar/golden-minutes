import unittest

from app.services.formatting import display_report, display_value, format_inr, format_time


class Formatting(unittest.TestCase):
    def test_inr_uses_indian_grouping(self):
        self.assertEqual(format_inr(120000), "INR 1,20,000")
        self.assertEqual(format_inr(50000), "INR 50,000")
        self.assertEqual(format_inr(999), "INR 999")
        self.assertEqual(format_inr(1234567.5), "INR 12,34,567.50")

    def test_time_and_values(self):
        self.assertEqual(format_time("17:05"), "5:05 PM")
        self.assertEqual(format_time("00:30"), "12:30 AM")
        self.assertEqual(display_value("contacted_bank", "unknown"), "Not sure")
        self.assertEqual(display_value("caller_name", None), "Not provided")

    def test_display_report_covers_every_pdf_field(self):
        shown = display_report({"amount_inr": 5000})
        self.assertEqual(shown["amount_inr"], "INR 5,000")
        self.assertEqual(shown["fraud_type"], "Not provided")


if __name__ == "__main__":
    unittest.main()
