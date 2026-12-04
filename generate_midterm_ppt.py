"""
Generates the BTP midterm presentation following the agreed 9-topic structure
(Introduction / Problem Statement / Literature Review / Methodology-Digital Twin /
Methodology-MDAgents / Architecture / Results / Future Scope / References),
styled after Group19_EE2_draft.pptx: Times New Roman, terracotta-red section
chips (#C0504D), pale blue-grey content panels, stage flowcharts with the
final box highlighted, logo slot + page number on every slide.

Run:
    python generate_midterm_ppt.py
"""
from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE

FONT = "Times New Roman"

ACCENT = RGBColor(0xC0, 0x50, 0x4D)       # terracotta red - chips, table headers, flow highlights
LIGHT_BLUE = RGBColor(0xD0, 0xD8, 0xE8)   # flowchart box fill (non-final)
PALE = RGBColor(0xF4, 0xF6, 0xFA)         # body panel fill
TABLE_BODY = RGBColor(0xE9, 0xED, 0xF4)   # table body row fill
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
BLACK = RGBColor(0x00, 0x00, 0x00)
GREY = RGBColor(0x59, 0x59, 0x59)
PAGE_GREY = RGBColor(0x7F, 0x7F, 0x7F)

SLIDE_W = Inches(13.333)
SLIDE_H = Inches(7.5)


def set_font(run, size=13.5, bold=False, color=BLACK, name=FONT):
    run.font.name = name
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.color.rgb = color


def new_slide(prs):
    return prs.slides.add_slide(prs.slide_layouts[6])  # blank


def add_logo_slot(slide):
    box = slide.shapes.add_shape(MSO_SHAPE.OVAL, Inches(12.42), Inches(0.04), Inches(0.88), Inches(0.88))
    box.fill.solid()
    box.fill.fore_color.rgb = PALE
    box.line.color.rgb = LIGHT_BLUE
    box.line.width = Pt(0.75)
    box.shadow.inherit = False
    tf = box.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    r = p.add_run()
    r.text = "NSUT\nLOGO"
    set_font(r, size=7, color=GREY)


def add_page_number(slide, n):
    tb = slide.shapes.add_textbox(Inches(11.60), Inches(7.08), Inches(1.40), Inches(0.30))
    p = tb.text_frame.paragraphs[0]
    p.alignment = PP_ALIGN.RIGHT
    r = p.add_run()
    r.text = str(n)
    set_font(r, size=10, color=PAGE_GREY)


def add_title(slide, text, bold=True, size=32):
    tb = slide.shapes.add_textbox(Inches(0.35), Inches(0.08), Inches(11.8), Inches(0.75))
    tf = tb.text_frame
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    p = tf.paragraphs[0]
    r = p.add_run()
    r.text = text
    set_font(r, size=size, bold=bold, color=BLACK)


def content_slide(prs, n, title):
    slide = new_slide(prs)
    add_title(slide, title)
    add_logo_slot(slide)
    add_page_number(slide, n)
    return slide


def add_chip(slide, x, y, w, h, text, size=12.5):
    box = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    box.fill.solid()
    box.fill.fore_color.rgb = ACCENT
    box.line.color.rgb = ACCENT
    box.shadow.inherit = False
    tf = box.text_frame
    tf.margin_left = Pt(6); tf.margin_right = Pt(6); tf.margin_top = Pt(2); tf.margin_bottom = Pt(2)
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    p = tf.paragraphs[0]
    r = p.add_run()
    r.text = text
    set_font(r, size=size, bold=True, color=WHITE)
    return box


def add_panel(slide, x, y, w, h, lines, size=12.5, fill=PALE, align=PP_ALIGN.LEFT, bullet=True):
    box = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    box.fill.solid()
    box.fill.fore_color.rgb = fill
    box.line.color.rgb = fill
    box.shadow.inherit = False
    tf = box.text_frame
    tf.word_wrap = True
    tf.margin_left = Pt(8); tf.margin_right = Pt(8); tf.margin_top = Pt(6); tf.margin_bottom = Pt(6)
    if isinstance(lines, str):
        lines = [lines]
    for i, line in enumerate(lines):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        p.space_after = Pt(4)
        prefix = "•  " if (bullet and len(lines) > 1) else ""
        r = p.add_run()
        r.text = prefix + line
        set_font(r, size=size, color=BLACK)
    return box


def add_table(slide, x, y, w, h, headers, rows, header_size=11.5, body_size=11):
    n_rows = len(rows) + 1
    n_cols = len(headers)
    gtable = slide.shapes.add_table(n_rows, n_cols, Inches(x), Inches(y), Inches(w), Inches(h))
    table = gtable.table
    for c, htext in enumerate(headers):
        cell = table.cell(0, c)
        cell.text = ""
        cell.fill.solid()
        cell.fill.fore_color.rgb = ACCENT
        cell.margin_left = Pt(4); cell.margin_right = Pt(4)
        p = cell.text_frame.paragraphs[0]
        r = p.add_run()
        r.text = htext
        set_font(r, size=header_size, bold=True, color=WHITE)
    for ri, row in enumerate(rows, start=1):
        for c, val in enumerate(row):
            cell = table.cell(ri, c)
            cell.text = ""
            cell.fill.solid()
            cell.fill.fore_color.rgb = TABLE_BODY if ri % 2 == 1 else WHITE
            cell.margin_left = Pt(4); cell.margin_right = Pt(4)
            p = cell.text_frame.paragraphs[0]
            r = p.add_run()
            r.text = val
            set_font(r, size=body_size, color=BLACK)
    return gtable


def add_flow_vertical(slide, x, y, w, box_h, gap, labels, highlight_last=True):
    cy = y
    n = len(labels)
    for i, label in enumerate(labels):
        is_last = (i == n - 1) and highlight_last
        box = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x), Inches(cy), Inches(w), Inches(box_h))
        box.fill.solid()
        box.fill.fore_color.rgb = ACCENT if is_last else LIGHT_BLUE
        box.line.color.rgb = ACCENT if is_last else LIGHT_BLUE
        box.shadow.inherit = False
        tf = box.text_frame
        tf.word_wrap = True
        tf.vertical_anchor = MSO_ANCHOR.MIDDLE
        p = tf.paragraphs[0]
        p.alignment = PP_ALIGN.CENTER
        r = p.add_run()
        r.text = label
        set_font(r, size=11, bold=True, color=WHITE if is_last else BLACK)
        cy += box_h
        if i < n - 1:
            arrow = slide.shapes.add_shape(MSO_SHAPE.DOWN_ARROW, Inches(x + w / 2 - 0.09), Inches(cy), Inches(0.18), Inches(gap))
            arrow.fill.solid()
            arrow.fill.fore_color.rgb = ACCENT
            arrow.line.fill.background()
            arrow.shadow.inherit = False
            cy += gap


def add_flow_horizontal(slide, x, y, box_w, h, gap, labels, highlight_last=False):
    cx = x
    n = len(labels)
    for i, label in enumerate(labels):
        is_last = (i == n - 1) and highlight_last
        box = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(cx), Inches(y), Inches(box_w), Inches(h))
        box.fill.solid()
        box.fill.fore_color.rgb = ACCENT if is_last else LIGHT_BLUE
        box.line.color.rgb = ACCENT if is_last else LIGHT_BLUE
        box.shadow.inherit = False
        tf = box.text_frame
        tf.word_wrap = True
        tf.vertical_anchor = MSO_ANCHOR.MIDDLE
        p = tf.paragraphs[0]
        p.alignment = PP_ALIGN.CENTER
        r = p.add_run()
        r.text = label
        set_font(r, size=10.5, bold=True, color=WHITE if is_last else BLACK)
        cx += box_w
        if i < n - 1:
            arrow = slide.shapes.add_shape(MSO_SHAPE.RIGHT_ARROW, Inches(cx), Inches(y + h / 2 - 0.08), Inches(gap), Inches(0.16))
            arrow.fill.solid()
            arrow.fill.fore_color.rgb = ACCENT
            arrow.line.fill.background()
            arrow.shadow.inherit = False
            cx += gap


def add_numbered_item(slide, x, y, w, h, number, text, num_w=0.55):
    badge = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x), Inches(y), Inches(num_w), Inches(h))
    badge.fill.solid()
    badge.fill.fore_color.rgb = ACCENT
    badge.line.color.rgb = ACCENT
    badge.shadow.inherit = False
    tf = badge.text_frame
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    r = p.add_run()
    r.text = number
    set_font(r, size=13, bold=True, color=WHITE)

    content = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x + num_w + 0.08), Inches(y), Inches(w - num_w - 0.08), Inches(h))
    content.fill.solid()
    content.fill.fore_color.rgb = PALE
    content.line.color.rgb = PALE
    content.shadow.inherit = False
    tf2 = content.text_frame
    tf2.word_wrap = True
    tf2.vertical_anchor = MSO_ANCHOR.MIDDLE
    tf2.margin_left = Pt(6)
    p2 = tf2.paragraphs[0]
    r2 = p2.add_run()
    r2.text = text
    set_font(r2, size=11.5, color=BLACK)


def add_placeholder_image_box(slide, x, y, w, h, caption="[ Paste screenshot here ]"):
    box = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    box.fill.solid()
    box.fill.fore_color.rgb = PALE
    box.line.color.rgb = LIGHT_BLUE
    box.line.width = Pt(1.25)
    box.shadow.inherit = False
    tf = box.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    r = p.add_run()
    r.text = caption
    set_font(r, size=11, color=GREY)


def add_caption(slide, x, y, w, text):
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(0.25))
    p = tb.text_frame.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    r = p.add_run()
    r.text = text
    set_font(r, size=10, bold=True, color=BLACK)


TEAM = [
    ("[Roll No]", "Swati"),
    ("[Roll No]", "Siya"),
    ("[Roll No]", "Dakshbir"),
]

TITLE_TEXT = "Adaptive Multi-Agent Digital Twin Framework for Speech-Enabled Explainable Clinical Decision Support"


def add_title_slide(prs):
    slide = new_slide(prs)
    logo = slide.shapes.add_shape(MSO_SHAPE.OVAL, Inches(5.75), Inches(0.19), Inches(1.84), Inches(1.84))
    logo.fill.solid()
    logo.fill.fore_color.rgb = PALE
    logo.line.color.rgb = LIGHT_BLUE
    logo.shadow.inherit = False
    tf = logo.text_frame
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    r = p.add_run()
    r.text = "NSUT\nLOGO"
    set_font(r, size=12, color=GREY)

    tb = slide.shapes.add_textbox(Inches(1.2), Inches(2.25), Inches(10.93), Inches(1.75))
    tf = tb.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    r = p.add_run()
    r.text = TITLE_TEXT
    set_font(r, size=30, bold=False, color=BLACK)

    tb2 = slide.shapes.add_textbox(Inches(2.2), Inches(4.10), Inches(8.9), Inches(0.40))
    p2 = tb2.text_frame.paragraphs[0]
    p2.alignment = PP_ALIGN.CENTER
    r2 = p2.add_run()
    r2.text = "Netaji Subhas University of Technology (NSUT), Delhi   |   [Month Year]"
    set_font(r2, size=14, color=GREY)

    add_table(slide, 4.70, 4.60, 3.94, 1.10, ["Roll No.", "Name"], TEAM, header_size=11, body_size=11)

    tb3 = slide.shapes.add_textbox(Inches(1.6), Inches(6.83), Inches(10.1), Inches(0.60))
    tf3 = tb3.text_frame
    p3 = tf3.paragraphs[0]
    p3.alignment = PP_ALIGN.CENTER
    r3 = p3.add_run()
    r3.text = "Mid Term Review  |  B.Tech Final Year Project"
    set_font(r3, size=12, bold=True, color=BLACK)
    p4 = tf3.add_paragraph()
    p4.alignment = PP_ALIGN.CENTER
    r4 = p4.add_run()
    r4.text = "Submitted to: Prof. M. P. S. Bhatia"
    set_font(r4, size=11, color=GREY)


def add_contents_slide(prs, n):
    slide = content_slide(prs, n, "Contents")
    topics = [
        "1. Introduction",
        "2. Problem Statement (with a motivating story)",
        "3. Literature Review",
        "4. Methodology — Digital Twin",
        "5. Methodology — MDAgents",
        "6. Architecture",
        "7. Results (Demo)",
        "8. Future Scope",
        "9. References",
    ]
    add_panel(slide, 0.8, 1.45, 7.2, 5.0, topics, size=16, fill=WHITE, bullet=False)

    add_chip(slide, 8.30, 1.50, 4.50, 0.30, "Project Snapshot")
    add_panel(slide, 8.30, 1.80, 4.50, 2.55,
              ["Domain: AI systems research, healthcare as test domain",
               "Backbone: MDAgents (NeurIPS 2024), reproduced from scratch on Groq/Gemini",
               "Digital Twin: DT-GPT-grounded, fully prompting-based (no fine-tuning)",
               "Status: Router + consensus done; digital twin done; speech interface planned"],
              size=11)

    add_chip(slide, 8.30, 4.55, 4.50, 0.30, "Slide Map")
    add_panel(slide, 8.30, 4.85, 4.50, 1.75,
              ["Slides 3–4: Background & motivation",
               "Slide 5: Literature review",
               "Slides 6–7: Methodology",
               "Slide 8: Architecture",
               "Slide 9: Results",
               "Slides 10–11: Future scope & references"],
              size=11)


def add_introduction_slide(prs, n):
    slide = content_slide(prs, n, "Introduction")
    add_panel(slide, 0.35, 0.90, 7.6, 4.35,
              ["Healthcare AI assistants today are single-model chatbots: one LLM, one prompt, "
               "one answer — no memory of an evolving patient, no second opinion, no stated confidence.",
               "This project is an AI-systems research project that uses clinical decision support "
               "as its test domain, not a new clinical algorithm.",
               "Core contribution: an adaptive multi-agent router (MDAgents backbone) + a lightweight "
               "LLM-orchestrated patient digital twin (DT-GPT-grounded) + structured explainability "
               "and calibrated confidence.",
               "A speech-enabled interface is part of the original proposal (Phase I) and is planned, "
               "not yet built — discussed under Future Scope."],
              size=12.5)

    add_chip(slide, 0.35, 5.45, 7.6, 0.30, "Research Question")
    add_panel(slide, 0.35, 5.75, 7.6, 1.30,
              "Does adaptive multi-specialist routing, combined with a simulated patient digital "
              "twin, produce more accurate, explainable, and better-calibrated recommendations "
              "than a single monolithic LLM?",
              size=12, bullet=False)

    labels = [
        "Patient — Speech / Text Input",
        "ASR + Clinical NLP Extraction (planned)",
        "Patient Digital Twin (simulated state)",
        "Adaptive Multi-Agent Router",
        "Specialist Agents + Consensus Engine",
        "Explainable Recommendation\n(Confidence + Evidence)",
    ]
    add_flow_vertical(slide, 8.55, 0.95, 4.30, 0.60, 0.14, labels, highlight_last=True)
    add_caption(slide, 8.55, 6.55, 4.30, "Figure 1: Target End-to-End Architecture")


def add_problem_statement_slide(prs, n):
    slide = content_slide(prs, n, "Problem Statement")
    add_chip(slide, 0.35, 0.90, 6.20, 0.30, "The Story")
    add_panel(slide, 0.35, 1.20, 6.20, 2.55,
              "An elderly patient messages a health chatbot describing worsening confusion and fever "
              "after surgery. The chatbot gives one confident-sounding answer, with no indication that "
              "a specialist should weigh in, no evidence cited, and no signal that it might be wrong. "
              "By the time a human notices something is off, hours have passed. The system never "
              "flagged its own uncertainty — because it never measured any.",
              size=12, bullet=False)

    add_table(slide, 6.75, 0.90, 6.20, 2.85,
              ["Problem", "Why It Matters"],
              [["Static records", "EHRs store history but cannot simulate a future state or compare interventions"],
               ["Monolithic reasoning", "One LLM cannot represent specialist disagreement or know when a second opinion is needed"],
               ["No accessible input channel", "Text-only interfaces exclude elderly, low-literacy, rural multilingual users"],
               ["Overconfident, opaque output", "Answers with no reasoning trail, no evidence, no real confidence signal"]],
              header_size=11.5, body_size=10.5)

    add_chip(slide, 0.35, 4.00, 12.60, 0.30, "The Gap")
    add_panel(slide, 0.35, 4.30, 12.60, 0.95,
              "This project addresses the gap between AI chatbots and AI systems: architectures that "
              "route, simulate, reconcile, and explain — not just complete a prompt.",
              size=13, bullet=False)


def add_literature_review_slide(prs, n):
    slide = content_slide(prs, n, "Literature Review")
    add_table(slide, 0.35, 0.90, 12.60, 3.10,
              ["Paper", "Core Idea", "Role in This Project"],
              [["MDAgents (Kim et al., NeurIPS 2024)",
                "Adaptive complexity routing + multi-agent debate + moderator; up to 11.8% improvement over prior baselines",
                "Architectural backbone — fully reproduced from scratch on Groq/Gemini"],
               ["DT-GPT (Makarov et al., npj Digital Medicine 2025)",
                "Fine-tuned LLM forecasts patient trajectories from serialized EHR text; SOTA vs 14 baselines",
                "Methodological basis for forecast_trajectory() and explain_prediction()"],
               ["TwinWeaver (Makarov et al., 2026 preprint)",
                "Pan-cancer foundation model; landmark event forecasting (occurred/not-occurred/censored)",
                "Related work — needs proprietary data + fine-tuning infra, not implemented"],
               ["RHealthTwin (Ferdousi & Hossain, IEEE JBHI 2025)",
                "Responsible Prompt Engine — WHO-aligned governance for LLM health assistants",
                "Future work — explainability/governance layer, no fine-tuning needed"]],
              header_size=11.5, body_size=10)

    add_chip(slide, 0.35, 4.20, 12.60, 0.30, "Research Gaps This Project Targets")
    add_panel(slide, 0.35, 4.50, 12.60, 1.80,
              ["Existing multi-agent medical LLMs (MDAgents) don't simulate an evolving patient state",
               "Existing digital-twin forecasting work (DT-GPT, TwinWeaver) needs fine-tuning + proprietary data most student projects can't access",
               "Existing responsible-AI prompt frameworks (RHealthTwin) aren't integrated with a multi-agent reasoning backbone",
               "This project integrates all three ideas — routing, simulation, and explainability — into one system"],
              size=11.5)


def add_methodology_digital_twin_slide(prs, n):
    slide = content_slide(prs, n, "Methodology — Digital Twin")
    labels = [
        "PatientState\n(structured object)",
        "render_state_as_context()\n(serialize to text)",
        "LLM Functions\n(risk / forecast / explain / simulate / rank)",
        "Structured Output\n(risk + confidence, forecast, ranking)",
    ]
    add_flow_vertical(slide, 0.35, 0.95, 4.30, 0.85, 0.16, labels, highlight_last=True)
    add_caption(slide, 0.35, 4.55, 4.30, "Figure 2: Digital Twin Data Flow")

    add_table(slide, 4.95, 0.95, 7.95, 3.35,
              ["Function", "What It Does", "Grounded In"],
              [["assess_risk()", "Risk level (A–D) + agreement-based confidence", "consensus_confidence() — shared with MDAgents"],
               ["forecast_trajectory()", "Multi-sample, averaged numeric forecast", "DT-GPT (sample & average trajectories)"],
               ["explain_prediction()", "Plain-language rationale for a prediction", "DT-GPT's interpretability chatbot"],
               ["simulate_intervention()", "Projects a what-if future state (copy, not mutate)", "—"],
               ["rank_interventions()", "Compares projected outcomes side-by-side, one call", "Replaces earlier per-intervention MDAgents design"]],
              header_size=11, body_size=10)

    add_chip(slide, 0.35, 4.95, 12.55, 0.30, "Design Principle")
    add_panel(slide, 0.35, 5.25, 12.55, 0.85,
              "No trained models anywhere — every capability is a prompt against a general-purpose "
              "LLM (Groq/Gemini). The 'twin' is the persistent PatientState object; the LLM is the "
              "reasoning engine re-invoked on its latest text snapshot.",
              size=12, bullet=False)


def add_methodology_mdagents_slide(prs, n):
    slide = content_slide(prs, n, "Methodology — MDAgents")
    add_chip(slide, 0.35, 0.90, 12.60, 0.30, "One Question is Routed to a Matching Depth of Collaboration")

    y = 1.35
    box_w, h = 2.6, 0.55
    q = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.35), Inches(y + 0.5), Inches(box_w), Inches(h))
    q.fill.solid(); q.fill.fore_color.rgb = LIGHT_BLUE; q.line.color.rgb = LIGHT_BLUE; q.shadow.inherit = False
    p = q.text_frame.paragraphs[0]; p.alignment = PP_ALIGN.CENTER
    r = p.add_run(); r.text = "Question +\nComplexity Check"; set_font(r, size=10.5, bold=True)
    q.text_frame.vertical_anchor = MSO_ANCHOR.MIDDLE

    branches = [
        ("Basic", "Single agent\nanswers now", 1.55),
        ("Intermediate", "~5 experts\ndebate & vote", 2.30),
        ("Advanced", "3 teams work\nin sequence", 3.05),
    ]
    for label, sub, by in branches:
        arrow = slide.shapes.add_shape(MSO_SHAPE.RIGHT_ARROW, Inches(3.15), Inches(by + 0.05), Inches(0.35), Inches(0.16))
        arrow.fill.solid(); arrow.fill.fore_color.rgb = ACCENT; arrow.line.fill.background(); arrow.shadow.inherit = False
        b = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(3.65), Inches(by), Inches(2.6), Inches(0.55))
        b.fill.solid(); b.fill.fore_color.rgb = LIGHT_BLUE; b.line.color.rgb = LIGHT_BLUE; b.shadow.inherit = False
        tf = b.text_frame; tf.vertical_anchor = MSO_ANCHOR.MIDDLE
        p = tf.paragraphs[0]; p.alignment = PP_ALIGN.CENTER
        r = p.add_run(); r.text = f"{label}\n{sub}"; set_font(r, size=10, bold=True)

    for by in [1.55 + 0.05, 2.30 + 0.05, 3.05 + 0.05]:
        arrow = slide.shapes.add_shape(MSO_SHAPE.RIGHT_ARROW, Inches(6.35), Inches(by), Inches(0.35), Inches(0.16))
        arrow.fill.solid(); arrow.fill.fore_color.rgb = ACCENT; arrow.line.fill.background(); arrow.shadow.inherit = False

    fd = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(6.85), Inches(2.05), Inches(2.4), Inches(0.80))
    fd.fill.solid(); fd.fill.fore_color.rgb = ACCENT; fd.line.color.rgb = ACCENT; fd.shadow.inherit = False
    tf = fd.text_frame; tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    p = tf.paragraphs[0]; p.alignment = PP_ALIGN.CENTER
    r = p.add_run(); r.text = "Final Decision\nreviews all opinions"; set_font(r, size=10.5, bold=True, color=WHITE)

    arrow2 = slide.shapes.add_shape(MSO_SHAPE.DOWN_ARROW, Inches(7.9), Inches(2.90), Inches(0.18), Inches(0.20))
    arrow2.fill.solid(); arrow2.fill.fore_color.rgb = ACCENT; arrow2.line.fill.background(); arrow2.shadow.inherit = False

    conf = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(6.85), Inches(3.15), Inches(2.4), Inches(0.65))
    conf.fill.solid(); conf.fill.fore_color.rgb = ACCENT; conf.line.color.rgb = ACCENT; conf.shadow.inherit = False
    tf = conf.text_frame; tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    p = tf.paragraphs[0]; p.alignment = PP_ALIGN.CENTER
    r = p.add_run(); r.text = "Confidence Score\n+ Explanation"; set_font(r, size=10.5, bold=True, color=WHITE)

    add_caption(slide, 0.35, 4.00, 8.9, "Figure 3: Adaptive Complexity Routing")

    add_table(slide, 0.35, 4.35, 12.55, 2.55,
              ["Path", "Recruitment", "Debate Mechanism", "Confidence Source"],
              [["Basic", "1 generalist agent", "None", "Temperature ensemble (if enabled)"],
               ["Intermediate", "Recruiter invents ~5 experts per question", "Up to 5 rounds × 5 turns + moderator feedback; early stop on consensus", "Agreement across final-round opinions"],
               ["Advanced", "3 MDTs incl. Initial Assessment Team (IAT) + Final Review & Decision Team (FRDT)", "Sequential — each team sees prior teams' reports", "Agreement across team reports"]],
              header_size=11, body_size=10)


def add_architecture_slide(prs, n):
    slide = content_slide(prs, n, "Architecture")
    add_chip(slide, 0.35, 0.90, 12.60, 0.30, "How the Two Systems Are Wired Together")

    labels = ["PatientState\n(Digital Twin)", "render_state_as_context()\n(text)", "Shared: Agent class +\nconsensus_confidence()", "MDAgents Pipeline\n(complexity → recruit → debate)"]
    add_flow_horizontal(slide, 0.35, 1.40, 3.05, 0.85, 0.20, labels, highlight_last=True)

    add_panel(slide, 0.35, 2.55, 12.60, 0.70,
              "Integration seam: the digital twin's rendered state uses the exact text format MDAgents' "
              "process_*_query() functions expect — proven end-to-end by an earlier design that routed "
              "simulated states through full MDAgents recruitment and debate.",
              size=11.5, bullet=False)

    add_table(slide, 0.35, 3.45, 6.10, 3.35,
              ["Layer", "Component"],
              [["Inference backends", "Groq API (gpt-oss-20b/120b, qwen3.8-27b); Gemini (gemini-2.5-flash) for multimodal + fallback"],
               ["Multi-agent router", "Complexity classifier, recruiter, debate loop, moderator (utils.py)"],
               ["Digital twin", "PatientState, risk/forecast/explain/rank functions (digital_twin.py)"],
               ["Evidence layer", "Lightweight RAG — PubMed E-utilities + Wikipedia, live at query time"],
               ["Interfaces", "Two Streamlit apps: MDAgents case demo + digital twin dashboard"]],
              header_size=11, body_size=10)

    add_chip(slide, 6.75, 3.45, 6.20, 0.30, "Why No GPU / Training Needed")
    add_panel(slide, 6.75, 3.80, 6.20, 3.00,
              ["Every capability is a prompt against a hosted LLM — no fine-tuning, no local model weights",
               "Consistent with the project's “specialization through prompting, not training” design",
               "Trade-off, stated honestly: zero-shot prompting underperforms DT-GPT's own fine-tuned "
               "benchmark accuracy — an explicit, acknowledged limitation, not a hidden gap"],
              size=11.5)


def add_results_slide(prs, n):
    slide = content_slide(prs, n, "Results (Demo)")
    add_placeholder_image_box(slide, 0.35, 0.95, 4.90, 2.94)
    add_caption(slide, 0.35, 3.92, 4.90, "Figure 4: MDAgents case-walkthrough demo")

    add_placeholder_image_box(slide, 5.40, 0.95, 4.90, 2.94)
    add_caption(slide, 5.40, 3.92, 4.90, "Figure 5: Digital twin dashboard demo")

    add_table(slide, 10.50, 0.95, 2.50, 3.10,
              ["Metric", "Value"],
              [["Risk assessment", "High, 100% agreement"],
               ["Fever forecast", "38.8→38.2→37.8°C"],
               ["Intervention rank", "Antibiotics > Monitor"],
               ["Bugs found & fixed", "3"]],
              header_size=10.5, body_size=9.5)

    add_chip(slide, 0.35, 4.15, 6.55, 0.30, "Observations")
    add_panel(slide, 0.35, 4.45, 6.55, 2.35,
              ["Adaptive routing correctly escalated a brain-lesion oncology case to the intermediate (5-expert) path",
               "Digital twin's forecasted fever trend and intervention ranking were both clinically coherent on live model output",
               "Confidence scores now correctly reflect real agreement, not placeholder values"],
              size=11)

    add_chip(slide, 7.10, 4.15, 5.85, 0.30, "Bugs Found & Fixed During Testing")
    add_panel(slide, 7.10, 4.45, 5.85, 2.35,
              ["Answer-extraction bug — regex picked a distractor letter instead of the stated answer",
               "Self-debate bug — a lone recruited expert was made to message itself",
               "Confidence-overwrite bug — live debate text was overwriting answer-bearing opinions"],
              size=11)


def add_future_scope_slide(prs, n):
    slide = content_slide(prs, n, "Future Scope")
    add_chip(slide, 0.35, 0.90, 4.10, 0.30, "Completed So Far")
    add_panel(slide, 0.35, 1.20, 4.10, 3.65,
              ["MDAgents backbone reproduced end-to-end on Groq/Gemini",
               "3 real pipeline bugs found and fixed via live testing",
               "RAG evidence layer (PubMed + Wikipedia)",
               "Calibrated, agreement-based confidence scoring",
               "Digital twin module (state, risk, forecast, explain, rank)",
               "Two working Streamlit demo applications"], size=11)

    add_chip(slide, 4.60, 0.90, 4.10, 0.30, "Remaining Work")
    add_panel(slide, 4.60, 1.20, 4.10, 3.65,
              ["Speech-in / speech-out interface (Phase I of proposal)",
               "Full calibration benchmark across all 7 datasets",
               "Real fine-tuning of the digital twin (needs MIMIC-IV access)",
               "Responsible Prompt Engine governance layer (RHealthTwin-inspired)",
               "Structured landmark-event forecasting (TwinWeaver-inspired)"], size=11)

    add_chip(slide, 8.85, 0.90, 4.05, 0.30, "Expected Outputs")
    add_panel(slide, 8.85, 1.20, 4.05, 3.65,
              ["Working ASR → structured-symptom → spoken-response pipeline",
               "Quantitative multi-agent vs. single-LLM comparison",
               "Completed ECE / reliability-diagram calibration report",
               "Open-source reference implementation"], size=11)

    add_chip(slide, 0.35, 5.00, 12.55, 0.30, "Important Limitations")
    add_panel(slide, 0.35, 5.30, 12.55, 1.55,
              ["Zero-shot vs. fine-tuned gap: DT-GPT's own results show fine-tuning clearly beats prompting-only forecasting",
               "Simulated data only — no real patient data or EHR integration yet",
               "Calibration tooling built but not yet run at full scale (paused on Groq daily quota limits)",
               "SymCat benchmark dataset only exposes ~50 of the paper's 801 conditions in parseable form"],
              size=11)


def add_references_slide(prs, n):
    slide = content_slide(prs, n, "References")
    refs = [
        "Kim, Y., Park, C., Jeong, H., et al. (2024). MDAgents: An Adaptive Collaboration of LLMs "
        "for Medical Decision-Making. NeurIPS 2024.",
        "Makarov, N., Bordukova, M., Quengdaeng, P., et al. (2025). Large language models forecast "
        "patient health trajectories enabling digital twins. npj Digital Medicine, 8(1), 588.",
        "Makarov, N., Bordukova, M., Voith von Voithenberg, L., et al. (2026). TwinWeaver: An "
        "LLM-Based Foundation Model Framework for Pan-Cancer Digital Twins. arXiv:2601.20906.",
        "Ferdousi, R., & Hossain, M. A. (2025). RHealthTwin: Towards Responsible and Multimodal "
        "Digital Twins for Personalized Well-being. IEEE JBHI.",
        "B.Tech Final Year Project Proposal — “Adaptive Multi-Agent Digital Twin Framework for "
        "Speech-Enabled Explainable Clinical Decision Support,” submitted to Prof. M. P. S. Bhatia.",
    ]
    add_panel(slide, 0.50, 1.00, 12.30, 5.80, refs, size=13, fill=WHITE, bullet=True)


def add_thankyou_slide(prs):
    slide = new_slide(prs)
    logo = slide.shapes.add_shape(MSO_SHAPE.OVAL, Inches(5.99), Inches(0.32), Inches(1.36), Inches(1.36))
    logo.fill.solid(); logo.fill.fore_color.rgb = PALE; logo.line.color.rgb = LIGHT_BLUE; logo.shadow.inherit = False
    tf = logo.text_frame; tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    p = tf.paragraphs[0]; p.alignment = PP_ALIGN.CENTER
    r = p.add_run(); r.text = "NSUT\nLOGO"; set_font(r, size=10, color=GREY)

    tb = slide.shapes.add_textbox(Inches(1.2), Inches(1.75), Inches(10.93), Inches(1.2))
    p = tb.text_frame.paragraphs[0]; p.alignment = PP_ALIGN.CENTER
    r = p.add_run(); r.text = "Thank You."
    set_font(r, size=40, bold=False, color=BLACK)

    add_table(slide, 4.70, 3.95, 3.94, 1.10, ["Roll No.", "Name"], TEAM, header_size=11, body_size=11)

    tb3 = slide.shapes.add_textbox(Inches(1.6), Inches(6.83), Inches(10.1), Inches(0.60))
    p3 = tb3.text_frame.paragraphs[0]; p3.alignment = PP_ALIGN.CENTER
    r3 = p3.add_run(); r3.text = "Mid Term Review  |  B.Tech Final Year Project"
    set_font(r3, size=12, bold=True, color=BLACK)


def build(path):
    prs = Presentation()
    prs.slide_width = SLIDE_W
    prs.slide_height = SLIDE_H

    add_title_slide(prs)
    add_contents_slide(prs, 2)
    add_introduction_slide(prs, 3)
    add_problem_statement_slide(prs, 4)
    add_literature_review_slide(prs, 5)
    add_methodology_digital_twin_slide(prs, 6)
    add_methodology_mdagents_slide(prs, 7)
    add_architecture_slide(prs, 8)
    add_results_slide(prs, 9)
    add_future_scope_slide(prs, 10)
    add_references_slide(prs, 11)
    add_thankyou_slide(prs)

    prs.save(path)


if __name__ == "__main__":
    build("BTP_Midterm_Presentation_v2.pptx")
    print("Generated BTP_Midterm_Presentation_v2.pptx")
