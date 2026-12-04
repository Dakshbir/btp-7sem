"""
Generates a study-ready technical documentation PDF for digital_twin.py,
covering every function's purpose, exact implementation logic, and its
connection to the DT-GPT paper this module is grounded in - written for
viva/panel preparation (see the module docstring in digital_twin.py itself
for the primary source of truth this document explains).

Run:
    python generate_digital_twin_docs.py
"""
from reportlab.lib.pagesizes import LETTER
from reportlab.lib.units import inch
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.platypus import (
    BaseDocTemplate, PageTemplate, Frame, Paragraph, Spacer, Table, TableStyle,
    PageBreak, ListFlowable, ListItem, KeepTogether, NextPageTemplate,
)
from reportlab.platypus.tableofcontents import TableOfContents

NAVY = colors.HexColor("#1B3A5C")
GOLD = colors.HexColor("#C9972A")
GREY = colors.HexColor("#555555")
LIGHT = colors.HexColor("#F2F4F7")
CODE_BG = colors.HexColor("#0F1B2A")
CODE_FG = colors.HexColor("#E6EDF3")

styles = getSampleStyleSheet()

styles.add(ParagraphStyle(name="DocTitle", fontName="Helvetica-Bold", fontSize=24,
                           textColor=NAVY, alignment=TA_CENTER, spaceAfter=6))
styles.add(ParagraphStyle(name="DocSubtitle", fontName="Helvetica-Oblique", fontSize=13,
                           textColor=GOLD, alignment=TA_CENTER, spaceAfter=4))
styles.add(ParagraphStyle(name="DocMeta", fontName="Helvetica", fontSize=11,
                           textColor=GREY, alignment=TA_CENTER, spaceAfter=2))
styles.add(ParagraphStyle(name="H1", fontName="Helvetica-Bold", fontSize=17,
                           textColor=NAVY, spaceBefore=18, spaceAfter=8))
styles.add(ParagraphStyle(name="H2", fontName="Helvetica-Bold", fontSize=13,
                           textColor=NAVY, spaceBefore=12, spaceAfter=5))
styles.add(ParagraphStyle(name="Body", fontName="Helvetica", fontSize=10.3,
                           leading=14.5, spaceAfter=7, alignment=TA_LEFT))
styles.add(ParagraphStyle(name="MyBullet", fontName="Helvetica", fontSize=10.3,
                           leading=14, spaceAfter=3, leftIndent=14))
styles.add(ParagraphStyle(name="Sig", fontName="Courier-Bold", fontSize=9.5,
                           textColor=colors.white, backColor=NAVY, spaceAfter=8,
                           leftIndent=6, rightIndent=6, spaceBefore=2,
                           borderPadding=6))
styles.add(ParagraphStyle(name="CodeBlock", fontName="Courier", fontSize=8.3,
                           leading=11.5, textColor=CODE_FG, backColor=CODE_BG,
                           leftIndent=6, rightIndent=6, spaceBefore=2, spaceAfter=8,
                           borderPadding=8))
styles.add(ParagraphStyle(name="Callout", fontName="Helvetica-Oblique", fontSize=9.7,
                           leading=13.5, textColor=NAVY, backColor=LIGHT,
                           leftIndent=6, rightIndent=6, spaceBefore=4, spaceAfter=10,
                           borderPadding=8, borderColor=GOLD, borderWidth=1))
styles.add(ParagraphStyle(name="QA_Q", fontName="Helvetica-Bold", fontSize=10.3,
                           textColor=NAVY, spaceBefore=8, spaceAfter=2))
styles.add(ParagraphStyle(name="QA_A", fontName="Helvetica", fontSize=10.3,
                           leading=14, spaceAfter=4, leftIndent=10))
styles.add(ParagraphStyle(name="TOCHeading1", fontName="Helvetica-Bold", fontSize=11,
                           textColor=NAVY, spaceBefore=6, leftIndent=0))
styles.add(ParagraphStyle(name="TOCHeading2", fontName="Helvetica", fontSize=10,
                           textColor=GREY, leftIndent=14))


def esc(t):
    return t.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def code(text):
    lines = text.strip("\n").split("\n")
    body = "<br/>".join(esc(l) if l.strip() else "&nbsp;" for l in lines)
    return Paragraph(body, styles["CodeBlock"])


def sig(text):
    return Paragraph(esc(text), styles["Sig"])


def p(text):
    return Paragraph(text, styles["Body"])


def callout(text):
    return Paragraph("<b>Why it's built this way: </b>" + text, styles["Callout"])


def bullets(items):
    return ListFlowable(
        [ListItem(Paragraph(t, styles["MyBullet"]), leftIndent=14, value="bulletchar") for t in items],
        bulletType="bullet", start="circle",
    )


def numbered(items):
    return ListFlowable(
        [ListItem(Paragraph(t, styles["MyBullet"])) for t in items],
        bulletType="1", start=1,
    )


def h1(text):
    return Paragraph(text, styles["H1"])


def h2(text):
    return Paragraph(text, styles["H2"])


def qa(question, answer):
    return KeepTogether([Paragraph("Q: " + esc(question), styles["QA_Q"]),
                          Paragraph("A: " + answer, styles["QA_A"])])


class DocTemplate(BaseDocTemplate):
    def afterFlowable(self, flowable):
        if isinstance(flowable, Paragraph):
            style_name = flowable.style.name
            text = flowable.getPlainText()
            if style_name == "H1":
                self.notify('TOCEntry', (0, text, self.page))
                key = f"h1-{text}"
                self.canv.bookmarkPage(key)
                self.canv.addOutlineEntry(text, key, level=0, closed=False)
            elif style_name == "H2":
                self.notify('TOCEntry', (1, text, self.page))


def build_pdf(path):
    doc = DocTemplate(path, pagesize=LETTER,
                       leftMargin=0.85 * inch, rightMargin=0.85 * inch,
                       topMargin=0.8 * inch, bottomMargin=0.8 * inch)

    def header_footer(canvas, doc_):
        canvas.saveState()
        canvas.setStrokeColor(NAVY)
        canvas.setLineWidth(0.6)
        canvas.line(0.85 * inch, LETTER[1] - 0.55 * inch, LETTER[0] - 0.85 * inch, LETTER[1] - 0.55 * inch)
        canvas.setFont("Helvetica", 8)
        canvas.setFillColor(GREY)
        canvas.drawString(0.85 * inch, LETTER[1] - 0.48 * inch, "Digital Twin Module — Technical Documentation")
        canvas.drawRightString(LETTER[0] - 0.85 * inch, 0.55 * inch, f"Page {doc_.page}")
        canvas.drawString(0.85 * inch, 0.55 * inch, "digital_twin.py")
        canvas.restoreState()

    def title_page(canvas, doc_):
        canvas.saveState()
        canvas.setFillColor(NAVY)
        canvas.rect(0, 0, LETTER[0], LETTER[1], fill=1, stroke=0)
        canvas.restoreState()

    frame = Frame(doc.leftMargin, doc.bottomMargin, doc.width, doc.height, id='normal')
    title_frame = Frame(0, 0, LETTER[0], LETTER[1], id='title')

    doc.addPageTemplates([
        PageTemplate(id='Title', frames=[title_frame], onPage=title_page),
        PageTemplate(id='Normal', frames=[frame], onPage=header_footer),
    ])

    story = []

    # -------------------------------------------------------------- Title
    title_styles = getSampleStyleSheet()
    tp_title = ParagraphStyle(name="TPTitle", fontName="Helvetica-Bold", fontSize=25,
                               textColor=colors.white, alignment=TA_CENTER, leading=30)
    tp_sub = ParagraphStyle(name="TPSub", fontName="Helvetica-Oblique", fontSize=14,
                             textColor=GOLD, alignment=TA_CENTER, spaceBefore=10)
    tp_meta = ParagraphStyle(name="TPMeta", fontName="Helvetica", fontSize=12,
                              textColor=colors.white, alignment=TA_CENTER, spaceBefore=4)

    story.append(Spacer(1, 2.6 * inch))
    story.append(Paragraph("Digital Twin Module", tp_title))
    story.append(Paragraph("Technical Documentation", tp_title))
    story.append(Paragraph("A fully LLM-orchestrated patient digital twin — how every function works, "
                            "and why it's built the way it is", tp_sub))
    story.append(Spacer(1, 0.6 * inch))
    story.append(Paragraph("Reference file: digital_twin.py", tp_meta))
    story.append(Paragraph("Companion: digital_twin_app.py (Streamlit demo)", tp_meta))
    story.append(Paragraph("Prepared for panel / viva presentation study", tp_meta))
    story.append(NextPageTemplate('Normal'))
    story.append(PageBreak())

    # ---------------------------------------------------------------- TOC
    toc = TableOfContents()
    toc.levelStyles = [styles["TOCHeading1"], styles["TOCHeading2"]]
    story.append(h1("Table of Contents"))
    story.append(toc)
    story.append(PageBreak())

    # ============================================================ SECTION 1
    story.append(h1("1. Overview &amp; Design Philosophy"))
    story.append(p(
        "The digital twin is <b>not a trained model</b>. There is no neural network fitted to patient "
        "data anywhere in this module. Instead, a patient's evolving state lives as a plain Python "
        "object (<b>PatientState</b>), and every piece of “intelligence” — forecasting, risk "
        "assessment, explanation, comparison — comes from re-rendering that object to text and "
        "sending it to a general-purpose LLM (via Groq or Gemini) with a task-specific prompt. This is "
        "the same design philosophy as the rest of the project: specialization through prompting, not "
        "through training."
    ))
    story.append(p(
        "Two research papers ground this design, and it is important to be precise about which idea "
        "came from which paper:"
    ))
    story.append(bullets([
        "<b>DT-GPT</b> (Makarov et al., npj Digital Medicine, 2025) is the direct methodological basis for "
        "<b>forecast_trajectory()</b> and <b>explain_prediction()</b>. DT-GPT fine-tunes a biomedical LLM "
        "(BioMistral-7B) on text-serialized EHR histories, samples multiple completions per patient, and "
        "averages them into a forecast — plus a chatbot interface for asking the model what drove a "
        "prediction. This module reproduces that exact pattern via <i>prompting</i> instead of "
        "<i>fine-tuning</i>, since there is no training infrastructure or proprietary EHR access at this "
        "stage.",
        "The original “AI-Augmented Digital Twins for Personalized Patient Monitoring” paper "
        "supplied the overall 6-layer framing (data acquisition, twin core, risk prediction, treatment "
        "simulation, feedback loop, dashboard) that the rest of this module's functions map onto, listed "
        "in the table below.",
    ]))

    story.append(h2("1.1 Honest limitation to state up front"))
    story.append(callout(
        "DT-GPT's own ablation studies show that a non-fine-tuned, zero-shot LLM forecasts noticeably "
        "worse than their fine-tuned model — in their benchmarks, zero-shot general LLMs sometimes "
        "underperformed even classical time-series baselines. Every function in this module is doing "
        "exactly that zero-shot, prompting-only version. This is stated explicitly in the module's own "
        "docstring, not glossed over: the current implementation demonstrates the <i>architecture and "
        "design pattern</i> DT-GPT validated, not its <i>benchmarked accuracy</i>. If a panelist asks "
        "“how does this compare to DT-GPT's actual numbers?”, the honest answer is: it doesn't "
        "claim to yet — that would require the fine-tuning + real clinical data DT-GPT used, which is "
        "future work, not a hidden gap."
    ))

    story.append(h2("1.2 Mapping table — paper concept → code"))
    table_data = [
        ["Paper concept", "Implemented as"],
        ["Data Acquisition / Preprocessing", "generate_synthetic_patient() + manual PatientState construction"],
        ["Digital Twin Core (VAE + Bayesian LSTM)", "PatientState (structured object) + update_state()"],
        ["AI-Augmentation: Risk Prediction", "assess_risk()"],
        ["AI-Augmentation: Trajectory Forecasting", "forecast_trajectory()  (DT-GPT-grounded)"],
        ["AI-Augmentation: Treatment Simulation", "simulate_intervention() + rank_interventions()"],
        ["Interpretability chatbot", "explain_prediction()  (DT-GPT-grounded)"],
        ["Feedback Loop", "Not implemented — stated as future work"],
        ["Dashboard", "digital_twin_app.py (Streamlit)"],
    ]
    t = Table(table_data, colWidths=[2.3 * inch, 3.7 * inch])
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), NAVY),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 9),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, LIGHT]),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD3DC")),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ("LEFTPADDING", (0, 0), (-1, -1), 6),
    ]))
    story.append(t)
    story.append(PageBreak())

    # ============================================================ SECTION 2
    story.append(h1("2. The PatientState Data Structure"))
    story.append(p("This is the digital twin itself — everything else in the module operates on it."))
    story.append(sig("@dataclass class PatientState"))
    story.append(code(
        "patient_id: str\n"
        "demographics: dict          # {\"age\": 54, \"sex\": \"F\"}\n"
        "history: list                # [\"Type 2 diabetes\", \"Hypertension\"]\n"
        "medications: list            # [\"Metformin 500mg BID\"]\n"
        "vitals_timeline: list        # [{\"t\": \"Day 1 08:00\", \"hr\": 88, \"bp\": \"130/85\", ...}]\n"
        "symptoms_timeline: list      # [{\"t\": \"Day 1 08:00\", \"complaint\": \"mild fatigue\"}]\n"
        "notes: list                  # free-text interpretive notes, accumulated over time\n"
        "is_hypothetical: bool = False\n"
        "hypothetical_of: str = None  # which intervention this branch simulates, if any"
    ))
    story.append(p(
        "It is a Python <b>dataclass</b> (from the standard library <code>dataclasses</code> module), which "
        "just means: a plain data container with auto-generated <code>__init__</code>, no custom logic of "
        "its own. It has two convenience methods: <b>to_dict()</b> (calls <code>dataclasses.asdict()</code> "
        "for JSON-serializable output, used everywhere a state needs to be returned to the Streamlit UI or "
        "embedded in another function's output) and <b>from_dict()</b> (the inverse, for reconstruction)."
    ))
    story.append(callout(
        "Why a plain structured object instead of a learned latent vector (what the original paper's VAE "
        "would produce)? Because every field here is human-readable and directly inspectable — a "
        "clinician (or a panelist) can look at a PatientState and understand exactly what the system "
        "“knows” about the patient, with no decoding step required. That interpretability is the whole "
        "point of substituting a structured object for a trained latent representation."
    ))
    story.append(p(
        "<b>is_hypothetical</b> and <b>hypothetical_of</b> exist specifically so that a projected “what-if” "
        "state (produced by simulate_intervention(), see §9) can be distinguished from the patient's real "
        "current state — this flag is what render_state_as_context() (§3) checks to add a disclaimer "
        "line when rendering a simulated branch."
    ))
    story.append(PageBreak())

    # ============================================================ SECTION 3
    story.append(h1("3. render_state_as_context() — Serialization"))
    story.append(sig("render_state_as_context(state: PatientState, current_complaint: str = None) -> str"))
    story.append(p(
        "Turns a PatientState object into a plain-text clinical vignette — the exact same kind of text "
        "block the MDAgents pipeline consumes as its <code>question</code> input. This is the single most "
        "important function in the module: <b>every other function calls this first</b> before sending "
        "anything to an LLM."
    ))
    story.append(h2("Step-by-step logic"))
    story.append(numbered([
        "Build a demographics line from age/sex.",
        "If present, append history and current medications as comma-joined sentences.",
        "If a vitals timeline exists, render each entry as a dated bullet line (e.g. “- Day 1 08:00: HR 88, "
        "BP 130/85, SPO2 97”), skipping the timestamp key itself when formatting the rest.",
        "Same pattern for the symptoms timeline and for accumulated notes.",
        "If <code>hypothetical_of</code> is set (i.e. this is a simulated projection, not the real patient), "
        "append an explicit disclaimer line naming the intervention being simulated.",
        "If a <code>current_complaint</code> string was passed in, append it last.",
        "Join everything with newlines and return the single text block.",
    ]))
    story.append(callout(
        "Why this matters architecturally: nothing downstream needs to know the text came from a digital "
        "twin rather than a static benchmark question. This is the exact same integration seam MDAgents "
        "already uses for its own dataset questions and RAG evidence — the digital twin plugs into the "
        "existing pipeline without any special-casing anywhere else in the codebase."
    ))
    story.append(PageBreak())

    # ============================================================ SECTION 4
    story.append(h1("4. generate_synthetic_patient() — Demo Data Generation"))
    story.append(sig("generate_synthetic_patient(scenario: str, model=None, patient_id='sim-001') -> PatientState"))
    story.append(p(
        "Invents a plausible starting patient for a named scenario (e.g. “elderly patient with suspected "
        "sepsis after surgery”), so the system can be demonstrated without needing access to real "
        "clinical data — real EHR datasets like MIMIC-III require PhysioNet credentialing, which is a "
        "genuine access barrier documented elsewhere in this project's handoff notes."
    ))
    story.append(h2("Step-by-step logic"))
    story.append(numbered([
        "One Agent is created with a persona instructing it to generate <i>illustrative, simulated</i> "
        "patient data — explicitly not real patient data.",
        "It is asked to return <b>strict JSON only</b> (no markdown, no extra text) matching an exact "
        "shape: demographics, history, medications, a 3-entry vitals timeline showing a plausible trend, "
        "and 2–3 symptom entries.",
        "The response is cleaned of any stray markdown code-fence characters (```json ... ```) a model "
        "might add despite instructions, then parsed with <code>json.loads()</code>.",
        "On success, a real PatientState is constructed from the parsed fields.",
        "On <b>any parsing failure</b> (bad JSON, missing keys, wrong types), the function does not crash "
        "— it falls back to a minimal PatientState whose only content is a note explicitly saying "
        "generation failed and a placeholder is being used instead.",
    ]))
    story.append(callout(
        "This defensive-parsing pattern (try strict parsing, fall back to a clearly-labeled degraded state "
        "rather than raising an exception) is used consistently across this project — the same "
        "philosophy as utils.py's list-parsing helpers for MDAgents' recruiter output. An LLM asked for "
        "JSON will occasionally not comply perfectly; the system should degrade visibly, not crash."
    ))
    story.append(PageBreak())

    # ============================================================ SECTION 5
    story.append(h1("5. update_state() — State Evolution"))
    story.append(sig("update_state(state: PatientState, observation: dict, model=None) -> PatientState"))
    story.append(p(
        "Folds a new observation (a vitals reading and/or a new reported symptom) into the patient's "
        "timelines, then asks the LLM to review the <i>updated</i> trajectory and produce a short "
        "interpretive note flagging anything clinically notable."
    ))
    story.append(h2("Step-by-step logic"))
    story.append(numbered([
        "If the observation dict contains a <code>'vitals'</code> key, append it directly to "
        "<code>vitals_timeline</code>.",
        "If it contains a <code>'symptom'</code> key, append it to <code>symptoms_timeline</code>.",
        "A fresh monitoring-assistant Agent is created and given the <i>freshly updated</i> full state "
        "(via render_state_as_context()) with the instruction: note any clinically significant trend in "
        "1–2 sentences, or say briefly that nothing has changed.",
        "That note is appended to <code>state.notes</code>, tagged with the observation's own timestamp.",
        "The mutated state object is returned (this function mutates in place, unlike simulate_intervention() "
        "which deliberately does not — see §9).",
    ]))
    story.append(callout(
        "In the original paper's architecture, this role is played by a Bayesian LSTM's hidden state "
        "h_t — a running latent summary of the patient updated at each timestep, sometimes described as "
        "a “physiological clock.” Here, that running summary is a plain English sentence appended to a "
        "list instead of a vector, which costs nothing extra to explain to a clinician (or a panelist) but "
        "loses the mathematical guarantees a real trained recurrent model would have (e.g. smooth, "
        "differentiable state transitions) — an honest tradeoff to be ready to name if asked."
    ))
    story.append(PageBreak())

    # ============================================================ SECTION 6
    story.append(h1("6. assess_risk() — Risk Classification &amp; Confidence"))
    story.append(sig("assess_risk(state: PatientState, model=None) -> dict"))
    story.append(p(
        "Estimates near-term deterioration risk as one of four discrete levels, with a real, computed "
        "confidence score — not a number the model just states, but one derived from measuring how much "
        "several independent samples actually agree."
    ))
    story.append(h2("Step-by-step logic"))
    story.append(numbered([
        "A risk-assessor Agent is given the rendered patient state and asked to pick one of four levels "
        "(A) Low, (B) Moderate, (C) High, (D) Critical, with 2–3 sentences of reasoning, ending in the "
        "exact format <code>Risk Level: (X)</code>.",
        "<code>agent.temp_responses(prompt)</code> is called instead of a single <code>.chat()</code> — "
        "this samples the SAME prompt at every temperature listed in the <code>ENSEMBLE_TEMPERATURES</code> "
        "environment variable (default: a single sample at temperature 0, so this is a no-op unless that "
        "variable is explicitly set to multiple values, e.g. “0.0,0.5,1.0”).",
        "<code>consensus_confidence()</code> (defined once in utils.py and reused everywhere in this "
        "project, including MDAgents itself) extracts the option letter each sample settled on via a "
        "regex anchored on the literal word “Answer:”/“Risk Level:”, tallies votes with a "
        "<code>Counter</code>, and returns <code>confidence = (majority count) / (total extractable "
        "answers)</code> plus the full vote breakdown and a normalized Shannon entropy.",
        "<code>majority_vote()</code> picks which sample's full reasoning text to surface as the "
        "explanation — the one whose letter matches the majority (ties broken by lowest temperature).",
        "Returns a dict: risk_level (the winning letter), confidence (the vote share), confidence_detail "
        "(the full breakdown), and reasoning (that sample's text).",
    ]))
    story.append(callout(
        "Framing risk as a small multiple-choice output (A/B/C/D) rather than a free-form probability was "
        "a deliberate choice specifically so this function could reuse the SAME, already-tested confidence "
        "machinery MDAgents' own final-decision step uses — no new extraction logic was written for the "
        "digital twin. This is the exact analog of the paper's “Monte Carlo dropout uncertainty”: "
        "instead of running the same trained model many times with dropout enabled to get a distribution "
        "over outputs, this runs the same prompt many times (at different temperatures) and measures how "
        "much the resulting answers agree."
    ))
    story.append(PageBreak())

    # ============================================================ SECTION 7
    story.append(h1("7. forecast_trajectory() — DT-GPT-style Forecasting"))
    story.append(sig("forecast_trajectory(state, variable: str, horizon_labels: list, model=None) -> dict"))
    story.append(p(
        "This is the function most directly modeled on DT-GPT's actual headline task: forecast one named "
        "clinical variable (e.g. “temperature (C)”, “respiratory rate”) at several explicit future "
        "time points, given everything known about the patient so far."
    ))
    story.append(h2("Step-by-step logic"))
    story.append(numbered([
        "A trajectory-forecaster Agent is created and given the rendered patient state.",
        "The prompt asks for the named variable's value at every label in <code>horizon_labels</code> "
        "(e.g. [“Day 2”, “Day 3”, “Day 4”]), in a strict one-line-per-timepoint format: "
        "<code>&lt;label&gt;: &lt;value&gt;</code>.",
        "<code>agent.temp_responses()</code> generates one or more independent samples (again, "
        "controlled by ENSEMBLE_TEMPERATURES).",
        "Each sample's text is parsed with a per-label regex "
        "(<code>r'{label}:\\s*([-+]?[0-9]*\\.?[0-9]+)'</code>) to pull out a numeric value per time point, "
        "or <code>None</code> if that line wasn't found/parseable.",
        "For each time point, the values that WERE successfully parsed across all samples are averaged "
        "and rounded to 2 decimal places — exactly DT-GPT's own inference-time procedure: "
        "“generate M independent completions, decode them, average into one stable prediction” "
        "(the paper's Methods section, §3.2.1).",
        "Returns variable, horizon, the averaged predicted_values list, how many samples went into the "
        "average, and the raw per-sample values (for transparency/debugging).",
    ]))
    story.append(callout(
        "Validated live: for a synthetic post-op sepsis patient, this correctly forecast a declining fever "
        "curve (38.8 → 38.2 → 37.8 °C over Days 2–4) — clinically coherent given the scenario "
        "(infection responding to presumed treatment). Be ready to state plainly that with the default "
        "single-sample setting, “averaging” is trivial (there's nothing to average) — the averaging "
        "only becomes meaningful once ENSEMBLE_TEMPERATURES is set to sample multiple times, which is an "
        "explicit, opt-in cost/accuracy tradeoff, the same as everywhere else in this codebase."
    ))
    story.append(PageBreak())

    # ============================================================ SECTION 8
    story.append(h1("8. explain_prediction() — Interpretability"))
    story.append(sig("explain_prediction(state: PatientState, prediction: dict, model=None) -> str"))
    story.append(p(
        "Reproduces DT-GPT's chatbot/interpretability feature directly: given a prediction this module "
        "already produced (from assess_risk() or forecast_trajectory()), ask the model which specific "
        "pieces of the patient's history most likely drove it."
    ))
    story.append(h2("Step-by-step logic"))
    story.append(numbered([
        "A prediction-explainer Agent is created.",
        "The prediction dict (whatever was returned by assess_risk() or forecast_trajectory()) is "
        "serialized to a JSON string with <code>json.dumps(prediction, default=str)</code> — the "
        "<code>default=str</code> matters because confidence_info dicts can contain non-JSON-native types.",
        "The model is shown the patient's rendered state AND that prediction, and asked for a 2–4 "
        "sentence explanation naming specific data points that likely drove the result.",
        "Returns the plain-text explanation string.",
    ]))
    story.append(callout(
        "Validated live: given a forecast dict for the declining-fever example above, the model correctly "
        "cited the patient's age, the “suspected sepsis” diagnosis, and the current high-but-declining "
        "temperature reading as the specific drivers — a coherent, grounded explanation rather than "
        "generic boilerplate. This is deliberately a thin function: it does not implement any new "
        "explainability machinery, it is a follow-up question on the SAME conversational context every "
        "other function already builds — which is the point DT-GPT itself makes: a model fine-tuned as a "
        "forecasting platform retains its general conversational ability and can be asked about its own "
        "outputs directly, no separate interpretability model required."
    ))
    story.append(PageBreak())

    # ============================================================ SECTION 9
    story.append(h1("9. simulate_intervention() — What-if Projection"))
    story.append(sig("simulate_intervention(state: PatientState, intervention: str, model=None) -> PatientState"))
    story.append(p(
        "Projects a plausible short-term state change under a hypothetical intervention (e.g. “start "
        "broad-spectrum IV antibiotics”), WITHOUT mutating the real patient state — it returns a "
        "brand-new PatientState object."
    ))
    story.append(h2("Step-by-step logic"))
    story.append(numbered([
        "An intervention-simulator Agent is created and shown the current state plus the hypothetical "
        "intervention text.",
        "It is asked to project ONE plausible next vitals reading and, if relevant, a symptom change, in "
        "a strict field-per-line format (HR / BP / SPO2 / TEMP_C / RR / SYMPTOM / RATIONALE).",
        "<code>_parse_projection()</code> — a small helper using one regex per vitals field — extracts "
        "whatever fields the model actually returned.",
        "A NEW PatientState is constructed by copying every list/dict field from the original (so the "
        "original object is never touched), with the intervention appended to its medications list, "
        "<code>is_hypothetical=True</code>, and <code>hypothetical_of=intervention</code> set.",
        "If parsing found projected vitals, they're appended to the new state's vitals_timeline tagged "
        "“projected”. Same for a projected symptom, if the model didn't just say “none.”",
        "The new, separate PatientState is returned.",
    ]))
    story.append(callout(
        "The deliberate copy-not-mutate design (<code>list(state.vitals_timeline)</code> rather than "
        "reusing the same list object) is what makes it safe to call this function multiple times with "
        "different interventions from the SAME starting state without them interfering with each other "
        "— exactly what rank_interventions() (§10) depends on."
    ))
    story.append(PageBreak())

    # ============================================================ SECTION 10
    story.append(h1("10. rank_interventions() — Comparative Ranking"))
    story.append(sig("rank_interventions(state, interventions: list, model=None, current_complaint=None) -> dict"))
    story.append(p(
        "Compares several hypothetical interventions for one patient and returns a direct, comparative "
        "ranking. This function replaced an earlier design — understanding <i>why</i> it was replaced is "
        "as important as understanding how it works now."
    ))
    story.append(h2("10.1 The earlier design, and why it was dropped"))
    story.append(p(
        "The original version re-ran the ENTIRE MDAgents pipeline (recruitment → debate → moderator) "
        "independently, once per intervention, on that intervention's projected state. Each run produced "
        "its own confidence score via consensus_confidence(). The problem: those confidence scores were "
        "<b>not comparable to each other</b>. Confidence 1.0 for intervention A and 0.67 for intervention B "
        "does not mean “A is the better intervention” — it means “A's independently-recruited team "
        "happened to agree with itself more than B's independently-recruited team did.” Each run also cost "
        "a full recruitment + multi-round debate (many LLM calls, several minutes), ×N interventions."
    ))
    story.append(h2("10.2 Current implementation — step-by-step"))
    story.append(numbered([
        "For every intervention string, call simulate_intervention() to get its own projected "
        "PatientState (§9) — this is the only step that scales with N interventions, and it's cheap "
        "(one call each, no debate).",
        "A single intervention-comparator Agent is created.",
        "ONE prompt is built showing: the CURRENT real state, then every projected state side-by-side, "
        "clearly labeled “--- Option 1: &lt;intervention text&gt; ---” etc.",
        "The model is asked to rank all options from most to least clinically favorable, explain the key "
        "tradeoff(s), and end with an exact marker line: <code>Ranking: &lt;option numbers in order&gt;</code>.",
        "The response is regex-parsed for that Ranking: marker (DOTALL mode, since some models put a "
        "markdown bold marker right after the colon and wrap to the next line before the actual "
        "ranking — a real bug found during testing and fixed by taking the first non-empty line after "
        "the marker and stripping stray asterisks).",
        "Returns the interventions list, every projected state (as a dict), the full reasoning text, and "
        "the parsed ranking string.",
    ]))
    story.append(callout(
        "This is a genuine apples-to-apples comparison because it is ONE model call seeing ALL options "
        "in the SAME context window — not N independent runs. Validated live: for a septic patient, "
        "the model correctly ranked “start antibiotics” above “continue monitoring only,” backed by "
        "a real per-vital comparison table (heart rate, BP, temperature, SpO2, confusion) showing "
        "improving vs. worsening trends under each option — not a generic preference stated without "
        "evidence."
    ))
    story.append(PageBreak())

    # ============================================================ SECTION 11
    story.append(h1("11. End-to-End Flow Example"))
    story.append(p("A concrete walkthrough tying every function together, as it happens in digital_twin_app.py:"))
    story.append(numbered([
        "User picks a scenario → <b>generate_synthetic_patient()</b> creates a starting PatientState "
        "(one LLM call, JSON parsed).",
        "User clicks “Assess current risk” → <b>assess_risk()</b> renders the state, samples the risk "
        "prompt, computes agreement-based confidence → a risk badge (e.g. “High, 100% confidence”) is "
        "shown.",
        "User clicks “Explain this prediction” → <b>explain_prediction()</b> is called with that same "
        "risk dict → a plain-language justification is shown underneath.",
        "User adds a new observation (a vitals reading) → <b>update_state()</b> appends it and produces "
        "an interpretive note → the state object is updated in the UI's session state.",
        "User types a variable name and future time points → <b>forecast_trajectory()</b> samples and "
        "averages a forecast → rendered as a small table in the UI.",
        "User lists several hypothetical interventions → <b>rank_interventions()</b> internally calls "
        "<b>simulate_intervention()</b> once per option, then does one comparative call → a ranking + "
        "reasoning + per-option projected-state expanders are shown.",
    ]))
    story.append(PageBreak())

    # ============================================================ SECTION 12
    story.append(h1("12. Design Decisions &amp; Known Limitations"))
    story.append(h2("12.1 Deliberate design decisions"))
    story.append(bullets([
        "<b>No trained models anywhere</b> — every capability is a prompt against a general-purpose LLM "
        "(Groq or Gemini), consistent with the rest of the project.",
        "<b>Text is the interface</b> — PatientState is never passed to an LLM as structured data; it is "
        "always rendered to a plain-text vignette first via render_state_as_context(), which is also what "
        "makes it compatible with MDAgents' own question-input seam.",
        "<b>Copy, don't mutate, for hypotheticals</b> — simulate_intervention() always returns a new "
        "object; only update_state() mutates the real patient state, and only in response to a real "
        "observation.",
        "<b>Reuse existing confidence machinery</b> — assess_risk() and forecast_trajectory() both use "
        "utils.py's consensus_confidence()/majority_vote(), the same functions MDAgents itself uses, "
        "rather than inventing new extraction logic.",
        "<b>Defensive parsing everywhere</b> — JSON parsing (generate_synthetic_patient), regex field "
        "extraction (simulate_intervention, forecast_trajectory, rank_interventions) all degrade "
        "gracefully (None values, placeholder states) rather than raising unhandled exceptions on "
        "malformed model output.",
    ]))
    story.append(h2("12.2 Known, stated limitations"))
    story.append(bullets([
        "<b>Zero-shot vs. fine-tuned gap</b> — as discussed in §1.1, DT-GPT's own results show "
        "fine-tuned forecasting clearly outperforms zero-shot prompting; this module is explicitly the "
        "latter.",
        "<b>Simulated data only</b> — no real patient data, no real EHR integration; explicitly scoped "
        "as an illustrative prototype, matching the BTP proposal's own framing.",
        "<b>No feedback loop yet</b> — the paper's architecture calls for logging predictions against "
        "real outcomes to improve over time; not implemented in this pass.",
        "<b>Averaging is only meaningful with ENSEMBLE_TEMPERATURES set</b> — by default, both "
        "assess_risk() and forecast_trajectory() take a single sample, so “agreement-based confidence” "
        "and “averaged forecast” are trivial until that environment variable is explicitly configured "
        "for multi-sample runs.",
        "<b>rank_interventions() has no ground truth to validate against</b> — its ranking is a "
        "model judgment, not something benchmarked against real clinical outcomes (consistent with the "
        "“illustrative simulation” scoping stated everywhere in this module).",
    ]))
    story.append(PageBreak())

    # ============================================================ SECTION 13
    story.append(h1("13. Likely Panel Questions &amp; Cheat-Sheet Answers"))
    story.append(qa(
        "Is this a real digital twin, or just an LLM answering questions?",
        "It's a structured, stateful representation (PatientState) that evolves over time and is "
        "re-rendered to the LLM on every call — the “twin” is the persistent state object, not the "
        "LLM itself. The LLM plays the role the paper's trained models (VAE, Bayesian LSTM, "
        "attention-LSTM) would play, but the state that gets updated, projected, and compared lives "
        "outside the LLM, in Python."
    ))
    story.append(qa(
        "Why not just fine-tune a model like DT-GPT actually did?",
        "No GPU/training infrastructure or proprietary EHR access was available for this phase. That's "
        "explicitly named as a limitation and a concrete next step, not hidden. The architecture is "
        "designed so that swapping a prompted call for a fine-tuned model later would not require "
        "redesigning PatientState or the rest of the pipeline — only the internals of a few functions."
    ))
    story.append(qa(
        "How is 'confidence' actually computed — is it the model just stating a number?",
        "No. It's computed by sampling the same question multiple times (agent.temp_responses(), "
        "controlled by ENSEMBLE_TEMPERATURES), extracting each sample's answer letter with a regex "
        "anchored on an explicit marker, and calculating vote share (majority count / total extractable "
        "answers) with a plain Counter. The model never reports a confidence number itself."
    ))
    story.append(qa(
        "What happens if the LLM's output doesn't match the expected format?",
        "Every parsing step is defensive: regex matches that fail return None for that field rather than "
        "crashing; JSON parsing failures fall back to a minimal, clearly-labeled placeholder state; "
        "missing 'Ranking:' markers just leave ranking_raw as None while the full reasoning text is still "
        "returned."
    ))
    story.append(qa(
        "Why was compare_interventions() (the old version) replaced?",
        "Because it re-ran the full MDAgents debate once per intervention, producing confidence scores "
        "from separately-recruited teams that were not valid to compare against each other, at N-times "
        "the cost. rank_interventions() shows all projected outcomes in one call instead, which is both "
        "cheaper and a genuinely comparative judgment."
    ))
    story.append(qa(
        "Is any of this validated against real clinical outcomes?",
        "No — it is explicitly scoped as an illustrative, simulated-data prototype, consistent with "
        "the BTP proposal's own framing. Validation so far has been checking that outputs are internally "
        "coherent and clinically plausible on live model output (e.g. a declining fever forecast that "
        "matches the scenario's implied treatment response), not a benchmark against ground-truth patient "
        "data."
    ))
    story.append(qa(
        "Does the digital twin talk to the MDAgents multi-agent system?",
        "render_state_as_context() produces the same plain-text format MDAgents' process_*_query() "
        "functions expect as their `question` input, so a digital-twin state CAN be fed into the "
        "multi-agent pipeline exactly like any dataset question. The current rank_interventions() design "
        "deliberately does NOT do this anymore (see §10.1) for interventions specifically, but the "
        "integration seam still exists and is used elsewhere in the project."
    ))

    doc.multiBuild(story)


if __name__ == "__main__":
    build_pdf("Digital_Twin_Technical_Documentation.pdf")
    print("Generated Digital_Twin_Technical_Documentation.pdf")
