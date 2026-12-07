"""
Compares main.py result files: accuracy, cost and calibration per approach.

  python compare_results.py output/*_medqa_*.json
  python compare_results.py output/*_medqa_*.json --baseline basic --markdown results.md

For each file: questions graded, accuracy with a 95% interval, LLM calls and
tokens per question, how often a confidence was given, and expected
calibration error (ECE) before and after recalibration. Recalibration is
fitted on one half of the questions and measured on the other half (and the
other way round), so it is never scored on the data it was fitted to.

Against --baseline, each approach is also compared on the questions both
answered, with an exact McNemar test: with ~100 questions, differences of a
few points are usually not significant, and the report should say so.
"""
import argparse
import json
import math
import os
from math import comb

from evaluate_calibration import bucket_stats


def load(path):
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    rows = [r for r in data["results"] if "error" not in r]
    name = data.get("difficulty", os.path.basename(path))
    tag = os.path.basename(path).rsplit(".", 1)[0].split(f"_{name}", 1)[-1]
    return {"name": name + tag, "dataset": data["dataset"], "rows": rows,
            "failed": data.get("num_failed", 0), "path": path}


def wilson(k, n, z=1.96):
    if n == 0:
        return (0.0, 0.0)
    p = k / n
    centre = (p + z * z / (2 * n)) / (1 + z * z / n)
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return (max(0.0, centre - half), min(1.0, centre + half))


def ece(pairs):
    return bucket_stats([(c, k) for c, k in pairs])[1] if pairs else None


def _fit_platt(pairs, steps=2000, lr=0.5):
    """Logistic recalibration p = sigmoid(a * logit(conf) + b)."""
    a, b = 1.0, 0.0
    xs = [math.log(max(min(c, 0.999), 0.001) / (1 - max(min(c, 0.999), 0.001))) for c, _ in pairs]
    ys = [1.0 if k else 0.0 for _, k in pairs]
    for _ in range(steps):
        ga = gb = 0.0
        for x, y in zip(xs, ys):
            p = 1 / (1 + math.exp(-(a * x + b)))
            ga += (p - y) * x
            gb += p - y
        a -= lr * ga / len(xs)
        b -= lr * gb / len(xs)
    return lambda c: 1 / (1 + math.exp(-(a * math.log(max(min(c, 0.999), 0.001) / (1 - max(min(c, 0.999), 0.001))) + b)))


def recalibrated_ece(pairs):
    """Two-fold: fit on one half, score the other, and swap."""
    if len(pairs) < 20:
        return None
    halves = (pairs[0::2], pairs[1::2])
    scored = []
    for fit, test in ((halves[0], halves[1]), (halves[1], halves[0])):
        f = _fit_platt(fit)
        scored += [(f(c), k) for c, k in test]
    return ece(scored)


def mcnemar(a_rows, b_rows):
    """Exact two-sided McNemar test on questions both runs answered.
    Returns (n_shared, a_only_right, b_only_right, p_value)."""
    a = {r["question"]: r["correct"] for r in a_rows}
    b = {r["question"]: r["correct"] for r in b_rows}
    shared = a.keys() & b.keys()
    a_only = sum(1 for q in shared if a[q] and not b[q])
    b_only = sum(1 for q in shared if b[q] and not a[q])
    n = a_only + b_only
    if n == 0:
        return len(shared), 0, 0, 1.0
    tail = sum(comb(n, i) for i in range(0, min(a_only, b_only) + 1)) / 2 ** n
    return len(shared), a_only, b_only, min(1.0, 2 * tail)


def summarize(run):
    rows = run["rows"]
    n = len(rows)
    k = sum(1 for r in rows if r["correct"])
    usage = [r.get("usage") for r in rows if r.get("usage")]
    pairs = [(r["confidence"], bool(r["correct"])) for r in rows if r.get("confidence") is not None]
    lo, hi = wilson(k, n)

    def mean(key):
        return sum(u[key] for u in usage) / len(usage) if usage else None

    return {
        "approach": run["name"], "dataset": run["dataset"], "n": n, "failed": run["failed"],
        "accuracy": k / n if n else None, "ci": (lo, hi),
        "calls": mean("calls"),
        "tokens": (mean("prompt_tokens") + mean("completion_tokens")) if usage else None,
        "with_confidence": len(pairs), "ece": ece(pairs), "ece_recal": recalibrated_ece(pairs),
    }


def fmt(x, pct=False, digits=2):
    if x is None:
        return "-"
    return f"{x:.0%}" if pct else f"{x:.{digits}f}"


def table(summaries, comparisons):
    head = ("| Dataset | Approach | n (failed) | Accuracy [95% CI] | Calls/q | Tokens/q | "
            "With confidence | ECE | ECE recalibrated |")
    lines = [head, "|" + "---|" * 9]
    for s in summaries:
        lines.append(
            f"| {s['dataset']} | {s['approach']} | {s['n']} ({s['failed']}) | "
            f"{fmt(s['accuracy'], True)} [{fmt(s['ci'][0], True)}-{fmt(s['ci'][1], True)}] | "
            f"{fmt(s['calls'], digits=1)} | {fmt(s['tokens'], digits=0)} | {s['with_confidence']} | "
            f"{fmt(s['ece'])} | {fmt(s['ece_recal'])} |")
    if comparisons:
        lines += ["", "| Dataset | Approach vs baseline | Shared questions | Only approach right | "
                      "Only baseline right | McNemar p |", "|" + "---|" * 6]
        for dataset, name, base, (n, a, b, p) in comparisons:
            lines.append(f"| {dataset} | {name} vs {base} | {n} | {a} | {b} | {p:.3f} |")
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("paths", nargs="+")
    parser.add_argument("--baseline", default="basic", help="approach to compare the others against")
    parser.add_argument("--markdown", help="also write the tables to this file")
    args = parser.parse_args()

    runs = [load(p) for p in args.paths]
    summaries = [summarize(r) for r in runs]
    comparisons = []
    for base in (r for r in runs if r["name"] == args.baseline):
        for other in runs:
            if other is not base and other["dataset"] == base["dataset"]:
                comparisons.append((base["dataset"], other["name"], base["name"],
                                    mcnemar(other["rows"], base["rows"])))
    text = table(summaries, comparisons)
    print(text)
    if args.markdown:
        with open(args.markdown, "w", encoding="utf-8") as f:
            f.write(text + "\n")


if __name__ == "__main__":
    main()
