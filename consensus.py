"""
Weighted consensus over specialist opinions.

Each opinion's vote counts as (relevance of that specialty to this case) x
(the specialist's own stated confidence). The result keeps the dissenting
views instead of discarding them.

The 'confidence' produced here is NOT yet calibrated: it is built partly from
the model's self-reported confidence. Calibration has to be measured with
evaluate_calibration.py on graded results.
"""
import re

# Floors, so that no specialist's vote is silently worth nothing.
MIN_RELEVANCE = 0.1
MIN_SELF_CONFIDENCE = 0.05
# Used when a reply has an answer but no parseable confidence.
DEFAULT_SELF_CONFIDENCE = 0.5


def parse_opinion(text, valid_answers):
    """Reads 'Answer: ...' and 'Confidence: ...' from a specialist reply.

    Returns (answer, self_confidence). answer is None (an abstention) if there
    is no explicit 'Answer:' line naming one of valid_answers; nothing is
    guessed from letters mentioned elsewhere in the text."""
    clean = (text or "").replace("*", "")
    lookup = {str(a).lower(): str(a) for a in valid_answers}
    alternatives = "|".join(re.escape(a) for a in sorted(lookup, key=len, reverse=True))
    found = re.findall(rf"answer\s*[:\-]\s*\(?\s*({alternatives})(?![A-Za-z0-9])", clean, re.IGNORECASE)
    answer = lookup[found[-1].lower()] if found else None

    confidence = DEFAULT_SELF_CONFIDENCE
    stated = re.findall(r"confidence\s*[:\-]\s*(\d+(?:\.\d+)?)\s*(%?)", clean, re.IGNORECASE)
    if stated:
        number, percent = stated[-1]
        value = float(number)
        if percent or value > 1:
            value /= 100
        confidence = min(max(value, 0.0), 1.0)
    return answer, confidence


def weighted_consensus(opinions):
    """opinions: list of dicts with keys specialist, answer, self_confidence,
    relevance, text.

    Returns:
      winner      - answer with the largest total weight (None if all abstain)
      support     - winner's share of the total weight
      confidence  - support x the winning side's weighted mean self-confidence,
                    so a lone, unsure specialist is not reported as certain
      votes       - total weight per answer
      n           - number of opinions that gave an answer
      unanimous   - at least two answered and all agree
      dissent     - opinions that disagree with the winner
    """
    voting = [o for o in opinions if o["answer"] is not None]
    if not voting:
        return {"winner": None, "support": None, "confidence": None, "votes": {},
                "n": 0, "unanimous": False, "dissent": []}

    def weight(o):
        return max(o["relevance"], MIN_RELEVANCE) * max(o["self_confidence"], MIN_SELF_CONFIDENCE)

    votes = {}
    for o in voting:
        votes[o["answer"]] = votes.get(o["answer"], 0.0) + weight(o)

    # Ties go to the answer backed by the most relevant specialist.
    winner = max(votes, key=lambda a: (votes[a], max(o["relevance"] for o in voting if o["answer"] == a)))
    support = votes[winner] / sum(votes.values())
    backers = [o for o in voting if o["answer"] == winner]
    mean_confidence = sum(weight(o) * o["self_confidence"] for o in backers) / votes[winner]

    return {
        "winner": winner,
        "support": support,
        "confidence": support * mean_confidence,
        "votes": votes,
        "n": len(voting),
        "unanimous": len(voting) > 1 and len(votes) == 1,
        "dissent": [
            {"specialist": o["specialist"], "answer": o["answer"], "opinion": o["text"]}
            for o in voting if o["answer"] != winner
        ],
    }
