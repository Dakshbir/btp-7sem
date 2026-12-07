"""Offline tests for compare_results.py."""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from compare_results import mcnemar, recalibrated_ece, summarize, wilson


def rows(correct, conf=None):
    return [{"question": f"q{i}", "correct": c, "confidence": conf,
             "usage": {"calls": 2, "prompt_tokens": 100, "completion_tokens": 50}}
            for i, c in enumerate(correct)]


class CompareTests(unittest.TestCase):
    def test_mcnemar_counts_only_disagreements(self):
        a = rows([True, True, True, False])
        b = rows([True, False, False, False])
        self.assertEqual(mcnemar(a, b)[:3], (4, 2, 0))
        self.assertEqual(mcnemar(a, a)[3], 1.0)

    def test_summary(self):
        s = summarize({"name": "basic", "dataset": "medqa", "failed": 1,
                       "rows": rows([True, False], conf=0.9)})
        self.assertEqual((s["accuracy"], s["calls"], s["tokens"], s["with_confidence"]),
                         (0.5, 2, 150, 2))
        self.assertAlmostEqual(s["ece"], 0.4)
        lo, hi = wilson(1, 2)
        self.assertTrue(lo < 0.5 < hi)

    def test_recalibration_fixes_overconfidence(self):
        # Always 95% confident, right half the time.
        pairs = [(0.95, i % 4 < 2) for i in range(40)]
        self.assertLess(recalibrated_ece(pairs), 0.1)
        self.assertIsNone(recalibrated_ece(pairs[:10]))


if __name__ == "__main__":
    unittest.main()
