"""Offline tests for extraction.py and intake.py."""
import json
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from digital_twin import render_state_as_context
from extraction import parse_extraction, summarize, to_patient_state
from intake import confirm

REPLY = json.dumps({
    "age": 62, "sex": None, "history": ["diabetes"], "medications": ["metformin"],
    "allergies": ["penicillin"], "symptoms": [{"complaint": "chest heaviness", "since": "morning"}],
    "denied_symptoms": ["fever"], "vitals": {"bp": "150/90", "hr": None},
})


class ExtractionTests(unittest.TestCase):
    def test_record_reaches_the_twin_context(self):
        state = to_patient_state(parse_extraction(f"```json\n{REPLY}\n```"))
        context = render_state_as_context(state)
        for expected in ("62", "diabetes", "metformin", "Allergy: penicillin",
                         "chest heaviness (since morning)", "do not have: fever", "BP 150/90"):
            self.assertIn(expected, context)
        self.assertNotIn("HR", context)

    def test_missing_and_implausible_values_stay_empty(self):
        data = parse_extraction('{"age": 900, "sex": "unknown"}')
        self.assertEqual((data["age"], data["sex"], data["medications"]), (None, None, []))
        self.assertIn("Medicines: not mentioned", summarize(data))

    def test_bad_reply_raises(self):
        for bad in ("", "I could not do that", "{not json}"):
            with self.assertRaises(ValueError):
                parse_extraction(bad)


class ConfirmTests(unittest.TestCase):
    def run_confirm(self, answers):
        seen = []

        def extractor(text):
            seen.append(text)
            return parse_extraction(REPLY)

        replies = iter(answers)
        data, _ = confirm("hello", ask=lambda _: next(replies), show=lambda _: None,
                          extractor=extractor)
        return data, seen

    def test_correction_is_re_extracted(self):
        data, seen = self.run_confirm(["I am 63", "yes"])
        self.assertIsNotNone(data)
        self.assertEqual(len(seen), 2)
        self.assertIn("I am 63", seen[1])

    def test_quit_returns_nothing(self):
        self.assertIsNone(self.run_confirm(["quit"])[0])


if __name__ == "__main__":
    unittest.main()
