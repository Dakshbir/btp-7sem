"""Offline tests for the step 1 fixes in utils.py (no API calls)."""
import os
import sys
import unittest
from types import SimpleNamespace
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import utils
from utils import consensus_confidence, extract_answer, majority_vote, parse_difficulty


class DifficultyTests(unittest.TestCase):
    def test_marker_beats_restated_menu(self):
        reply = "Options were 1) basic 2) intermediate 3) advanced.\nFINAL COMPLEXITY: **advanced**"
        self.assertEqual(parse_difficulty(reply), "advanced")

    def test_last_named_level_without_marker(self):
        self.assertEqual(parse_difficulty("Not basic. I would say intermediate."), "intermediate")

    def test_never_none(self):
        for reply in ("", None, "no idea"):
            self.assertEqual(parse_difficulty(reply), "intermediate")


class AnswerTests(unittest.TestCase):
    def test_letters_and_yes_no_maybe(self):
        self.assertEqual(extract_answer("Answer: (C) Aspirin"), "C")
        self.assertEqual(extract_answer("(a) is weak, so Answer: maybe"), "maybe")
        self.assertEqual(extract_answer("I conclude no."), "no")
        self.assertIsNone(extract_answer(""))

    def test_yes_no_maybe_votes(self):
        info = consensus_confidence(["Answer: yes", "Answer: no", "Answer: yes"])
        self.assertEqual((info["winner"], round(info["confidence"], 2)), ("yes", 0.67))
        self.assertEqual(majority_vote({0.0: "Answer: no", 0.5: "Answer: yes", 1.0: "Answer: no"}),
                         "Answer: no")

    def test_single_answer_has_no_confidence(self):
        info = consensus_confidence(["Answer: (B)"])
        self.assertEqual((info["winner"], info["confidence"]), ("B", None))


class SelfConsistencyTests(unittest.TestCase):
    def test_majority_wins_and_calls_are_counted(self):
        replies = iter(["Answer: (A)", "Answer: (B)", "Answer: (B)"])

        class FakeAgent:
            def __init__(self, **_):
                pass

            def chat(self, *_, **__):
                utils._count(SimpleNamespace(usage=SimpleNamespace(prompt_tokens=10, completion_tokens=5)))
                return next(replies)

        utils.reset_usage()
        args = SimpleNamespace(sc_samples=3, use_rag=False)
        with mock.patch.object(utils, "Agent", FakeAgent):
            out = utils.process_self_consistency_query("Q?", "m", args)
        self.assertTrue(out["answer"].endswith("Answer: (B)"))
        self.assertAlmostEqual(out["explanation"]["confidence"], 2 / 3)
        self.assertEqual(utils.reset_usage(), {"calls": 3, "prompt_tokens": 30, "completion_tokens": 15})


class QuotaErrorTests(unittest.TestCase):
    def test_daily_limit_fails_fast_with_a_clear_message(self):
        import httpx
        from openai import RateLimitError
        err = RateLimitError("Rate limit reached for model `openai/gpt-oss-120b` on tokens per day "
                             "(TPD). Please try again in 3m23.4s.",
                             response=httpx.Response(429, request=httpx.Request("POST", "https://x")),
                             body=None)
        calls = []

        def fail():
            calls.append(1)
            raise err
        with self.assertRaises(RateLimitError):
            utils._with_retry(fail)
        self.assertEqual(len(calls), 1)  # no pointless retries
        with mock.patch.dict(os.environ, {"GENAI_API_KEY": ""}):
            with self.assertRaises(RuntimeError) as caught:
                utils._gemini_fallback_generate([], original_error=err)
        self.assertIn("daily token limit", str(caught.exception))
        self.assertIn("3m23s", str(caught.exception))


if __name__ == "__main__":
    unittest.main()
