"""Offline tests: a fake agent stands in for the LLM.

Run from the repository root:  python -m unittest discover -s tests
"""
import os
import random
import sys
import unittest
from types import SimpleNamespace
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from consensus import parse_opinion, weighted_consensus
from router import keyword_triage, llm_triage, process_router_query, route
import utils
from utils import _extract_answer_letter, _extract_yes_no_maybe, create_question

LETTERS = ["A", "B", "C", "D"]
CASE = "A diabetic man has chest pain. Options: (A) x (B) y (C) z (D) w"


def reply(answer, confidence):
    return f"Answer: ({answer})\nConfidence: {confidence}\nReason: because."


def fake_agents(script):
    """script: role -> list of replies, used in order (last one repeats)."""
    calls = []

    class FakeAgent:
        def __init__(self, instruction, role, model_info=None):
            self.role = role

        def chat(self, message, img_path=None, temperature=None, max_tokens=None):
            calls.append((self.role, message))
            replies = script[self.role]
            return replies.pop(0) if len(replies) > 1 else replies[0]

    return FakeAgent, calls


def everyone(text):
    roles = ["General Physician", "Cardiologist", "Endocrinologist", "Clinical Pharmacist"]
    return {role: [text] for role in roles}


def opinion(answer, confidence, relevance, name="s"):
    return {"specialist": name, "answer": answer, "self_confidence": confidence,
            "relevance": relevance, "text": ""}


class ParseTests(unittest.TestCase):
    def test_reads_answer_and_percent(self):
        self.assertEqual(parse_opinion("**Answer:** (B)\nConfidence: 80", LETTERS), ("B", 0.8))
        self.assertEqual(parse_opinion("Answer: c\nConfidence: 0.4", LETTERS), ("C", 0.4))

    def test_no_answer_line_is_abstention(self):
        self.assertIsNone(parse_opinion("Options (A) and (B) are both wrong.", LETTERS)[0])
        self.assertIsNone(parse_opinion("Answer: Aspirin", LETTERS)[0])

    def test_yes_no_maybe(self):
        self.assertEqual(parse_opinion("Answer: maybe", ["yes", "no", "maybe"])[0], "maybe")


class ConsensusTests(unittest.TestCase):
    def test_relevant_confident_minority_outweighs_majority(self):
        result = weighted_consensus([
            opinion("A", 0.9, 1.0, "cardio"), opinion("B", 0.4, 0.3), opinion("B", 0.4, 0.3)])
        self.assertEqual(result["winner"], "A")
        self.assertEqual(len(result["dissent"]), 2)

    def test_single_opinion_is_not_certainty(self):
        self.assertAlmostEqual(weighted_consensus([opinion("A", 0.4, 1.0)])["confidence"], 0.4)

    def test_all_abstain(self):
        result = weighted_consensus([opinion(None, 0.5, 1.0)])
        self.assertIsNone(result["winner"])
        self.assertIsNone(result["confidence"])


class TriageTests(unittest.TestCase):
    def test_keywords_ignore_options(self):
        scores = keyword_triage("I have a sore throat. Options: (A) diabetes (B) angina")
        self.assertEqual(scores["cardiology"], 0.0)
        self.assertEqual(scores["endocrinology"], 0.0)

    def test_llm_scores_with_fallback(self):
        agent, _ = fake_agents({"triage": ["cardiology: 9\nendocrinology: 2"]})
        scores = llm_triage("My metformin dose", agent)
        self.assertEqual((scores["cardiology"], scores["endocrinology"]), (0.9, 0.2))
        self.assertGreater(scores["pharmacy"], 0)


class RoutingTests(unittest.TestCase):
    def run_route(self, script, **kwargs):
        agent, calls = fake_agents(script)
        return route(CASE, "fake-model", LETTERS, triage="keyword", agent_factory=agent, **kwargs), calls

    def test_stops_after_two_when_they_agree(self):
        run, calls = self.run_route(everyone(reply("A", 90)))
        self.assertEqual(len(calls), 2)
        self.assertTrue(run["settled"])

    def test_escalates_on_disagreement(self):
        script = everyone(reply("A", 90))
        script["General Physician"] = [reply("B", 90)]
        run, calls = self.run_route(script)
        self.assertGreater(len(calls), 2)
        self.assertEqual(run["trace"][1]["action"], "escalate")
        self.assertEqual(run["result"]["winner"], "A")

    def test_low_confidence_exhausts_budget_then_reconsiders_once(self):
        run, calls = self.run_route(everyone(reply("A", 30)))
        self.assertEqual(len(calls), 8)
        self.assertEqual([t["action"] for t in run["trace"]],
                         ["start", "escalate", "escalate", "reconsider"])
        self.assertIn("Other specialists' opinions", calls[-1][1])
        self.assertFalse(run["settled"])

    def test_budget_of_one(self):
        run, calls = self.run_route(everyone(reply("A", 90)), max_specialists=1)
        self.assertEqual(len(calls), 1)
        self.assertTrue(run["settled"])


class RetrievalAndShuffleTests(unittest.TestCase):
    def test_long_case_is_searched_by_terms_then_narrowed(self):
        searched = []

        def search(query, k=3):
            searched.append(query)
            return [{"display": "x"}] if query == "brain metastasis" else []

        agent, _ = fake_agents({"search": ["brain metastasis hemorrhage"]})
        case = "A woman has had a dull diffuse headache for ten days with some nausea and vomiting."
        utils._search_query_cache.clear()
        with mock.patch.object(utils, "Agent", agent), \
                mock.patch.object(utils, "_rag_retrieve_structured", search):
            _, citations = utils.get_rag_evidence_and_citations(case + " Options: (A) y", True)
        self.assertEqual(searched, ["brain metastasis hemorrhage", "brain metastasis"])
        self.assertEqual(len(citations), 1)

    def test_option_order_is_repeatable(self):
        sample = {"question": "Q?", "options": {k: k.lower() for k in "ABCDE"}}
        first = create_question(sample, "medqa")[0]
        random.seed(123)
        self.assertEqual(create_question(sample, "medqa")[0], first)


class OutputTests(unittest.TestCase):
    def decide(self, text, valid):
        agent, _ = fake_agents(everyone(text))
        args = SimpleNamespace(use_rag=False, triage="keyword")
        return process_router_query(CASE, "fake-model", args, valid, agent_factory=agent)

    def test_answer_is_gradable(self):
        letter = self.decide(reply("C", 90), LETTERS)
        self.assertEqual(_extract_answer_letter(letter["answer"]), "C")
        word = self.decide("Answer: no\nConfidence: 90", ["yes", "no", "maybe"])
        self.assertEqual(_extract_yes_no_maybe(word["answer"]), "no")

    def test_unusable_replies_are_flagged(self):
        decision = self.decide("I am not sure.", LETTERS)
        self.assertEqual(decision["answer"], "")
        self.assertIsNone(decision["explanation"]["confidence"])
        self.assertTrue(decision["explanation"]["needs_human_review"])


if __name__ == "__main__":
    unittest.main()
