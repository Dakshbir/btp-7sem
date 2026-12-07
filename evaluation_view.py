"""
The app's "Evaluation results" page: benchmark accuracy measured by main.py
against known answers, summarized by compare_results.py.

Only runs with at least MIN_QUESTIONS graded questions are shown, so pilot or
half-finished runs are never presented as results.
"""
import glob
import os
import time

from compare_results import load, mcnemar, summarize

MIN_QUESTIONS = 50
OUTPUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "output")
NAMES = {
    "router": "Adaptive specialist router (this project)",
    "basic": "Single model (baseline)",
    "self_consistency": "Single model, majority of 5 answers",
    "adaptive": "Original multi-agent system (MDAgents)",
    "intermediate": "MDAgents expert panel",
    "advanced": "MDAgents multi-team",
}
DATASETS = {
    "medqa": "MedQA: US medical licensing exam questions, 4 options",
    "pubmedqa": "PubMedQA: research questions answered yes / no / maybe",
}
BASELINE = "basic"


def _pct(x):
    return "-" if x is None else f"{x:.0%}"


def collect(output_dir=OUTPUT_DIR):
    """Returns ({dataset: [(summary, run)]}, [incomplete run descriptions])."""
    complete, incomplete = {}, []
    for path in sorted(glob.glob(os.path.join(output_dir, "*.json"))):
        try:
            run = load(path)
        except (KeyError, ValueError):
            continue
        if "pilot" in os.path.basename(path):
            continue
        summary = summarize(run)
        summary["updated"] = time.strftime("%d %b %Y", time.localtime(os.path.getmtime(path)))
        summary["model"] = os.path.basename(path).split("_")[0]
        if summary["n"] >= MIN_QUESTIONS:
            complete.setdefault(run["dataset"], []).append((summary, run))
        else:
            incomplete.append(f"{NAMES.get(run['name'], run['name'])} on {run['dataset']}: "
                              f"{summary['n']} questions so far")
    return complete, incomplete


def render(st, output_dir=OUTPUT_DIR):
    st.header("Evaluation results")
    st.write(
        "Accuracy on benchmark questions with known correct answers, measured offline. "
        "A single consultation cannot be scored this way: a patient's complaint has no answer key."
    )
    complete, incomplete = collect(output_dir)

    if not complete:
        st.info(f"No finished evaluation yet. Results appear here once an approach has been run "
                f"on at least {MIN_QUESTIONS} questions.")
    for dataset, entries in complete.items():
        st.subheader(DATASETS.get(dataset, dataset))
        baseline = next((r for s, r in entries if r["name"] == BASELINE), None)
        rows = []
        for s, run in sorted(entries, key=lambda e: -(e[0]["accuracy"] or 0)):
            row = {
                "Approach": NAMES.get(run["name"], run["name"]),
                "Questions": s["n"],
                "Accuracy": _pct(s["accuracy"]),
                "95% range": f"{_pct(s['ci'][0])} - {_pct(s['ci'][1])}",
                "LLM calls per question": "-" if s["calls"] is None else f"{s['calls']:.1f}",
                "Tokens per question": "-" if s["tokens"] is None else f"{s['tokens']:,.0f}",
                "Calibration error": "-" if s["ece"] is None else f"{s['ece']:.2f}",
                "Model": s["model"], "Run date": s["updated"],
            }
            if baseline is not None and run is not baseline:
                shared, better, worse, p = mcnemar(run["rows"], baseline["rows"])
                row["vs baseline"] = (f"+{better} / -{worse} questions, "
                                      + ("significant" if p < 0.05 else "not significant")
                                      + f" (p={p:.2f})")
            rows.append(row)
        st.dataframe(rows, hide_index=True, width="stretch")

    with st.expander("How to read this"):
        st.markdown(
            "- **95% range**: with about 100 questions, the true accuracy could be anywhere in this "
            "range. Overlapping ranges mean the approaches may not really differ.\n"
            "- **vs baseline**: questions this approach got right and the single model got wrong "
            "(+), and the reverse (-), with a McNemar test on the same questions.\n"
            "- **Calibration error**: how far stated confidence is from real accuracy "
            "(0 = perfect). Approaches that give no confidence show -.\n"
            "- These are exam-style questions. They test medical knowledge, not the quality of "
            "advice for real patients.")
    if incomplete:
        st.caption("Not shown yet (too few questions): " + "; ".join(incomplete))
