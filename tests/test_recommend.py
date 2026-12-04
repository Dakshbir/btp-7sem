"""Offline tests for recommend.py with a fake agent."""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from recommend import recommend
from test_router import everyone, fake_agents


def opinion(urgency, confidence=90):
    return f"Answer: {urgency}\nConfidence: {confidence}\nCondition: angina\nAdvice: rest\nReason: x"


class RecommendTests(unittest.TestCase):
    def run_case(self, script, moderator="Condition: angina\nSupporters: 1, 2\nAdvice: Rest."):
        script["moderator"] = [moderator]
        agent, _ = fake_agents(script)
        return recommend("chest pain", "fake-model", use_rag=False, triage="keyword",
                         agent_factory=agent)

    def test_agreement_gives_clear_recommendation(self):
        out = self.run_case(everyone(opinion("urgent")))
        e = out["explanation"]
        self.assertEqual((e["answer"], e["condition"], e["condition_support"]), ("urgent", "angina", 1.0))
        self.assertFalse(e["needs_human_review"])
        self.assertIn("within a day", out["spoken"])

    def test_minority_emergency_is_not_outvoted(self):
        script = everyone(opinion("routine"))
        script["Cardiologist"] = [opinion("emergency", 40)]
        out = self.run_case(script)
        self.assertEqual(out["explanation"]["answer"], "emergency")
        self.assertIsNone(out["explanation"]["confidence"])
        self.assertTrue(out["explanation"]["needs_human_review"])

    def test_foreign_emergency_number_is_replaced(self):
        out = self.run_case(everyone(opinion("emergency")),
                            moderator="Condition: stroke\nSupporters: 1\nAdvice: Call 911.")
        self.assertNotIn("911", out["spoken"])
        self.assertIn("112", out["spoken"])

    def test_unparseable_moderator_flags_review(self):
        e = self.run_case(everyone(opinion("routine")), moderator="no idea")["explanation"]
        self.assertIsNone(e["condition_support"])
        self.assertTrue(e["needs_human_review"])

    def test_no_usable_opinion(self):
        out = self.run_case(everyone("cannot say"))
        self.assertIsNone(out["explanation"]["answer"])
        self.assertIn("could not assess", out["spoken"])


if __name__ == "__main__":
    unittest.main()
