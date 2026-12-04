"""
Generates the B.Tech midterm evaluation deliverables (report .docx and
presentation .pptx) from the project's actual proposal text and validated
session work. Run once to (re)generate both files:

    python generate_btp_documents.py

Placeholders left for the user to fill in by hand (per NSUT's midterm
evaluation instructions): NSUT logo, student name(s)/roll number(s),
department, date, and demo screenshots (marked with dashed placeholder boxes).
"""
import docx
from docx import Document
from docx.shared import Inches, Pt, RGBColor, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

from pptx import Presentation
from pptx.util import Inches as PInches, Pt as PPt, Emu
from pptx.dml.color import RGBColor as PRGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE
from pptx.oxml.ns import qn as pqn

NAVY = RGBColor(0x1B, 0x3A, 0x5C)
GOLD = RGBColor(0xC9, 0x97, 0x2A)
GREY = RGBColor(0x55, 0x55, 0x55)

P_NAVY = PRGBColor(0x1B, 0x3A, 0x5C)
P_GOLD = PRGBColor(0xC9, 0x97, 0x2A)
P_WHITE = PRGBColor(0xFF, 0xFF, 0xFF)
P_LIGHT = PRGBColor(0xF2, 0xF4, 0xF7)
P_GREY = PRGBColor(0x55, 0x55, 0x55)
P_DASH = PRGBColor(0xB0, 0xB8, 0xC2)

TITLE = "Adaptive Multi-Agent Digital Twin Framework for Speech-Enabled Explainable Clinical Decision Support"
SUBTITLE = "An AI Systems Research Project — Healthcare as Application Domain"
SUPERVISOR = "Prof. M. P. S. Bhatia"

REFERENCES = [
    "Kim, Y., Park, C., Jeong, H., Chan, Y. S., Xu, X., McDuff, D., Lee, H., Ghassemi, M., "
    "Breazeal, C., & Park, H. W. (2024). MDAgents: An Adaptive Collaboration of LLMs for "
    "Medical Decision-Making. Advances in Neural Information Processing Systems (NeurIPS 2024).",
    "Makarov, N., Bordukova, M., Quengdaeng, P., Garger, D., Rodriguez-Esteban, R., Schmich, F., "
    "& Menden, M. P. (2025). Large language models forecast patient health trajectories enabling "
    "digital twins. npj Digital Medicine, 8(1), 588.",
    "Makarov, N., Bordukova, M., Voith von Voithenberg, L., Pivel-Villanueva, E., Mielke, S., "
    "Wickes, J., Wang, H., Ma, M. D., Choi, K., Cho, K., Ra, S., Rodriguez-Esteban, R., Schmich, F., "
    "& Menden, M. (2026). TwinWeaver: An LLM-Based Foundation Model Framework for Pan-Cancer "
    "Digital Twins. arXiv preprint arXiv:2601.20906.",
    "Ferdousi, R., & Hossain, M. A. (2025). RHealthTwin: Towards Responsible and Multimodal "
    "Digital Twins for Personalized Well-being. IEEE Journal of Biomedical and Health Informatics.",
    "B.Tech Final Year Project Proposal — “Adaptive Multi-Agent Digital Twin Framework for "
    "Speech-Enabled Explainable Clinical Decision Support,” submitted to Prof. M. P. S. Bhatia.",
]


# ================================================================== DOCX ===

def add_toc_field(document):
    paragraph = document.add_paragraph()
    run = paragraph.add_run()
    fld_begin = OxmlElement('w:fldChar')
    fld_begin.set(qn('w:fldCharType'), 'begin')
    instr = OxmlElement('w:instrText')
    instr.set(qn('xml:space'), 'preserve')
    instr.text = 'TOC \\o "1-2" \\h \\z \\u'
    fld_sep = OxmlElement('w:fldChar')
    fld_sep.set(qn('w:fldCharType'), 'separate')
    placeholder = OxmlElement('w:t')
    placeholder.text = "Right-click here and choose “Update Field” to generate the Table of Contents."
    fld_sep.append(placeholder)
    fld_end = OxmlElement('w:fldChar')
    fld_end.set(qn('w:fldCharType'), 'end')
    r = run._r
    r.append(fld_begin)
    r.append(instr)
    r.append(fld_sep)
    r.append(fld_end)


def add_page_number_footer(document):
    section = document.sections[0]
    footer = section.footer
    paragraph = footer.paragraphs[0]
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = paragraph.add_run()
    fld_begin = OxmlElement('w:fldChar')
    fld_begin.set(qn('w:fldCharType'), 'begin')
    instr = OxmlElement('w:instrText')
    instr.set(qn('xml:space'), 'preserve')
    instr.text = 'PAGE'
    fld_end = OxmlElement('w:fldChar')
    fld_end.set(qn('w:fldCharType'), 'end')
    r = run._r
    r.append(fld_begin)
    r.append(instr)
    r.append(fld_end)


def add_placeholder_box(document, label, height_in=1.6):
    table = document.add_table(rows=1, cols=1)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    cell = table.rows[0].cells[0]
    cell.width = Inches(6.5)
    table.rows[0].height = Inches(height_in)
    tcPr = cell._tc.get_or_add_tcPr()
    borders = OxmlElement('w:tcBorders')
    for edge in ('top', 'left', 'bottom', 'right'):
        el = OxmlElement(f'w:{edge}')
        el.set(qn('w:val'), 'dashed')
        el.set(qn('w:sz'), '12')
        el.set(qn('w:color'), '9AA5B1')
        borders.append(el)
    tcPr.append(borders)
    p = cell.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run(label)
    run.italic = True
    run.font.color.rgb = GREY
    run.font.size = Pt(11)
    document.add_paragraph()


def style_document(document):
    normal = document.styles['Normal']
    normal.font.name = 'Calibri'
    normal.font.size = Pt(11)
    for lvl, size, color in [(1, 20, NAVY), (2, 15, NAVY)]:
        try:
            h = document.styles[f'Heading {lvl}']
            h.font.name = 'Calibri'
            h.font.size = Pt(size)
            h.font.color.rgb = color
            h.font.bold = True
        except KeyError:
            pass


def add_front_page(document):
    for _ in range(2):
        document.add_paragraph()

    p = document.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    add_placeholder_box.__wrapped__ = None  # no-op, keeps linter quiet
    table = document.add_table(rows=1, cols=1)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    cell = table.rows[0].cells[0]
    cell.width = Inches(2.2)
    table.rows[0].height = Inches(2.0)
    tcPr = cell._tc.get_or_add_tcPr()
    borders = OxmlElement('w:tcBorders')
    for edge in ('top', 'left', 'bottom', 'right'):
        el = OxmlElement(f'w:{edge}')
        el.set(qn('w:val'), 'dashed')
        el.set(qn('w:sz'), '12')
        el.set(qn('w:color'), '9AA5B1')
        borders.append(el)
    tcPr.append(borders)
    cp = cell.paragraphs[0]
    cp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = cp.add_run("[ Insert NSUT Logo Here ]")
    r.italic = True
    r.font.size = Pt(11)
    r.font.color.rgb = GREY

    document.add_paragraph()
    p = document.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run("NETAJI SUBHAS UNIVERSITY OF TECHNOLOGY")
    r.bold = True
    r.font.size = Pt(16)
    r.font.color.rgb = NAVY

    p = document.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run("[ Department Name ]")
    r.italic = True
    r.font.size = Pt(12)
    r.font.color.rgb = GREY

    for _ in range(3):
        document.add_paragraph()

    p = document.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run(TITLE)
    r.bold = True
    r.font.size = Pt(22)
    r.font.color.rgb = NAVY

    p = document.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run(SUBTITLE)
    r.italic = True
    r.font.size = Pt(13)
    r.font.color.rgb = GOLD

    p = document.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run("B.Tech Final Year Project — Midterm Evaluation Report")
    r.font.size = Pt(12)

    for _ in range(3):
        document.add_paragraph()

    def centered(text, bold=False, size=12):
        pp = document.add_paragraph()
        pp.alignment = WD_ALIGN_PARAGRAPH.CENTER
        rr = pp.add_run(text)
        rr.bold = bold
        rr.font.size = Pt(size)
        return pp

    centered(f"Submitted to: {SUPERVISOR}", bold=True)
    document.add_paragraph()
    centered("Submitted by:", bold=True)
    centered("[ Student Name 1 ]  —  Roll No: [ ______ ]")
    centered("[ Student Name 2 ]  —  Roll No: [ ______ ]")
    centered("[ Student Name 3 ]  —  Roll No: [ ______ ]")
    document.add_paragraph()
    centered("Date: [ Month Year ]")

    for _ in range(3):
        document.add_paragraph()

    centered("_______________________________")
    centered(f"{SUPERVISOR} (Supervisor's Signature)")
    document.add_page_break()


def add_bullets(document, items, style='List Bullet'):
    for item in items:
        if isinstance(item, tuple):
            text, note = item
            p = document.add_paragraph(style=style)
            p.add_run(text)
            if note:
                r = p.add_run(f"  [{note}]")
                r.italic = True
                r.font.size = Pt(9)
                r.font.color.rgb = GOLD
        else:
            document.add_paragraph(item, style=style)


def build_docx(path):
    document = Document()
    section = document.sections[0]
    section.top_margin = Inches(1)
    section.bottom_margin = Inches(1)
    section.left_margin = Inches(1)
    section.right_margin = Inches(1)

    style_document(document)
    add_page_number_footer(document)
    add_front_page(document)

    document.add_heading("Table of Contents", level=1)
    add_toc_field(document)
    document.add_page_break()

    # ---------------------------------------------------------- Introduction
    document.add_heading("1. Introduction", level=1)
    document.add_paragraph(
        "Healthcare decision support has increasingly turned to large language models (LLMs) as "
        "accessible medical question-answering tools. However, the dominant deployment pattern — "
        "a single LLM behind a chat interface — cannot represent specialist disagreement, cannot "
        "simulate how a patient's condition might evolve under different interventions, and typically "
        "returns an answer without any indication of confidence or supporting evidence. This project, "
        f"“{TITLE},” is fundamentally an AI-systems research project that uses clinical decision "
        "support as its evaluation domain. Rather than proposing a new clinical algorithm, the "
        "contribution is architectural: an adaptive multi-agent system that routes a query to the "
        "right number and kind of specialist agents, reconciles their opinions into a single "
        "explainable decision, and augments this with a lightweight, LLM-orchestrated digital twin "
        "capable of simulating a patient's evolving state and comparing hypothetical interventions."
    )
    document.add_paragraph(
        "At this midterm stage, the project has focused on building and validating the two central "
        "AI-systems components of the architecture: (1) a from-scratch, locally-run reproduction and "
        "extension of the MDAgents framework (Kim et al., NeurIPS 2024), ported to run on the Groq "
        "and Gemini APIs, with real bug fixes, structured explainability, calibrated confidence "
        "scoring, and a lightweight retrieval-augmented generation (RAG) stage; and (2) a fully "
        "LLM-orchestrated digital twin module — methodologically grounded in the DT-GPT paper "
        "(Makarov et al., npj Digital Medicine, 2025) — capable of representing an evolving patient "
        "state in text, forecasting clinical variables, explaining its own predictions, and comparing "
        "hypothetical interventions. The speech-enabled interface described in the original proposal "
        "(Phase I of the phased delivery plan) remains a planned, not-yet-implemented component and is "
        "discussed in the Future Work section."
    )

    # ------------------------------------------------------------ Motivation
    document.add_heading("2. Motivation", level=1)
    document.add_paragraph(
        "Existing healthcare AI assistants are, almost without exception, single-model chatbots: one "
        "LLM, one prompt, one answer — with no memory of how a patient's condition is evolving, no "
        "mechanism to bring in a second specialist perspective, and no stated confidence in what they "
        "just told the user. Four concrete gaps motivate this project:"
    )
    add_bullets(document, [
        "Static records — Electronic Health Records store history but cannot simulate a future "
        "state or compare hypothetical interventions.",
        "Monolithic reasoning — A single LLM cannot represent specialist disagreement, cannot "
        "decide when a second opinion is warranted, and has no principled way to combine conflicting "
        "expert views.",
        "No accessible input channel — Text-only interfaces exclude elderly, visually-impaired, "
        "low-literacy, and rural multilingual users — exactly the populations most in need of "
        "decision support (addressed by the planned speech interface, Phase I).",
        "Overconfident, opaque output — Most systems return an answer with no reasoning trail, no "
        "cited evidence, and no signal of how confident the model actually is.",
    ])
    document.add_paragraph(
        "This project treats these as systems problems, not purely clinical ones: the goal is an "
        "architecture that routes, simulates, reconciles, and explains, rather than simply completing "
        "a prompt — with clinical decision support serving as a demanding, well-studied test domain "
        "for that architecture."
    )

    # -------------------------------------------------------- Literature Survey
    document.add_heading("3. Literature Survey", level=1)
    document.add_paragraph(
        "Four papers most directly informed this project's design and are summarized below."
    )

    document.add_heading("3.1 MDAgents (Kim et al., NeurIPS 2024)", level=2)
    document.add_paragraph(
        "Introduces an adaptive complexity classifier that routes each medical query to a single "
        "agent, a group of independent experts, or multiple multidisciplinary teams (basic / "
        "intermediate / advanced), followed by a moderator-feedback loop and a majority-vote final "
        "decision. Reported up to 11.8% improvement over prior multi-agent baselines across ten "
        "medical benchmarks. This is the architectural backbone this project's multi-agent router "
        "builds on; it has been fully reproduced from scratch, ported from the original OpenAI-based "
        "implementation to the Groq/Gemini APIs, and extended with a RAG stage and calibrated, "
        "agreement-based confidence scoring."
    )

    document.add_heading("3.2 DT-GPT (Makarov et al., npj Digital Medicine, 2025)", level=2)
    document.add_paragraph(
        "Fine-tunes a biomedical LLM (BioMistral-7B) on text-serialized EHR histories to forecast "
        "lab-value trajectories, sampling multiple completions per patient and averaging them into a "
        "final forecast. Achieves state-of-the-art forecasting error against 14 baselines across "
        "NSCLC, ICU, and Alzheimer's disease datasets, and demonstrates zero-shot forecasting of "
        "variables never seen during fine-tuning plus a chatbot-style interpretability interface. This "
        "is the most directly relevant digital-twin paper reviewed and is the explicit methodological "
        "basis for this project's digital twin module — specifically its “serialize patient state to "
        "text, sample and average multiple trajectories” pattern and its prediction-explanation "
        "chatbot feature, reproduced here via prompting rather than fine-tuning, since no training "
        "infrastructure or proprietary EHR access is available at this stage. DT-GPT's own ablations "
        "show that non-fine-tuned, zero-shot LLMs forecast measurably worse than its fine-tuned model; "
        "this is acknowledged as an explicit, stated limitation of the current prototype rather than "
        "glossed over."
    )

    document.add_heading("3.3 TwinWeaver (Makarov et al., 2026 preprint)", level=2)
    document.add_paragraph(
        "DT-GPT's successor, trained on 93,054 real-world oncology patients (the Flatiron "
        "Health-Foundation Medicine database) across 20 cancer types, jointly forecasting biomarkers "
        "and landmark clinical events (survival, progression, therapy switching) via a three-class "
        "occurred/not-occurred/censored framing, with a reasoning extension trained via reinforcement "
        "learning (GRPO) against a forecast-accuracy reward. Reviewed for its landmark-event "
        "prediction framework, but not directly replicated in this project: it depends on a "
        "proprietary, industry-partnership dataset that is not accessible here, and its reasoning "
        "extension requires fine-tuning infrastructure outside the current scope. Documented as "
        "related work and a longer-term direction should real clinical data access and training "
        "infrastructure become available."
    )

    document.add_heading("3.4 RHealthTwin (Ferdousi & Hossain, IEEE JBHI, 2025)", level=2)
    document.add_paragraph(
        "Proposes a Responsible Prompt Engine that extracts structured slots (context, ethical "
        "justification, role, tone, safety filters, few-shot examples) from a raw user query and "
        "dynamically constructs a governed system instruction and user prompt aligned with the World "
        "Health Organization's six AI-ethics principles, with a feedback loop that adapts future "
        "prompts based on user reaction. Not a patient-trajectory digital twin in the DT-GPT sense, "
        "but directly relevant to this project's explainability and governance goals; its Responsible "
        "Prompt Engine is a promising, low-cost (pure prompt-engineering, no fine-tuning required) "
        "future addition to wrap both the multi-agent router and digital twin module, discussed "
        "further in Future Work."
    )

    # -------------------------------------------------------- Problem Statement
    document.add_heading("4. Problem Statement", level=1)
    add_bullets(document, [
        "Static records — EHRs store history but cannot simulate a future state or compare "
        "hypothetical interventions.",
        "Monolithic reasoning — a single LLM answering every query cannot represent specialist "
        "disagreement, cannot decide when a second opinion is needed, and offers no principled way "
        "to combine conflicting expert views.",
        "No accessible input channel — text-only interfaces exclude elderly, visually-impaired, "
        "low-literacy, and rural multilingual users — exactly the populations most in need of "
        "decision support.",
        "Overconfident, opaque output — most systems return an answer with no reasoning trail, no "
        "cited evidence, and no signal of how confident the model actually is.",
    ])
    document.add_paragraph(
        "This project addresses the gap between AI chatbots and AI systems: architectures that route, "
        "simulate, reconcile, and explain, rather than simply complete a prompt."
    )

    # ---------------------------------------------------- Objective & Methodology
    document.add_heading("5. Objective and Methodology", level=1)
    document.add_heading("5.1 Objectives", level=2)
    add_bullets(document, [
        ("Reproduce and validate the MDAgents adaptive multi-agent architecture end-to-end on the "
         "Groq/Gemini APIs, including a working RAG stage and calibrated, agreement-based confidence "
         "scoring.", "Done"),
        ("Attach structured explainability (reasoning, cited evidence, per-specialist attribution) "
         "and calibrated confidence to every recommendation the system produces.", "Done"),
        ("Prototype a lightweight, LLM-orchestrated patient digital twin capable of simulating an "
         "evolving patient state and comparing hypothetical interventions.", "Done"),
        ("Implement a speech-in / speech-out interface (ASR → structured extraction → TTS) as "
         "the primary accessibility-oriented interaction mode.", "Planned — Phase I"),
        ("Evaluate the multi-agent architecture against a single-LLM baseline on routing accuracy, "
         "response relevance, and explanation quality.", "Partially done"),
    ])

    document.add_heading("5.2 Methodology — Adaptive Multi-Agent Router", level=2)
    document.add_paragraph(
        "Each incoming query is first passed through a complexity classifier that labels it basic, "
        "intermediate, or advanced. Basic queries are answered by a single agent. Intermediate "
        "queries recruit an independent panel of specialist agents, each producing an initial "
        "answer-formatted opinion, followed by several rounds of peer-to-peer debate (agents "
        "selectively address each other with agreement, disagreement, or clarifying questions) and a "
        "moderator that synthesizes the final decision from the full transcript. Advanced queries "
        "recruit multiple hierarchical, multidisciplinary teams whose synthesized reports are reviewed "
        "by a final decision-maker. Across all paths, a lightweight retrieval-augmented generation "
        "(RAG) stage pulls supporting evidence from PubMed and Wikipedia, and a calibrated confidence "
        "score is computed as the agreement (vote share) across independent agent opinions, attached "
        "to every final answer alongside its full reasoning trail and per-specialist attribution."
    )
    add_placeholder_box(document, "[ Paste MDAgents demo screenshot here — e.g. Step 3: Collaboration / Step 4: Final Decision ]")

    document.add_heading("5.3 Methodology — Patient Digital Twin", level=2)
    document.add_paragraph(
        "A patient's evolving state is represented as a structured object (demographics, history, "
        "medications, a vitals timeline, a symptoms timeline, and accumulated interpretive notes), "
        "rendered on demand into a plain-text clinical vignette that any LLM call in the system can "
        "consume — the same design pattern DT-GPT uses to serialize EHR data into text. New "
        "observations are folded into the timeline and summarized into an interpretive note. Risk "
        "assessment and variable forecasting both sample multiple independent LLM completions for the "
        "same query and average or vote them into a single output, mirroring DT-GPT's “generate "
        "multiple trajectories, average them” approach. A dedicated explanation function reproduces "
        "DT-GPT's interpretability chatbot, asking the model what in the patient's history most "
        "influenced a given prediction. Hypothetical interventions are compared by projecting each "
        "one's plausible near-term effect and asking the model to rank all projected outcomes "
        "side-by-side in a single call — a design change made after an earlier version, which re-ran "
        "the full multi-agent debate independently per intervention, was found during testing to "
        "produce confidence scores that were not actually comparable across separately-recruited teams."
    )
    add_placeholder_box(document, "[ Paste Digital Twin demo screenshot here — e.g. patient state, risk assessment, or intervention ranking ]")

    document.add_heading("5.4 Implementation Validation", level=2)
    document.add_paragraph(
        "Three concrete implementation bugs were found through live testing against real model output "
        "and fixed during development, illustrating the engineering rigor behind the reported "
        "results: (1) an answer-extraction bug where a naive regex scan picked up a distractor option "
        "letter mentioned later in an agent's reasoning instead of its actually stated answer; (2) a "
        "debate-loop bug that produced a nonsensical “expert talking to itself” transcript whenever "
        "only one specialist could be parsed from the recruiter's response; and (3) a "
        "confidence-extraction bug where live debate messages were overwriting the original, "
        "answer-bearing opinions the confidence calculation depended on. Each was root-caused via "
        "direct reproduction, fixed, and re-validated against the live Groq/Gemini APIs."
    )

    # ------------------------------------------------- Simulation Platform
    document.add_heading("6. Simulation Platform and Requirements", level=1)
    add_bullets(document, [
        "Language / runtime: Python 3.x, isolated virtual environment (.venv)",
        "LLM inference backends: Groq API (OpenAI-compatible; models used — openai/gpt-oss-20b, "
        "openai/gpt-oss-120b, qwen/qwen3.8-27b) as the primary text backend; Google Gemini API "
        "(gemini-2.5-flash) for multimodal/image questions and as an automatic fallback under Groq "
        "rate-limiting.",
        "No GPU and no local model training required — the entire system is orchestrated purely "
        "through API calls to hosted LLMs, consistent with a “no trained models, specialization "
        "through prompting” design philosophy.",
        "Interactive demonstration apps: Streamlit (a single-case MDAgents walkthrough, and a digital "
        "twin patient-session demo).",
        "Retrieval-augmented generation: lightweight, live retrieval via the PubMed E-utilities API "
        "and the Wikipedia API (no local vector database).",
        "Supporting libraries: python-dotenv (API key management), google-generativeai, "
        "groq/openai client libraries, matplotlib (calibration reliability diagrams).",
        "Benchmark datasets identified for full-scale evaluation: MedQA, PubMedQA, DDXPlus, SymCat, "
        "Medbullets, PMC-VQA, Path-VQA (fetched via public Hugging Face sources); MIMIC-III/IV and "
        "MIMIC-CXR require PhysioNet credentialing and are noted as a longer-term data-access "
        "dependency.",
        "Version control: Git/GitHub.",
    ])

    # ------------------------------------------------------------- Conclusion
    document.add_heading("7. Conclusion", level=1)
    document.add_paragraph(
        "At the midterm stage, this project has delivered a validated, from-scratch reproduction of "
        "the MDAgents adaptive multi-agent architecture running entirely on freely-available LLM "
        "APIs, extended with real bug fixes, a working RAG evidence stage, and calibrated confidence "
        "scoring — together with a working, fully LLM-orchestrated digital twin module grounded "
        "explicitly in the DT-GPT methodology, capable of representing an evolving patient state, "
        "forecasting clinical variables, explaining its own predictions, and comparing hypothetical "
        "interventions. Both components are demonstrated through interactive applications and have "
        "been validated against live model output, with several real implementation bugs found and "
        "fixed in the process. The speech-enabled interface (Phase I of the original proposal) and a "
        "full quantitative benchmark against a single-LLM baseline remain the primary work planned "
        "for the remainder of the project, alongside possible extensions informed by the broader "
        "digital-twin literature reviewed — structured landmark-event forecasting inspired by "
        "TwinWeaver, and a Responsible Prompt Engine governance layer inspired by RHealthTwin."
    )

    # ------------------------------------------------------------- References
    document.add_heading("8. References", level=1)
    for ref in REFERENCES:
        document.add_paragraph(ref, style='List Number')

    document.save(path)


# ================================================================== PPTX ===

def p_set_font(run, size=18, color=P_NAVY, bold=False, italic=False, name="Calibri"):
    run.font.size = PPt(size)
    run.font.color.rgb = color
    run.font.bold = bold
    run.font.italic = italic
    run.font.name = name


def add_background(slide, color=P_WHITE):
    slide.background.fill.solid()
    slide.background.fill.fore_color.rgb = color


def add_title_bar(slide, prs, title, subtitle=None):
    band = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, prs.slide_width, PInches(1.15))
    band.fill.solid()
    band.fill.fore_color.rgb = P_NAVY
    band.line.fill.background()
    band.shadow.inherit = False

    accent = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, PInches(1.15), PInches(2.2), PPt(4))
    accent.fill.solid()
    accent.fill.fore_color.rgb = P_GOLD
    accent.line.fill.background()
    accent.shadow.inherit = False

    tb = slide.shapes.add_textbox(PInches(0.5), PInches(0.12), prs.slide_width - PInches(1), PInches(0.9))
    tf = tb.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    run = p.add_run()
    run.text = title
    p_set_font(run, size=26, color=P_WHITE, bold=True)
    if subtitle:
        p2 = tf.add_paragraph()
        run2 = p2.add_run()
        run2.text = subtitle
        p_set_font(run2, size=13, color=P_GOLD, italic=True)


def add_footer(slide, prs, text, page_num):
    tb = slide.shapes.add_textbox(PInches(0.4), prs.slide_height - PInches(0.4), prs.slide_width - PInches(1.6), PInches(0.3))
    tf = tb.text_frame
    p = tf.paragraphs[0]
    run = p.add_run()
    run.text = text
    p_set_font(run, size=10, color=P_GREY)

    tb2 = slide.shapes.add_textbox(prs.slide_width - PInches(1.0), prs.slide_height - PInches(0.4), PInches(0.7), PInches(0.3))
    tf2 = tb2.text_frame
    p2 = tf2.paragraphs[0]
    p2.alignment = PP_ALIGN.RIGHT
    run2 = p2.add_run()
    run2.text = str(page_num)
    p_set_font(run2, size=10, color=P_GREY)


def new_slide(prs):
    blank = prs.slide_layouts[6]
    return prs.slides.add_slide(blank)


def add_content_slide(prs, title, bullets, subtitle=None, page_num=1, bullet_size=18):
    slide = new_slide(prs)
    add_background(slide)
    add_title_bar(slide, prs, title, subtitle)

    tb = slide.shapes.add_textbox(PInches(0.7), PInches(1.5), prs.slide_width - PInches(1.4), prs.slide_height - PInches(2.2))
    tf = tb.text_frame
    tf.word_wrap = True
    for i, item in enumerate(bullets):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.space_after = PPt(10)
        if isinstance(item, tuple):
            text, note = item
            run = p.add_run()
            run.text = f"•  {text}"
            p_set_font(run, size=bullet_size, color=P_NAVY)
            if note:
                run2 = p.add_run()
                run2.text = f"   [{note}]"
                p_set_font(run2, size=bullet_size - 4, color=P_GOLD, italic=True, bold=True)
        else:
            run = p.add_run()
            run.text = f"•  {item}"
            p_set_font(run, size=bullet_size, color=P_NAVY)

    add_footer(slide, prs, "BTP Midterm Evaluation — Adaptive Multi-Agent Digital Twin Framework", page_num)
    return slide


def add_title_slide(prs, page_num=1):
    slide = new_slide(prs)
    add_background(slide)
    band = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, prs.slide_width, prs.slide_height)
    band.fill.solid()
    band.fill.fore_color.rgb = P_NAVY
    band.line.fill.background()
    band.shadow.inherit = False

    logo_box = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, prs.slide_width - PInches(2.3), PInches(0.4), PInches(1.8), PInches(1.2))
    logo_box.fill.solid()
    logo_box.fill.fore_color.rgb = P_WHITE
    logo_box.line.color.rgb = P_DASH
    logo_box.line.dash_style = None
    logo_box.shadow.inherit = False
    lf = logo_box.text_frame
    lf.word_wrap = True
    lp = lf.paragraphs[0]
    lp.alignment = PP_ALIGN.CENTER
    lr = lp.add_run()
    lr.text = "[ NSUT LOGO ]"
    p_set_font(lr, size=11, color=P_GREY, italic=True)

    tb = slide.shapes.add_textbox(PInches(0.9), PInches(1.9), prs.slide_width - PInches(1.8), PInches(2.6))
    tf = tb.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    run = p.add_run()
    run.text = TITLE
    p_set_font(run, size=32, color=P_WHITE, bold=True)
    p.alignment = PP_ALIGN.CENTER

    p2 = tf.add_paragraph()
    p2.alignment = PP_ALIGN.CENTER
    r2 = p2.add_run()
    r2.text = SUBTITLE
    p_set_font(r2, size=16, color=P_GOLD, italic=True)

    p3 = tf.add_paragraph()
    p3.alignment = PP_ALIGN.CENTER
    p3.space_before = PPt(18)
    r3 = p3.add_run()
    r3.text = "B.Tech Final Year Project — Midterm Evaluation"
    p_set_font(r3, size=14, color=P_WHITE)

    info = slide.shapes.add_textbox(PInches(0.9), PInches(5.3), prs.slide_width - PInches(1.8), PInches(1.8))
    itf = info.text_frame
    itf.word_wrap = True
    lines = [
        (f"Submitted to: {SUPERVISOR}", False),
        ("Presented by: [ Student Name(s) ]", False),
        ("Roll No(s): [ ______ ]", False),
        ("Date: [ Month Year ]", False),
    ]
    for i, (text, bold) in enumerate(lines):
        p = itf.paragraphs[0] if i == 0 else itf.add_paragraph()
        p.alignment = PP_ALIGN.CENTER
        r = p.add_run()
        r.text = text
        p_set_font(r, size=14, color=P_WHITE, bold=bold)

    add_footer(slide, prs, "BTP Midterm Evaluation — Adaptive Multi-Agent Digital Twin Framework", page_num)
    return slide


def add_diagram_slide(prs, title, boxes, page_num=1, subtitle=None):
    """boxes: list of label strings rendered as a left-to-right flow with arrows."""
    slide = new_slide(prs)
    add_background(slide)
    add_title_bar(slide, prs, title, subtitle)

    n = len(boxes)
    total_w = prs.slide_width - PInches(1.0)
    box_w = Emu(int((total_w - PInches(0.5) * (n - 1)) / n))
    x = PInches(0.5)
    y = PInches(3.0)
    box_h = PInches(1.3)
    for i, label in enumerate(boxes):
        shape = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, x, y, box_w, box_h)
        shape.fill.solid()
        shape.fill.fore_color.rgb = P_LIGHT if i % 2 == 0 else P_NAVY
        shape.line.color.rgb = P_NAVY
        shape.shadow.inherit = False
        tf = shape.text_frame
        tf.word_wrap = True
        p = tf.paragraphs[0]
        p.alignment = PP_ALIGN.CENTER
        run = p.add_run()
        run.text = label
        p_set_font(run, size=13, color=P_NAVY if i % 2 == 0 else P_WHITE, bold=True)
        tf.vertical_anchor = MSO_ANCHOR.MIDDLE

        if i < n - 1:
            arrow_x = Emu(int(x) + int(box_w))
            arrow = slide.shapes.add_shape(MSO_SHAPE.RIGHT_ARROW, arrow_x, Emu(int(y) + int(box_h) // 2 - int(PInches(0.15))), PInches(0.5), PInches(0.3))
            arrow.fill.solid()
            arrow.fill.fore_color.rgb = P_GOLD
            arrow.line.fill.background()
            arrow.shadow.inherit = False
        x = Emu(int(x) + int(box_w) + int(PInches(0.5)))

    add_footer(slide, prs, "BTP Midterm Evaluation — Adaptive Multi-Agent Digital Twin Framework", page_num)
    return slide


def add_placeholder_slide(prs, title, caption, page_num=1):
    slide = new_slide(prs)
    add_background(slide)
    add_title_bar(slide, prs, title)

    box = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, PInches(1.2), PInches(1.7), prs.slide_width - PInches(2.4), prs.slide_height - PInches(3.2))
    box.fill.solid()
    box.fill.fore_color.rgb = P_LIGHT
    box.line.color.rgb = P_DASH
    box.line.width = PPt(1.5)
    box.shadow.inherit = False
    tf = box.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    run = p.add_run()
    run.text = caption
    p_set_font(run, size=16, color=P_GREY, italic=True)

    add_footer(slide, prs, "BTP Midterm Evaluation — Adaptive Multi-Agent Digital Twin Framework", page_num)
    return slide


def add_table_slide(prs, title, headers, rows, page_num=1):
    slide = new_slide(prs)
    add_background(slide)
    add_title_bar(slide, prs, title)

    n_rows = len(rows) + 1
    n_cols = len(headers)
    left, top = PInches(0.7), PInches(1.7)
    width, height = prs.slide_width - PInches(1.4), PInches(0.7) * n_rows
    table_shape = slide.shapes.add_table(n_rows, n_cols, left, top, width, height)
    table = table_shape.table
    for c, h in enumerate(headers):
        cell = table.cell(0, c)
        cell.text = h
        cell.fill.solid()
        cell.fill.fore_color.rgb = P_NAVY
        for p in cell.text_frame.paragraphs:
            for r in p.runs:
                p_set_font(r, size=14, color=P_WHITE, bold=True)
    for ri, row in enumerate(rows, start=1):
        for c, val in enumerate(row):
            cell = table.cell(ri, c)
            cell.text = val
            cell.fill.solid()
            cell.fill.fore_color.rgb = P_LIGHT if ri % 2 else P_WHITE
            for p in cell.text_frame.paragraphs:
                for r in p.runs:
                    p_set_font(r, size=13, color=P_NAVY)

    add_footer(slide, prs, "BTP Midterm Evaluation — Adaptive Multi-Agent Digital Twin Framework", page_num)
    return slide


def build_pptx(path):
    prs = Presentation()
    prs.slide_width = PInches(13.333)
    prs.slide_height = PInches(7.5)

    n = 1
    add_title_slide(prs, page_num=n); n += 1

    add_content_slide(prs, "Vision & Motivation", [
        "Existing healthcare AI assistants are single-model chatbots: one LLM, one prompt, one answer.",
        "No memory of how a patient's condition is evolving.",
        "No mechanism to bring in a second specialist perspective.",
        "No stated confidence in what the system just told the user.",
        "This project: an AI-systems architecture that routes, simulates, reconciles, and explains — evaluated in a healthcare setting.",
    ], page_num=n); n += 1

    add_content_slide(prs, "Problem Statement", [
        "Static records — EHRs cannot simulate a future state or compare interventions.",
        "Monolithic reasoning — a single LLM cannot represent specialist disagreement.",
        "No accessible input channel — text-only excludes elderly, low-literacy, rural users.",
        "Overconfident, opaque output — answers with no reasoning trail or confidence signal.",
    ], page_num=n); n += 1

    add_content_slide(prs, "Research Objectives", [
        ("Reproduce and validate the MDAgents adaptive multi-agent architecture (Groq/Gemini)", "Done"),
        ("Structured explainability + calibrated confidence on every recommendation", "Done"),
        ("LLM-orchestrated patient digital twin (state simulation + what-if comparison)", "Done"),
        ("Speech-in / speech-out interface (ASR → extraction → TTS)", "Planned"),
        ("Benchmark multi-agent architecture vs. single-LLM baseline", "Partial"),
    ], page_num=n); n += 1

    add_content_slide(prs, "Literature Survey (1/2)", [
        "MDAgents (Kim et al., NeurIPS 2024) — adaptive complexity routing + multi-agent debate + moderator; up to 11.8% improvement over prior baselines. Backbone of our multi-agent router.",
        "DT-GPT (Makarov et al., npj Digital Medicine 2025) — fine-tuned LLM forecasts patient trajectories from serialized EHR text; SOTA vs. 14 baselines. Methodological basis of our digital twin.",
    ], page_num=n, bullet_size=16); n += 1

    add_content_slide(prs, "Literature Survey (2/2)", [
        "TwinWeaver (2026 preprint) — pan-cancer foundation model, landmark event forecasting. Reviewed as related work; needs proprietary data + fine-tuning infra, not replicated now.",
        "RHealthTwin (Ferdousi & Hossain, IEEE JBHI 2025) — Responsible Prompt Engine for WHO-aligned governance. Noted as a future, prompting-only addition (no fine-tuning needed).",
    ], page_num=n, bullet_size=16); n += 1

    add_diagram_slide(prs, "System Architecture — Multi-Agent Router",
                       ["Query", "Complexity\nClassification", "Expert\nRecruitment", "Debate &\nConsensus", "Explanation +\nConfidence"],
                       page_num=n); n += 1

    add_content_slide(prs, "Methodology — Adaptive Multi-Agent Router", [
        "Complexity classifier labels each query basic / intermediate / advanced.",
        "Basic: single agent. Intermediate: expert panel + peer debate. Advanced: multiple hierarchical teams.",
        "Moderator synthesizes the final decision from the full transcript.",
        "RAG stage pulls supporting evidence from PubMed and Wikipedia.",
        "Confidence = agreement (vote share) across independent agent opinions.",
    ], page_num=n); n += 1

    add_content_slide(prs, "Methodology — Patient Digital Twin", [
        "PatientState: demographics, history, medications, vitals timeline, symptoms timeline, notes.",
        "State rendered to plain text on demand — same pattern DT-GPT uses to serialize EHRs.",
        "Risk assessment & forecasting: sample multiple LLM completions, average/vote (DT-GPT-style).",
        "explain_prediction(): reproduces DT-GPT's interpretability chatbot.",
        "rank_interventions(): projects each hypothetical intervention, ranks them side-by-side in one call.",
    ], page_num=n); n += 1

    add_placeholder_slide(prs, "Demo: MDAgents Case Walkthrough",
                           "[ Paste MDAgents demo screenshot here ]", page_num=n); n += 1

    add_placeholder_slide(prs, "Demo: Digital Twin Dashboard",
                           "[ Paste Digital Twin demo screenshot here ]", page_num=n); n += 1

    add_content_slide(prs, "Implementation Validation & Debugging", [
        "Answer-extraction bug: regex picked up a distractor letter mentioned later in the reasoning instead of the stated answer — fixed by anchoring to the “Answer:” marker.",
        "Self-debate bug: a lone recruited expert was made to message itself when no peer was available — fixed by skipping debate when only one agent is recruited.",
        "Confidence-extraction bug: live debate messages were overwriting the answer-bearing opinions needed for confidence — fixed by keeping them separate.",
        "All three found via live testing against real model output, root-caused, and re-validated.",
    ], page_num=n); n += 1

    add_content_slide(prs, "Simulation Platform & Tech Stack", [
        "Python 3.x, isolated virtual environment",
        "Groq API (openai/gpt-oss-20b, gpt-oss-120b, qwen/qwen3.8-27b) — primary backend",
        "Google Gemini API (gemini-2.5-flash) — multimodal + automatic fallback",
        "No GPU / no local training — pure API-orchestrated inference",
        "Streamlit interactive demos; RAG via PubMed + Wikipedia APIs",
    ], page_num=n); n += 1

    add_table_slide(prs, "Current Status vs. Roadmap",
                     ["Phase", "Focus", "Status"],
                     [
                         ["I", "Speech-to-structured-data pipeline (ASR + NLP)", "Planned"],
                         ["II", "Adaptive multi-agent router + consensus engine", "Done"],
                         ["III", "Digital twin + calibrated, evidence-linked explanations", "Partially done"],
                     ], page_num=n); n += 1

    add_content_slide(prs, "Future Work & Conclusion", [
        "Implement the speech-in / speech-out interface (Phase I).",
        "Run the full quantitative benchmark against a single-LLM baseline (evaluate_calibration.py tooling already built).",
        "Explore a Responsible Prompt Engine governance layer (RHealthTwin-inspired).",
        "Explore structured landmark-event forecasting (TwinWeaver-inspired), pending real data access.",
        "Thank you — Questions?",
    ], page_num=n); n += 1

    prs.save(path)


if __name__ == "__main__":
    build_docx("BTP_Midterm_Report.docx")
    build_pptx("BTP_Midterm_Presentation.pptx")
    print("Generated BTP_Midterm_Report.docx and BTP_Midterm_Presentation.pptx")
