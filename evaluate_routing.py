"""
Measures routing accuracy against labelled cases (dataset/routing_cases.jsonl).

  python evaluate_routing.py                 keyword triage, no API calls
  python evaluate_routing.py --triage llm    one fast-model call per case

Each case lists the non-GP specialists it needs ('expected'); the General
Physician is always consulted, so is not scored. This scores which specialists
triage marks as relevant, not how many the router ends up consulting.
"""
import argparse
import json
import os

from router import RELEVANT, keyword_triage, llm_triage
from specialists import GENERALIST

DEFAULT_CASES = os.path.join(os.path.dirname(os.path.abspath(__file__)), "dataset", "routing_cases.jsonl")


def score(cases, triage):
    tp = fp = fn = exact = 0
    misses = []
    for case in cases:
        scores = triage(case["case"])
        predicted = {k for k, v in scores.items() if k != GENERALIST and v >= RELEVANT}
        expected = set(case["expected"])
        tp += len(predicted & expected)
        fp += len(predicted - expected)
        fn += len(expected - predicted)
        if predicted == expected:
            exact += 1
        else:
            misses.append((case["id"], sorted(expected), sorted(predicted)))
    precision = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 0.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    return {"precision": precision, "recall": recall, "f1": f1,
            "exact_match": exact / len(cases), "misses": misses}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--cases", default=DEFAULT_CASES)
    parser.add_argument("--triage", choices=["keyword", "llm"], default="keyword")
    args = parser.parse_args()

    with open(args.cases, encoding="utf-8") as f:
        cases = [json.loads(line) for line in f if line.strip()]
    report = score(cases, llm_triage if args.triage == "llm" else keyword_triage)

    unreviewed = sum(not c.get("reviewed") for c in cases)
    print(f"{len(cases)} cases, triage={args.triage}")
    if unreviewed:
        print(f"WARNING: {unreviewed} labels are unreviewed drafts; do not report these numbers.")
    for name in ("precision", "recall", "f1", "exact_match"):
        print(f"{name:<12}{report[name]:.3f}")
    for case_id, expected, predicted in report["misses"]:
        print(f"  {case_id}: expected {expected}, got {predicted}")


if __name__ == "__main__":
    main()
