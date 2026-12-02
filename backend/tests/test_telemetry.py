import os
import unittest
from unittest import mock

from app.core.telemetry import TurnStats, preview


class Telemetry(unittest.TestCase):
    def test_percentiles_by_path(self):
        s = TurnStats()
        for v in range(1, 101):
            s.record("fast", v / 100)
        s.record(None, 2.0)
        out = s.summary()
        self.assertEqual(out["fast"]["count"], 100)
        self.assertAlmostEqual(out["fast"]["p50"], 0.5, delta=0.02)
        self.assertAlmostEqual(out["fast"]["p95"], 0.95, delta=0.02)
        self.assertEqual(out["unknown"]["count"], 1)
        self.assertEqual(out["all"]["count"], 101)

    def test_window_is_bounded(self):
        s = TurnStats(window=5)
        for v in range(100):
            s.record("p", v)
        self.assertEqual(s.summary()["p"]["count"], 5)

    def test_preview_hides_speech_by_default(self):
        with mock.patch.dict(os.environ, {}, clear=False):
            os.environ.pop("LOG_CONTENT", None)
            self.assertEqual(preview("my otp is 1234"), "<14 chars>")
        with mock.patch.dict(os.environ, {"LOG_CONTENT": "1"}):
            self.assertIn("my otp", preview("my otp is 1234"))


if __name__ == "__main__":
    unittest.main()
