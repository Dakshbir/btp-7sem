"""
Figures for the end-semester report, drawn from the real result files.

  python report_figures.py      # writes report_assets/fig_*.png
"""
import json
import os

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

OUT = "report_assets"
TEAL, NAVY, SLATE, LIGHT = "#0F766E", "#0B3B5B", "#475569", "#E8F1F2"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10})
os.makedirs(OUT, exist_ok=True)


def architecture():
    stages = [
        ("Patient speech (English / Hindi)", "#FFFFFF"),
        ("Speech recognition: Whisper large-v3", LIGHT),
        ("Clinical extraction -> patient confirms", LIGHT),
        ("Digital twin: patient record across visits", LIGHT),
        ("Adaptive router: triage, start with 2, escalate", "#CDE7E3"),
        ("Specialist panel (13 roles, at most 4 consulted)", "#CDE7E3"),
        ("Weighted consensus + emergency override", "#CDE7E3"),
        ("Explanation: urgency, condition, sources, review flag", LIGHT),
        ("Spoken reply: gTTS (English / Hindi)", "#FFFFFF"),
    ]
    fig, ax = plt.subplots(figsize=(6.4, 8.2))
    ax.set_xlim(0, 10)
    ax.set_ylim(0, len(stages) * 1.0 + 0.2)
    ax.axis("off")
    for i, (label, colour) in enumerate(stages):
        y = len(stages) - 1 - i + 0.15
        core = colour == "#CDE7E3"
        ax.add_patch(FancyBboxPatch((1, y), 8, 0.62, boxstyle="round,pad=0.02,rounding_size=0.15",
                                    fc=colour, ec=TEAL if core else NAVY, lw=1.8 if core else 1.2))
        ax.text(5, y + 0.31, label, ha="center", va="center", color=NAVY,
                fontsize=10, weight="bold" if core else "normal")
        if i < len(stages) - 1:
            ax.annotate("", xy=(5, y - 0.36), xytext=(5, y - 0.02),
                        arrowprops=dict(arrowstyle="-|>", color=SLATE, lw=1.3))
    ax.text(9.35, 3.65, "core research\ncontribution", rotation=90, ha="center", va="center",
            color=TEAL, fontsize=9, weight="bold")
    fig.savefig(f"{OUT}/fig_architecture.png", dpi=220, bbox_inches="tight")
    plt.close(fig)


def router_results():
    with open("output/openai-gpt-oss-120b_medqa_router.json", encoding="utf-8") as f:
        rows = [r for r in json.load(f)["results"] if "error" not in r]

    # Reliability: stated confidence vs accuracy in bins.
    bins = [(0.6, 0.8), (0.8, 0.9), (0.9, 0.95), (0.95, 1.01)]
    xs, accs, ns = [], [], []
    for lo, hi in bins:
        inside = [r for r in rows if r["confidence"] is not None and lo <= r["confidence"] < hi]
        if inside:
            xs.append(sum(r["confidence"] for r in inside) / len(inside))
            accs.append(sum(r["correct"] for r in inside) / len(inside))
            ns.append(len(inside))
    fig, ax = plt.subplots(figsize=(4.6, 3.6))
    ax.plot([0.5, 1], [0.5, 1], "--", color="#94A3B8", label="perfect calibration")
    ax.scatter(xs, accs, s=[30 + 6 * n for n in ns], color=TEAL, zorder=3, label="router (bubble = questions)")
    for x, a, n in zip(xs, accs, ns):
        offset = {2: (-30, 2), 3: (8, -12)}.get(n, (10, 8) if n > 30 else (-34, -16))
        ax.annotate(f"n={n}", (x, a), textcoords="offset points", xytext=offset,
                    fontsize=8, color=SLATE)
    ax.set_xlim(0.5, 1.02)
    ax.set_ylim(0, 1.05)
    ax.set_xlabel("Stated confidence (weighted consensus)")
    ax.set_ylabel("Actual accuracy")
    ax.set_title("Calibration on 65 MedQA questions", color=NAVY)
    ax.legend(fontsize=8, loc="lower right")
    ax.grid(alpha=0.25)
    fig.savefig(f"{OUT}/fig_calibration.png", dpi=220, bbox_inches="tight")
    plt.close(fig)

    # Panel size used and accuracy per size.
    sizes = {}
    for r in rows:
        n = len(r["response"]["explanation"]["specialist_attribution"])
        sizes.setdefault(n, []).append(r["correct"])
    keys = sorted(sizes)
    fig, ax = plt.subplots(figsize=(4.6, 3.4))
    bars = ax.bar([f"{k} specialists" for k in keys], [len(sizes[k]) for k in keys], color=[TEAL, NAVY][:len(keys)])
    for b, k in zip(bars, keys):
        acc = sum(sizes[k]) / len(sizes[k])
        ax.text(b.get_x() + b.get_width() / 2, b.get_height() + 1, f"{len(sizes[k])} questions\n{acc:.0%} correct",
                ha="center", fontsize=9, color=NAVY)
    ax.set_ylim(0, max(len(v) for v in sizes.values()) * 1.3)
    ax.set_ylabel("Questions")
    ax.set_title("How many specialists the router consulted", color=NAVY)
    ax.spines[["top", "right"]].set_visible(False)
    fig.savefig(f"{OUT}/fig_panel_size.png", dpi=220, bbox_inches="tight")
    plt.close(fig)
    return {k: (len(v), sum(v)) for k, v in sizes.items()}


def pilot_cost():
    # Tokens per question measured in the 2-question pilot (same 2 questions, same model).
    data = [("Router\n(this project)", 2623), ("Self-consistency\n(5 samples)", 4227),
            ("Single model\n(MDAgents basic)", 9806), ("MDAgents\nadaptive", 11491)]
    fig, ax = plt.subplots(figsize=(5.6, 3.3))
    bars = ax.barh([d[0] for d in data][::-1], [d[1] for d in data][::-1],
                   color=[SLATE, SLATE, SLATE, TEAL])
    for b in bars:
        ax.text(b.get_width() + 150, b.get_y() + b.get_height() / 2, f"{b.get_width():,.0f}",
                va="center", fontsize=9, color=NAVY)
    ax.set_xlabel("Tokens per question (pilot, 2 MedQA questions)")
    ax.set_xlim(0, 13500)
    ax.spines[["top", "right"]].set_visible(False)
    fig.savefig(f"{OUT}/fig_cost.png", dpi=220, bbox_inches="tight")
    plt.close(fig)


if __name__ == "__main__":
    architecture()
    print(router_results())
    pilot_cost()
    print("figures written to", OUT)
