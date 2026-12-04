"""
Generates the BTP midterm project report as a PDF, following the same
structure, tone and formatting conventions as the CVEF-Oracle reference
report: a "Project Report" front page with supervisor + Name/Roll No. table
+ NSUT logo, a real (auto-paginated) table of contents, numbered sections
with bold "Limitation relevant to our work:" / "Role:" callouts in the
literature survey, a "Formal problem" notation block, an ASCII-art
architecture diagram, a step-by-step methodology, and plain grey-header
academic tables (not colorful) throughout.

Run:
    python generate_final_report.py
"""
from reportlab.lib.pagesizes import LETTER
from reportlab.lib.units import inch
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_JUSTIFY
from reportlab.platypus import (
    BaseDocTemplate, PageTemplate, Frame, Paragraph, Spacer, Table, TableStyle,
    PageBreak, ListFlowable, ListItem, KeepTogether, HRFlowable,
)
from reportlab.platypus.tableofcontents import TableOfContents

NAVY = colors.HexColor("#1F3A5C")
GREY_HDR = colors.HexColor("#E0E0E0")
GREY_TXT = colors.HexColor("#555555")
LIGHT_ROW = colors.HexColor("#F5F5F5")
BLACK = colors.black

styles = getSampleStyleSheet()

styles.add(ParagraphStyle(name="RptTitle", fontName="Times-Bold", fontSize=20,
                           alignment=TA_CENTER, spaceAfter=10, underlineWidth=1))
styles.add(ParagraphStyle(name="RptProjectTitle", fontName="Times-Bold", fontSize=16,
                           textColor=NAVY, alignment=TA_CENTER, spaceAfter=16, leading=20))
styles.add(ParagraphStyle(name="RptLabel", fontName="Times-Bold", fontSize=12,
                           alignment=TA_CENTER, spaceBefore=6, spaceAfter=4))
styles.add(ParagraphStyle(name="RptCenter", fontName="Times-Roman", fontSize=12,
                           alignment=TA_CENTER, spaceAfter=2))
styles.add(ParagraphStyle(name="H1", fontName="Times-Bold", fontSize=15,
                           spaceBefore=14, spaceAfter=8))
styles.add(ParagraphStyle(name="H2", fontName="Times-Bold", fontSize=12.5,
                           spaceBefore=10, spaceAfter=6))
styles.add(ParagraphStyle(name="RptItalicBold", fontName="Times-BoldItalic", fontSize=11.5,
                           spaceBefore=8, spaceAfter=4))
styles.add(ParagraphStyle(name="Body", fontName="Times-Roman", fontSize=11,
                           leading=15.5, spaceAfter=8, alignment=TA_JUSTIFY))
styles.add(ParagraphStyle(name="MyBullet", fontName="Times-Roman", fontSize=11,
                           leading=15, spaceAfter=3, leftIndent=16))
styles.add(ParagraphStyle(name="Mono", fontName="Courier", fontSize=8.8,
                           leading=11.5, spaceBefore=6, spaceAfter=10))
styles.add(ParagraphStyle(name="EqnCenter", fontName="Times-Italic", fontSize=13,
                           alignment=TA_CENTER, spaceBefore=6, spaceAfter=6))
styles.add(ParagraphStyle(name="TOCHeading1", fontName="Times-Bold", fontSize=11.5,
                           textColor=BLACK, spaceBefore=4))
styles.add(ParagraphStyle(name="TOCHeading2", fontName="Times-Roman", fontSize=10.5,
                           textColor=GREY_TXT, leftIndent=16))


def esc(t):
    return t.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def body(text):
    return Paragraph(text, styles["Body"])


def h1(text):
    return Paragraph(esc(text), styles["H1"])


def h2(text):
    return Paragraph(esc(text), styles["H2"])


def italic_bold(text):
    return Paragraph(esc(text), styles["RptItalicBold"])


def eqn(text):
    return Paragraph(text, styles["EqnCenter"])


def mono(text):
    lines = text.strip("\n").split("\n")
    esc_lines = [esc(l) if l.strip() else "&nbsp;" for l in lines]
    return Paragraph("<br/>".join(esc_lines), styles["Mono"])


def bullets(items):
    return ListFlowable(
        [ListItem(Paragraph(t, styles["MyBullet"]), leftIndent=16) for t in items],
        bulletType="bullet",
    )


def numbered(items):
    return ListFlowable(
        [ListItem(Paragraph(t, styles["MyBullet"])) for t in items],
        bulletType="1", start=1,
    )


def make_table(data, col_widths, header=True, small=False):
    fsize = 9.3 if small else 9.8
    t = Table(data, colWidths=col_widths)
    style = [
        ("FONTNAME", (0, 0), (-1, -1), "Times-Roman"),
        ("FONTSIZE", (0, 0), (-1, -1), fsize),
        ("GRID", (0, 0), (-1, -1), 0.6, colors.HexColor("#AAAAAA")),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ("LEFTPADDING", (0, 0), (-1, -1), 6),
        ("RIGHTPADDING", (0, 0), (-1, -1), 6),
    ]
    if header:
        style += [
            ("BACKGROUND", (0, 0), (-1, 0), GREY_HDR),
            ("FONTNAME", (0, 0), (-1, 0), "Times-Bold"),
        ]
    t.setStyle(TableStyle(style))
    return t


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


TITLE_TEXT = ("Adaptive Multi-Agent Digital Twin Framework for Speech-Enabled "
              "Explainable Clinical Decision Support")
SUPERVISOR = "Prof. M. P. S. Bhatia"
TEAM = [["Name", "Roll No."], ["Swati", "[Roll No.]"], ["Siya", "[Roll No.]"], ["Dakshbir", "[Roll No.]"]]


def build_pdf(path):
    doc = DocTemplate(path, pagesize=LETTER,
                       leftMargin=1 * inch, rightMargin=1 * inch,
                       topMargin=0.9 * inch, bottomMargin=0.9 * inch)

    def footer(canvas, doc_):
        canvas.saveState()
        canvas.setFont("Times-Roman", 9)
        canvas.setFillColor(GREY_TXT)
        canvas.drawCentredString(LETTER[0] / 2, 0.55 * inch, str(doc_.page))
        canvas.restoreState()

    frame = Frame(doc.leftMargin, doc.bottomMargin, doc.width, doc.height, id='normal')
    doc.addPageTemplates([PageTemplate(id='Normal', frames=[frame], onPage=footer)])

    story = []

    # ---------------------------------------------------------- Front page
    story.append(Spacer(1, 0.3 * inch))
    t = Paragraph("<u>Project Report</u>", styles["RptTitle"])
    story.append(t)
    story.append(Spacer(1, 0.15 * inch))
    story.append(Paragraph(esc(TITLE_TEXT), styles["RptProjectTitle"]))
    story.append(Spacer(1, 0.25 * inch))

    story.append(Paragraph("<u>Under the Supervision of</u>", styles["RptLabel"]))
    story.append(Paragraph(SUPERVISOR, styles["RptCenter"]))
    story.append(Spacer(1, 0.3 * inch))

    story.append(Paragraph("<b>Submitted by</b>", styles["RptLabel"]))
    team_table = make_table(TEAM, [2.6 * inch, 2.0 * inch])
    team_table.hAlign = 'CENTER'
    story.append(team_table)
    story.append(Spacer(1, 0.5 * inch))

    logo_table = Table([["[ NSUT Logo ]"]], colWidths=[1.8 * inch], rowHeights=[1.2 * inch])
    logo_table.hAlign = 'CENTER'
    logo_table.setStyle(TableStyle([
        ("BOX", (0, 0), (-1, -1), 1, colors.HexColor("#9AA5B1")),
        ("ALIGN", (0, 0), (-1, -1), "CENTER"),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("FONTNAME", (0, 0), (-1, -1), "Times-Italic"),
        ("FONTSIZE", (0, 0), (-1, -1), 10),
        ("TEXTCOLOR", (0, 0), (-1, -1), GREY_TXT),
    ]))
    story.append(logo_table)
    story.append(Spacer(1, 0.4 * inch))

    story.append(Paragraph("<b>[ Department Name ]</b>", styles["RptCenter"]))
    story.append(Paragraph("Netaji Subhas University of Technology (NSUT), New Delhi", styles["RptCenter"]))
    story.append(Paragraph("Academic Year [20XX–20XX]", styles["RptCenter"]))
    story.append(PageBreak())

    # ---------------------------------------------------------------- TOC
    toc = TableOfContents()
    toc.levelStyles = [styles["TOCHeading1"], styles["TOCHeading2"]]
    story.append(Paragraph("Table of Contents", styles["H1"]))
    story.append(toc)
    story.append(PageBreak())

    # ==================================================== 1. Introduction
    story.append(h1("1. Introduction"))
    story.append(body(
        "Healthcare AI assistants deployed today are, almost without exception, single-model "
        "chatbots: one large language model (LLM), one prompt, one answer — with no memory of "
        "how a patient's condition is evolving, no mechanism to bring in a second specialist "
        "opinion, and no stated confidence in what the system just produced. Several recent "
        "research efforts have begun to address parts of this gap independently: adaptive "
        "multi-agent frameworks that route a medical query to a team of specialist LLM agents "
        "(MDAgents, Kim et al., NeurIPS 2024), and LLM-based patient digital twins that forecast "
        "clinical trajectories from serialized patient histories (DT-GPT, Makarov et al., npj "
        "Digital Medicine 2025)."
    ))
    story.append(body(
        f"This project, “{TITLE_TEXT},” is an AI-systems research project that uses clinical "
        "decision support as its evaluation domain. Rather than proposing a new clinical algorithm, "
        "the contribution is architectural: an adaptive multi-agent router that reconciles specialist "
        "disagreement through structured debate, combined with a lightweight, fully LLM-orchestrated "
        "digital twin that simulates a patient's evolving state, forecasts clinical variables, and "
        "compares hypothetical interventions — all with calibrated confidence and cited evidence "
        "attached to every recommendation."
    ))
    story.append(body(
        "At this midterm stage, the project has focused on two components: (1) a from-scratch "
        "reproduction and extension of the MDAgents adaptive multi-agent architecture, ported to run "
        "on the Groq and Gemini APIs, with real implementation bugs found and fixed, a retrieval-"
        "augmented evidence layer, and calibrated confidence scoring; and (2) a digital twin module "
        "grounded methodologically in DT-GPT, implemented entirely via prompting rather than "
        "fine-tuning. A speech-enabled interface, described in the original project proposal as a "
        "later delivery phase, remains planned and is discussed in the Conclusion."
    ))

    # ======================================================== 2. Motivation
    story.append(h1("2. Motivation"))
    story.append(body(
        "Four concrete gaps in existing healthcare AI systems motivate this project:"
    ))
    story.append(bullets([
        "<b>Static records</b> — Electronic Health Records store history but cannot simulate a "
        "future state or compare hypothetical interventions.",
        "<b>Monolithic reasoning</b> — a single LLM answering every query cannot represent "
        "specialist disagreement, cannot decide when a second opinion is needed, and offers no "
        "principled way to combine conflicting expert views.",
        "<b>No accessible input channel</b> — text-only interfaces exclude elderly, "
        "visually-impaired, low-literacy, and rural multilingual users — exactly the populations "
        "most in need of decision support.",
        "<b>Overconfident, opaque output</b> — most systems return an answer with no reasoning "
        "trail, no cited evidence, and no signal of how confident the model actually is.",
    ]))
    story.append(italic_bold("Motivation of the proposed work"))
    story.append(body(
        "We therefore aim to build a system that does not simply complete a prompt, but routes, "
        "simulates, reconciles, and explains. Concretely, our system will:"
    ))
    story.append(numbered([
        "classify each query's complexity and route it to a matching depth of collaboration,",
        "recruit the right number and kind of specialist agents (or a single generalist) for that "
        "specific query,",
        "reconcile disagreement between specialists through structured, multi-round debate with "
        "moderator feedback,",
        "attach a real, agreement-based confidence score to every final answer,",
        "represent an evolving patient state as a lightweight, LLM-orchestrated digital twin,",
        "forecast clinical variables and explain the reasoning behind those forecasts,",
        "compare hypothetical interventions before they are acted upon.",
    ]))

    # ================================================ 3. Literature Survey
    story.append(h1("3. Literature Survey"))
    story.append(body("We divide the literature into four categories, one per paper reviewed."))

    story.append(h2("3.1 MDAgents: Adaptive Multi-Agent Medical Decision-Making"))
    story.append(body(
        "Kim, Y., Park, C., Jeong, H., et al., “MDAgents: An Adaptive Collaboration of LLMs for "
        "Medical Decision-Making,” NeurIPS 2024 (Oral), introduces an adaptive complexity classifier "
        "that routes each medical query to a single agent, a group of independent experts, or "
        "multiple multidisciplinary teams, followed by a moderator-feedback loop and a majority-vote "
        "final decision. The paper reports up to an 11.8% improvement over prior multi-agent "
        "baselines across ten medical benchmarks."
    ))
    story.append(Paragraph(
        "<b>Limitation relevant to our work:</b> the paper's own implementation is tied to OpenAI "
        "models and does not include retrieval-augmented evidence, calibrated confidence scoring, or "
        "any patient-state simulation — our work reproduces the architecture independently on "
        "Groq/Gemini and extends it with these three capabilities.", styles["Body"]))
    story.append(Paragraph("<b>Role:</b> architectural backbone of the multi-agent router.", styles["Body"]))

    story.append(h2("3.2 DT-GPT: LLM-Based Digital Twin Forecasting"))
    story.append(body(
        "Makarov, N., Bordukova, M., Quengdaeng, P., et al., “Large language models forecast "
        "patient health trajectories enabling digital twins,” npj Digital Medicine, 8(1), 588, 2025, "
        "fine-tunes a biomedical LLM (BioMistral-7B) on text-serialized EHR histories to forecast "
        "lab-value trajectories, sampling multiple completions per patient and averaging them into a "
        "final forecast. The method achieves state-of-the-art forecasting error against 14 baselines "
        "across NSCLC, ICU, and Alzheimer's disease datasets, and demonstrates a chatbot-style "
        "interpretability interface."
    ))
    story.append(Paragraph(
        "<b>Limitation relevant to our work:</b> DT-GPT's results depend on fine-tuning a model on "
        "proprietary or credentialed clinical datasets (Flatiron Health, MIMIC-IV), which is not "
        "accessible at this project's current stage; the paper's own ablations show non-fine-tuned, "
        "zero-shot LLMs forecast measurably worse.", styles["Body"]))
    story.append(Paragraph(
        "<b>Role:</b> direct methodological basis for the digital twin's forecasting and "
        "explanation functions, reproduced via prompting instead of fine-tuning.", styles["Body"]))

    story.append(h2("3.3 TwinWeaver: Pan-Cancer Foundation Model Digital Twins"))
    story.append(body(
        "Makarov, N., Bordukova, M., Voith von Voithenberg, L., et al., “TwinWeaver: An LLM-Based "
        "Foundation Model Framework for Pan-Cancer Digital Twins,” arXiv:2601.20906, 2026, extends "
        "DT-GPT to a pan-cancer foundation model trained on 93,054 real-world oncology patients, "
        "jointly forecasting biomarkers and landmark clinical events (survival, progression, therapy "
        "switching) via a three-class occurred/not-occurred/censored framing, with a reasoning "
        "extension trained via reinforcement learning against a forecast-accuracy reward."
    ))
    story.append(Paragraph(
        "<b>Limitation relevant to our work:</b> the paper depends on a proprietary "
        "industry-partnership dataset (Flatiron Health-Foundation Medicine) and reinforcement-"
        "learning fine-tuning infrastructure, neither of which is available to this project.",
        styles["Body"]))
    story.append(Paragraph(
        "<b>Role:</b> reviewed as related work — its landmark-event framework is documented as a "
        "longer-term direction, not implemented in the current prototype.", styles["Body"]))

    story.append(h2("3.4 RHealthTwin: Responsible Prompt Governance"))
    story.append(body(
        "Ferdousi, R., and Hossain, M. A., “RHealthTwin: Towards Responsible and Multimodal "
        "Digital Twins for Personalized Well-being,” IEEE Journal of Biomedical and Health "
        "Informatics, 2025, proposes a Responsible Prompt Engine that extracts structured slots "
        "(context, ethical justification, role, tone, safety filters) from a raw user query and "
        "constructs a governed system instruction aligned with the World Health Organization's six "
        "AI-ethics principles, with a feedback loop that adapts future prompts based on user reaction."
    ))
    story.append(Paragraph(
        "<b>Limitation relevant to our work:</b> the framework targets consumer wellness coaching, "
        "not a multi-agent clinical reasoning backbone — it is not itself a patient-trajectory "
        "digital twin.", styles["Body"]))
    story.append(Paragraph(
        "<b>Role:</b> reviewed for its explainability/governance layer, which is a promising, "
        "prompting-only (no fine-tuning needed) future addition to this project.", styles["Body"]))

    story.append(italic_bold("Gap identified from literature"))
    story.append(body(
        "The literature contains substantial independent work on multi-agent medical reasoning "
        "(MDAgents) and substantial independent work on LLM-based patient digital twins (DT-GPT, "
        "TwinWeaver), but no reviewed work integrates the two: a system where an adaptive multi-agent "
        "router reasons directly over a simulated, evolving patient state, with calibrated confidence "
        "and cited evidence attached throughout. This project investigates that intersection."
    ))

    # =============================================== 4. Problem Statement
    story.append(h1("4. Problem Statement"))
    story.append(italic_bold("Problem"))
    story.append(body(
        "Existing clinical decision-support chatbots rely on a single LLM to answer every query. "
        "Such a system cannot represent specialist disagreement, cannot simulate how a patient's "
        "condition might evolve under different interventions, and typically returns an answer with "
        "no reasoning trail, no cited evidence, and no signal of how confident the model actually is. "
        "Therefore, there is a need for an architecture that adaptively routes each query to an "
        "appropriate depth of multi-agent collaboration, reconciles disagreement into a single "
        "explainable decision, and can reason over a simulated patient state rather than a static "
        "question alone."
    ))
    story.append(italic_bold("Formal problem"))
    story.append(body(
        "Given a clinical query Q (optionally paired with a simulated patient state S), and a pool "
        "of candidate specialist agents A₁, A₂, …, Aₙ that can be recruited to answer it, the "
        "system should determine (i) a complexity level that decides how many agents to recruit and "
        "how they should collaborate, (ii) a reconciled final decision D from the agents' individual "
        "opinions, and (iii) a confidence score C, derived from measurable agreement across those "
        "opinions, such that C is informative about the reliability of D rather than an arbitrary "
        "number."
    ))

    # ===================================== 5. Objective and Methodology
    story.append(h1("5. Objective and Methodology"))
    story.append(h2("5.1 Objectives"))
    story.append(numbered([
        "Reproduce and validate the MDAgents adaptive multi-agent architecture end-to-end on the "
        "Groq/Gemini APIs.",
        "Implement a lightweight retrieval-augmented evidence layer (RAG) using live PubMed and "
        "Wikipedia queries.",
        "Attach a calibrated, agreement-based confidence score and a structured explanation "
        "(reasoning, evidence, specialist attribution) to every recommendation.",
        "Design and implement a fully LLM-orchestrated patient digital twin capable of representing "
        "an evolving patient state.",
        "Ground the digital twin's forecasting and explanation functions directly in DT-GPT's "
        "published methodology.",
        "Identify and fix real implementation defects through live testing against model output, "
        "rather than assuming correctness.",
        "Build tooling to evaluate whether the system's stated confidence is actually calibrated "
        "against real accuracy.",
    ]))

    story.append(h2("5.2 Proposed Architecture"))
    story.append(body("The architecture consists of two integrated subsystems, shown below."))
    story.append(mono(
        "                    Clinical Query / Patient State\n"
        "                                |\n"
        "                                v\n"
        "                 +---------------------------+\n"
        "                 |   Complexity Classifier    |\n"
        "                 +-------------+---------------+\n"
        "                               |\n"
        "        +----------------------+----------------------+\n"
        "        |                      |                       |\n"
        "        v                      v                       v\n"
        "   +---------+           +-----------+           +-----------+\n"
        "   |  BASIC  |           |INTERMEDIATE|           | ADVANCED  |\n"
        "   | 1 agent |           | ~5 experts |           | 3 teams   |\n"
        "   |         |           | debate&vote|           | (IAT,...  |\n"
        "   |         |           |            |           |  ...FRDT) |\n"
        "   +----+----+           +------+-----+           +-----+-----+\n"
        "        |                       |                       |\n"
        "        +-----------+-----------+-----------+-----------+\n"
        "                    |\n"
        "                    v\n"
        "         +-----------------------+\n"
        "         |  Moderator: Final      |\n"
        "         |  Decision + Confidence |\n"
        "         +-----------+-------------+\n"
        "                     |\n"
        "                     v\n"
        "     Explainable Recommendation (answer, confidence,\n"
        "        reasoning, cited evidence, specialist attribution)\n"
        "\n"
        "   -------------------- Digital Twin Module --------------------\n"
        "\n"
        "   PatientState --> render_state_as_context() --> [shared Agent /\n"
        "   consensus_confidence() infrastructure] --> assess_risk() /\n"
        "   forecast_trajectory() / explain_prediction() / rank_interventions()"
    ))

    story.append(h2("5.3 Methodology"))
    story.append(italic_bold("Step 1 — Complexity classification"))
    story.append(body(
        "A single LLM call classifies the incoming query as basic, intermediate, or advanced, using "
        "a rubric embedded directly in the prompt."
    ))
    story.append(italic_bold("Step 2 — Adaptive recruitment"))
    story.append(body(
        "A separate recruiter LLM call invents the specialist roles appropriate to that specific "
        "query — a single generalist for basic queries, roughly five specialists for intermediate "
        "queries, or three multidisciplinary teams (always including an Initial Assessment Team and "
        "a Final Review and Decision Team) for advanced queries. No specialty list is hardcoded."
    ))
    story.append(italic_bold("Step 3 — Independent initial opinions"))
    story.append(body(
        "Each recruited agent answers the query independently, with no visibility into any other "
        "agent's answer at this stage."
    ))
    story.append(italic_bold("Step 4 — Collaborative debate"))
    story.append(body(
        "For intermediate and advanced queries, agents exchange targeted messages over multiple "
        "rounds and turns, then restate their answer after each round. A real consensus check stops "
        "the debate early if every agent's answer matches; otherwise a moderator agent reviews the "
        "disagreement and injects feedback before the next round."
    ))
    story.append(italic_bold("Step 5 — Final decision and confidence scoring"))
    story.append(body(
        "A moderator reviews the full discussion history and produces the final answer. Confidence "
        "is computed separately, as the fraction of independent agents/samples whose extracted "
        "answer matches the majority — not a number the model states about itself."
    ))
    story.append(italic_bold("Step 6 — Evidence retrieval"))
    story.append(body(
        "A lightweight retrieval stage queries PubMed and Wikipedia live, at question time, and "
        "injects the retrieved evidence into every agent's prompt, with structured citations attached "
        "to the final explanation."
    ))
    story.append(italic_bold("Step 7 — Digital twin simulation"))
    story.append(body(
        "A patient's state is represented as a structured object and rendered to text on demand. "
        "Risk assessment and trajectory forecasting sample the same question multiple times and "
        "average/vote the results, mirroring DT-GPT's own inference procedure; hypothetical "
        "interventions are projected and compared directly in a single call."
    ))
    story.append(italic_bold("Step 8 — Evaluation"))
    story.append(body(
        "Confidence is checked for calibration — does “80% confident” actually correspond to "
        "80% accuracy — by bucketing questions by stated confidence and comparing against real "
        "accuracy in each bucket."
    ))
    story.append(make_table(
        [["Metric", "Purpose"],
         ["Confidence (vote share)", "How much do independent agents/samples agree with the majority answer?"],
         ["Entropy", "How is disagreement distributed across the losing votes, not just the winner's share?"],
         ["Expected Calibration Error (ECE)", "Does stated confidence actually track real accuracy?"],
         ["Reliability diagram", "Visualizes over-/under-confidence per confidence bucket"]],
        [2.3 * inch, 4.2 * inch]))

    # ============================= 6. Simulation Platform and Requirements
    story.append(h1("6. Simulation Platform and Requirements"))
    story.append(body("The project can be implemented without specialized or expensive hardware."))
    story.append(h2("Software"))
    story.append(italic_bold("Programming"))
    story.append(body(
        "Python, used for the multi-agent pipeline, digital twin logic, RAG retrieval, and "
        "calibration evaluation."
    ))
    story.append(italic_bold("LLM Inference"))
    story.append(body(
        "Groq API (OpenAI-compatible; models used: openai/gpt-oss-20b, openai/gpt-oss-120b, "
        "qwen/qwen3.8-27b) as the primary backend; Google Gemini API (gemini-2.5-flash) for "
        "multimodal questions and as an automatic fallback under rate-limiting. No local model "
        "weights or GPU-based training are required — the entire system is orchestrated through "
        "API calls to hosted LLMs."
    ))
    story.append(italic_bold("Evidence Retrieval"))
    story.append(body(
        "Live, keyless retrieval via the NCBI PubMed E-utilities API and the Wikipedia REST API — "
        "no local corpus or vector database is built or maintained."
    ))
    story.append(italic_bold("Interfaces"))
    story.append(body(
        "Two Streamlit applications: an interactive MDAgents case walkthrough, and a digital twin "
        "patient-session dashboard."
    ))
    story.append(italic_bold("Data"))
    story.append(body(
        "Seven publicly accessible medical QA benchmark datasets (MedQA, PubMedQA, DDXPlus, SymCat, "
        "Medbullets, PMC-VQA, Path-VQA), fetched via public Hugging Face sources."
    ))
    story.append(h2("Hardware Requirements"))
    story.append(body("A normal laptop is sufficient — no GPU is required."))
    story.append(make_table(
        [["Level", "Specification"],
         ["Minimum", "Any modern processor; 8 GB RAM; ~2 GB free storage; stable internet connection for API calls"],
         ["Recommended", "16 GB RAM; Python environment; VS Code; a Groq and a Gemini API key"],
         ["GPU", "Not required — the system performs no local training or inference"]],
        [1.6 * inch, 4.9 * inch]))
    story.append(body(
        "The core system is based on prompted LLM orchestration, structured-text parsing, and "
        "agreement-based statistics rather than any locally trained model."
    ))

    # ==================================================== 7. Conclusion
    story.append(h1("7. Conclusion"))
    story.append(body(
        "A single-LLM chatbot cannot represent specialist disagreement, cannot simulate a patient's "
        "evolving state, and offers no principled signal of its own reliability. This project "
        "addresses that gap by reproducing and extending the MDAgents adaptive multi-agent "
        "architecture — with real implementation bugs found and fixed, a retrieval-augmented "
        "evidence layer, and calibrated confidence scoring — and by building a fully "
        "LLM-orchestrated patient digital twin grounded explicitly in DT-GPT's methodology, capable "
        "of simulating an evolving patient state, forecasting clinical variables, explaining its own "
        "predictions, and comparing hypothetical interventions."
    ))
    story.append(body(
        "Both components are demonstrated through interactive applications and validated against "
        "live model output. The speech-enabled interface described in the original project proposal, "
        "and a full-scale calibration benchmark across all prepared datasets, remain the primary work "
        "planned for the remainder of the project, alongside possible extensions informed by the "
        "broader literature reviewed — structured landmark-event forecasting inspired by TwinWeaver, "
        "and a Responsible Prompt Engine governance layer inspired by RHealthTwin."
    ))
    story.append(body(
        "The project therefore focuses on a specific, experimentally testable systems contribution "
        "— adaptive multi-agent routing combined with a simulated patient digital twin — rather "
        "than attempting to build a complete, clinically validated deployment."
    ))

    # ==================================================== 8. References
    story.append(h1("8. References"))
    refs = [
        "Kim, Y., Park, C., Jeong, H., Chan, Y. S., Xu, X., McDuff, D., Lee, H., Ghassemi, M., "
        "Breazeal, C., and Park, H. W., “MDAgents: An Adaptive Collaboration of LLMs for Medical "
        "Decision-Making,” Advances in Neural Information Processing Systems (NeurIPS 2024).",
        "Makarov, N., Bordukova, M., Quengdaeng, P., Garger, D., Rodriguez-Esteban, R., Schmich, F., "
        "and Menden, M. P., “Large language models forecast patient health trajectories enabling "
        "digital twins,” npj Digital Medicine, 8(1), 588, 2025.",
        "Makarov, N., Bordukova, M., Voith von Voithenberg, L., Pivel-Villanueva, E., Mielke, S., "
        "Wickes, J., Wang, H., Ma, M. D., Choi, K., Cho, K., Ra, S., Rodriguez-Esteban, R., Schmich, "
        "F., and Menden, M., “TwinWeaver: An LLM-Based Foundation Model Framework for Pan-Cancer "
        "Digital Twins,” arXiv preprint arXiv:2601.20906, 2026.",
        "Ferdousi, R., and Hossain, M. A., “RHealthTwin: Towards Responsible and Multimodal Digital "
        "Twins for Personalized Well-being,” IEEE Journal of Biomedical and Health Informatics, 2025.",
        "B.Tech Final Year Project Proposal — “Adaptive Multi-Agent Digital Twin Framework for "
        "Speech-Enabled Explainable Clinical Decision Support,” submitted to Prof. M. P. S. Bhatia.",
    ]
    ref_flowables = [Paragraph(f"[{i+1}]&nbsp;&nbsp;{r}", styles["Body"]) for i, r in enumerate(refs)]
    for f in ref_flowables:
        story.append(f)

    doc.multiBuild(story)


if __name__ == "__main__":
    build_pdf("BTP_Midterm_Report_Final.pdf")
    print("Generated BTP_Midterm_Report_Final.pdf")
