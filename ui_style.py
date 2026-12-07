"""
Look and feel for app.py: colours, CSS and small HTML building blocks.

Palette follows clinical apps such as Ada Health and Practo: a calm teal as the
brand colour, slate text on a near-white background, and urgency shown with
traffic-light colours that are always paired with a word and an icon, never
colour alone.
"""
from html import escape

TEAL, TEAL_DARK, NAVY = "#0F766E", "#115E59", "#0B3B5B"
URGENCY = {
    #             label,               colour,   tint,      icon
    "self-care": ("Self-care at home", "#15803D", "#ECFDF3", "🏠"),
    "routine": ("Routine appointment", "#1D4ED8", "#EFF6FF", "📅"),
    "urgent": ("See a doctor within a day", "#B45309", "#FFFBEB", "⚠️"),
    "emergency": ("Emergency: call 112 now", "#B91C1C", "#FEF2F2", "🚨"),
    "unknown": ("Could not assess", "#475569", "#F1F5F9", "❔"),
}
STEPS = ["Describe", "Confirm", "Consult", "Advice"]

CSS = f"""
<style>
.block-container {{ padding-top: 3.2rem; max-width: 1180px; }}
h1, h2, h3 {{ color: {NAVY}; letter-spacing: -0.01em; }}
[data-testid="stSidebar"] {{ border-right: 1px solid #D5E3E5; }}

.hero {{
  background: linear-gradient(120deg, {TEAL} 0%, {NAVY} 100%);
  color: #fff; border-radius: 18px; padding: 1.5rem 1.8rem; margin-bottom: 1.2rem;
  box-shadow: 0 8px 24px rgba(11, 59, 91, 0.18);
}}
.hero h1 {{ color: #fff; font-size: 1.75rem; margin: 0 0 .35rem 0; padding: 0; }}
.hero p {{ margin: 0; opacity: .92; font-size: 1rem; }}
.hero .tag {{
  display: inline-block; background: rgba(255,255,255,.16); border: 1px solid rgba(255,255,255,.3);
  border-radius: 999px; padding: .15rem .7rem; font-size: .78rem; margin-bottom: .6rem;
}}

.stepper {{ display: flex; gap: .5rem; margin: 0 0 1.3rem 0; }}
.step {{
  flex: 1; display: flex; align-items: center; gap: .55rem; background: #fff;
  border: 1px solid #D5E3E5; border-radius: 12px; padding: .6rem .8rem; color: #64748B;
  font-weight: 600; font-size: .92rem;
}}
.step .num {{
  width: 1.7rem; height: 1.7rem; border-radius: 50%; display: grid; place-items: center;
  background: #E2E8F0; color: #475569; font-size: .85rem;
}}
.step.done {{ color: {TEAL_DARK}; }}
.step.done .num {{ background: {TEAL}; color: #fff; }}
.step.active {{ border-color: {TEAL}; color: {NAVY}; box-shadow: 0 0 0 3px rgba(15,118,110,.12); }}
.step.active .num {{ background: {NAVY}; color: #fff; }}

[class*="st-key-card_"] {{
  background: #fff; border-radius: 16px !important; border-color: #DCE6EA !important;
  box-shadow: 0 2px 10px rgba(15, 23, 42, 0.04); padding: 1.1rem 1.2rem;
}}
.card-title {{ font-weight: 700; color: {NAVY}; font-size: 1.12rem; margin-bottom: .2rem; }}
.card-sub {{ color: #64748B; font-size: .9rem; margin-bottom: .6rem; }}

.facts {{ display: grid; grid-template-columns: repeat(auto-fill, minmax(230px, 1fr)); gap: .7rem; }}
.fact {{ background: #F8FAFC; border: 1px solid #E2E8F0; border-radius: 12px; padding: .65rem .8rem; }}
.fact .k {{ font-size: .74rem; text-transform: uppercase; letter-spacing: .05em; color: #64748B; }}
.fact .v {{ font-weight: 600; color: #0F172A; margin-top: .15rem; }}
.fact .v.empty {{ color: #94A3B8; font-weight: 500; font-style: italic; }}
.chip {{
  display: inline-block; background: #E6F4F1; color: {TEAL_DARK}; border-radius: 999px;
  padding: .12rem .6rem; margin: .12rem .2rem .12rem 0; font-size: .86rem; font-weight: 600;
}}
.chip.neg {{ background: #F1F5F9; color: #475569; text-decoration: line-through; }}
.chip.warn {{ background: #FEF2F2; color: #B91C1C; }}

.urgency {{ border-radius: 16px; padding: 1.1rem 1.3rem; border-left: 8px solid; margin-bottom: .8rem; }}
.urgency .lvl {{ font-size: 1.35rem; font-weight: 800; display: flex; gap: .55rem; align-items: center; }}
.urgency .msg {{ margin-top: .5rem; font-size: 1.02rem; line-height: 1.55; color: #1E293B; }}

.review {{
  background: #FFFBEB; border: 1px solid #FCD34D; color: #92400E; border-radius: 12px;
  padding: .7rem .9rem; margin: .4rem 0 .8rem 0; font-size: .95rem;
}}

.spec {{ border: 1px solid #E2E8F0; border-radius: 14px; padding: .8rem 1rem; background: #fff; height: 100%; }}
.spec .name {{ font-weight: 700; color: {NAVY}; }}
.badge {{ font-size: .75rem; font-weight: 700; padding: .12rem .5rem; border-radius: 999px; }}
.badge.agree {{ background: #ECFDF3; color: #15803D; }}
.badge.dissent {{ background: #FEF2F2; color: #B91C1C; }}
.spec .row {{ margin-top: .35rem; color: #334155; font-size: .92rem; }}

.bar {{ display: flex; align-items: center; gap: .6rem; margin: .3rem 0; font-size: .9rem; }}
.bar .lbl {{ width: 150px; color: #334155; }}
.bar .track {{ flex: 1; background: #E2E8F0; border-radius: 999px; height: .55rem; overflow: hidden; }}
.bar .fill {{ height: 100%; background: linear-gradient(90deg, #14B8A6, {TEAL}); }}
.bar .pct {{ width: 44px; text-align: right; color: #475569; font-variant-numeric: tabular-nums; }}

.source {{ padding: .5rem 0; border-bottom: 1px dashed #E2E8F0; font-size: .93rem; }}
.source:last-child {{ border-bottom: none; }}

.footer {{ color: #64748B; font-size: .82rem; text-align: center; margin-top: 2rem; }}
div.stButton > button[kind="primary"], div.stDownloadButton > button {{ border-radius: 10px; font-weight: 600; }}
div.stButton > button {{ border-radius: 10px; }}
[data-testid="stMetric"] {{
  background: #F8FAFC; border: 1px solid #E2E8F0; border-radius: 12px; padding: .6rem .8rem;
}}
</style>
"""


def hero(title, subtitle, tag="AI specialist panel · evidence-linked"):
    return (f'<div class="hero"><span class="tag">{escape(tag)}</span>'
            f"<h1>{escape(title)}</h1><p>{escape(subtitle)}</p></div>")


def stepper(current):
    """current: index of the active step (0-3); earlier steps show as done."""
    parts = []
    for i, name in enumerate(STEPS):
        state = "done" if i < current else "active" if i == current else ""
        mark = "✓" if i < current else str(i + 1)
        parts.append(f'<div class="step {state}"><span class="num">{mark}</span>{name}</div>')
    return f'<div class="stepper">{"".join(parts)}</div>'


def card_title(title, sub=""):
    sub_html = f'<div class="card-sub">{escape(sub)}</div>' if sub else ""
    return f'<div class="card-title">{escape(title)}</div>{sub_html}'


def chips(items, kind=""):
    return "".join(f'<span class="chip {kind}">{escape(str(i))}</span>' for i in items)


def fact(label, value_html):
    empty = not value_html
    return (f'<div class="fact"><div class="k">{escape(label)}</div>'
            f'<div class="v{" empty" if empty else ""}">{value_html or "not mentioned"}</div></div>')


def facts_grid(data, vitals_names):
    symptoms = [s["complaint"] + (f" · since {s['since']}" if s["since"] else "") for s in data["symptoms"]]
    readings = [f"{vitals_names[k]}: {v}" for k, v in data["vitals"].items()]
    who = " · ".join(str(x) for x in (data["age"] and f"{data['age']} years", data["sex"]) if x)
    cells = [
        fact("Patient", escape(who)),
        fact("Symptoms", chips(symptoms)),
        fact("Does not have", chips(data["denied_symptoms"], "neg")),
        fact("Existing conditions", chips(data["history"])),
        fact("Medicines", chips(data["medications"])),
        fact("Allergies", chips(data["allergies"], "warn")),
        fact("Readings", chips(readings)),
    ]
    return f'<div class="facts">{"".join(cells)}</div>'


def urgency_banner(level, message):
    label, colour, tint, icon = URGENCY.get(level, URGENCY["unknown"])
    body = escape(message).replace("\n", "<br>")
    return (f'<div class="urgency" style="background:{tint};border-color:{colour}">'
            f'<div class="lvl" style="color:{colour}">{icon} {escape(label)}</div>'
            f'<div class="msg">{body}</div></div>')


def review_note(reasons):
    return ('<div class="review">🩺 <b>Please have a doctor check this.</b> '
            + escape("; ".join(reasons)) + "</div>")


def specialist_card(a):
    agreed = a.get("agreed_with_final")
    badge = ("" if agreed is None else
             '<span class="badge agree">agrees</span>' if agreed else
             '<span class="badge dissent">differs</span>')
    return (f'<div class="spec"><div class="name">{escape(a["role"])} {badge}</div>'
            f'<div class="row"><b>Urgency:</b> {escape(str(a.get("urgency") or "-"))}</div>'
            f'<div class="row"><b>Thinks it is:</b> {escape(str(a.get("condition") or "-"))}</div></div>')


def relevance_bars(relevance, names):
    rows = []
    for key, score in sorted(relevance.items(), key=lambda kv: -kv[1]):
        if score <= 0:
            continue
        pct = max(0.0, min(1.0, float(score)))
        rows.append(f'<div class="bar"><span class="lbl">{escape(names.get(key, key))}</span>'
                    f'<span class="track"><span class="fill" style="width:{pct:.0%};display:block"></span></span>'
                    f'<span class="pct">{pct:.0%}</span></div>')
    return "".join(rows)


def source_item(c):
    title = escape(c.get("title") or "Source")
    url = escape(c.get("url") or "", quote=True)
    link = f'<a href="{url}" target="_blank">{title}</a>' if url else title
    return f'<div class="source">📄 {link}</div>'


FOOTER = ('<div class="footer">'
          "Audio is processed by Groq and spoken replies by Google; use made-up cases only.</div>")
