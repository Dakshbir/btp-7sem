"""Offline tests for pipeline.py (no API calls)."""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from digital_twin import PatientState
from extraction import parse_extraction
from pipeline import run

REPLY = ('{"age": 62, "history": ["diabetes"], "medications": ["Metformin"], '
         '"symptoms": [{"complaint": "chest heaviness", "since": "morning"}]}')


class PipelineTests(unittest.TestCase):
    def go(self, answers, **kw):
        seen = {}
        replies = iter(answers)

        def recommender(context, model, use_rag):
            seen["context"] = context
            return {"spoken": "See a doctor within a day.", "explanation": {}}

        state, result = run("hello", ask=lambda _: next(replies), show=lambda _: None,
                            extractor=lambda t: parse_extraction(REPLY),
                            recommender=recommender, **kw)
        return state, result, seen

    def test_confirmed_record_reaches_the_specialists(self):
        _, result, seen = self.go(["yes"])
        for expected in ("62", "diabetes", "Metformin", "Current presentation: chest heaviness"):
            self.assertIn(expected, seen["context"])
        self.assertEqual(result["spoken_patient"], "See a doctor within a day.")

    def test_quit_skips_the_specialists(self):
        state, result, seen = self.go(["quit"])
        self.assertEqual((state, result, seen), (None, None, {}))

    def test_earlier_record_is_kept(self):
        old = PatientState("p7", history=["Hypertension"], medications=["metformin", "warfarin"],
                           symptoms_timeline=[{"t": "visit 2026-11-01", "complaint": "dizzy"}])
        state, _, seen = self.go(["haan"], patient=old, visit_date="2026-12-07")
        self.assertIn("- visit 2026-11-01: dizzy", seen["context"])
        self.assertIn("- visit 2026-12-07: chest heaviness (since morning)", seen["context"])
        self.assertEqual(state.patient_id, "p7")
        self.assertEqual(state.medications, ["metformin", "warfarin"])  # no duplicate
        self.assertIn("warfarin", seen["context"])
        self.assertIn("diabetes", seen["context"])

    def test_hindi_reply_is_translated_and_failure_falls_back(self):
        _, result, _ = self.go(["yes"], language="hi", translator=lambda t, l: "HI:" + t)
        self.assertEqual(result["spoken_patient"], "HI:See a doctor within a day.")

        def broken(t, l):
            raise ValueError("down")
        _, result, _ = self.go(["yes"], language="hi", translator=broken)
        self.assertIn("See a doctor within a day.", result["spoken_patient"])


if __name__ == "__main__":
    unittest.main()
