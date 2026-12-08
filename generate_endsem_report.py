"""
Generates the end-semester B.Tech project report (PDF) in the section order
required by the department guidelines:

  Front page, Table of contents, Abstract, Introduction (Motivation,
  Objective), Literature survey (Problem statement), Objective and
  Methodology, Simulation platform and requirements (Results and
  discussion), Conclusion, References.

Styles are shared with the midterm report (generate_final_report.py).
Figures come from report_figures.py and screenshots of the running app
(report_assets/). Every number in the Results section is taken from the
result files in output/ or from logged runs; nothing is estimated.

  python report_figures.py
  python generate_endsem_report.py
"""
import os

from PIL import Image as PILImage
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import (Frame, Image, KeepTogether, PageBreak, PageTemplate, Paragraph,
                                Spacer, Table, TableStyle)
from reportlab.platypus.tableofcontents import TableOfContents

from reportlab.platypus import ListFlowable, ListItem
from generate_final_report import (GREY_TXT, NAVY, DocTemplate, body, esc, h1, h2,
                                   italic_bold, make_table, styles)


def bullets(items):
    return ListFlowable([ListItem(Paragraph(t, styles['MyBullet']), leftIndent=16) for t in items],
                        bulletType='bullet', bulletFontName='Times-Roman', bulletFontSize=9)


def numbered(items):
    return ListFlowable([ListItem(Paragraph(t, styles['MyBullet'])) for t in items],
                        bulletType='1', start=1, bulletFontName='Times-Roman',
                        bulletFontSize=11, bulletFormat='%s.')

ASSETS = "report_assets"
OUT = "BTP_EndSem_Report.pdf"
TITLE = ("Adaptive Multi-Agent Digital Twin Framework for Speech-Enabled "
         "Explainable Clinical Decision Support")
SUPERVISOR = "Prof. M. P. S. Bhatia"
TEAM = [["Name", "Roll No."], ["Swati Mittal", "2023UCS1637"], ["Siya Agarwal", "2023UCS1723"],
        ["Dakshbir Singh Kapoor", "2023UCS1714"]]
DEPARTMENT = "Computer Science Department"
YEAR = "Academic Year 2026-2027"

for _name in ("H1", "H2", "RptItalicBold"):
    styles[_name].keepWithNext = 1
styles.add(ParagraphStyle(name="Caption", fontName="Times-Italic", fontSize=9.6,
                          textColor=GREY_TXT, alignment=TA_CENTER, spaceBefore=3, spaceAfter=12))
styles.add(ParagraphStyle(name="AbstractBody", parent=styles["Body"], fontSize=11.2, leading=16.5))
PAGE_W = A4[0] - 2 * inch
_fig = [0]


def figure(name, caption, width=PAGE_W, max_height=7.4 * inch):
    path = os.path.join(ASSETS, name)
    w, h = PILImage.open(path).size
    width = min(width, PAGE_W)
    height = width * h / w
    if height > max_height:
        width, height = max_height * w / h, max_height
    _fig[0] += 1
    img = Image(path, width=width, height=height)
    img.hAlign = "CENTER"
    return KeepTogether([img, Paragraph(f"Figure {_fig[0]}: {esc(caption)}", styles["Caption"])])


def table(data, widths, caption=None, small=True):
    t = make_table([[Paragraph(str(c), styles["MyBullet"] if False else ParagraphStyle(
        "cell", fontName="Times-Bold" if i == 0 else "Times-Roman", fontSize=9.4, leading=12))
        for c in row] for i, row in enumerate(data)], widths, small=small)
    t.hAlign = "CENTER"
    parts = [t]
    if caption:
        parts.append(Paragraph(esc(caption), styles["Caption"]))
    return KeepTogether(parts)


def front_page(story):
    story.append(Spacer(1, 0.15 * inch))
    story.append(Paragraph("<u>Project Report</u>", styles["RptTitle"]))
    story.append(Spacer(1, 0.1 * inch))
    story.append(Paragraph(esc(TITLE), styles["RptProjectTitle"]))
    story.append(Paragraph("B.Tech Project-I: End-Semester Evaluation", styles["RptCenter"]))
    story.append(Spacer(1, 0.3 * inch))
    story.append(Paragraph("<u>Under the Supervision of</u>", styles["RptLabel"]))
    story.append(Paragraph(SUPERVISOR, styles["RptCenter"]))
    story.append(Spacer(1, 0.3 * inch))
    story.append(Paragraph("<b>Submitted by</b>", styles["RptLabel"]))
    team = make_table(TEAM, [2.6 * inch, 2.0 * inch])
    team.hAlign = "CENTER"
    story.append(team)
    story.append(Spacer(1, 0.45 * inch))
    logo = Image(os.path.join(ASSETS, "nsut_logo.png"), width=1.7 * inch, height=1.7 * inch)
    logo.hAlign = "CENTER"
    story.append(logo)
    story.append(Spacer(1, 0.35 * inch))
    story.append(Paragraph(f"<b>{DEPARTMENT}</b>", styles["RptCenter"]))
    story.append(Paragraph("Netaji Subhas University of Technology (NSUT), New Delhi", styles["RptCenter"]))
    story.append(Paragraph(YEAR, styles["RptCenter"]))
    story.append(Spacer(1, 0.55 * inch))
    sig = Table([["______________________________"], ["Signature of Supervisor"], [SUPERVISOR]],
                colWidths=[3 * inch])
    sig.hAlign = "RIGHT"
    sig.setStyle(TableStyle([("FONTNAME", (0, 0), (-1, -1), "Times-Roman"),
                             ("FONTSIZE", (0, 0), (-1, -1), 10.5),
                             ("ALIGN", (0, 0), (-1, -1), "CENTER")]))
    story.append(sig)
    story.append(PageBreak())


def build():
    doc = DocTemplate(OUT, pagesize=A4, leftMargin=1 * inch, rightMargin=1 * inch,
                      topMargin=0.85 * inch, bottomMargin=0.85 * inch,
                      title=TITLE, author="Swati, Siya, Dakshbir")

    def footer(canvas, doc_):
        if doc_.page == 1:
            return
        canvas.saveState()
        canvas.setFont("Times-Roman", 9)
        canvas.setFillColor(GREY_TXT)
        canvas.drawCentredString(A4[0] / 2, 0.5 * inch, str(doc_.page))
        canvas.setStrokeColor(colors.HexColor("#C9D6DE"))
        canvas.line(inch, A4[1] - 0.6 * inch, A4[0] - inch, A4[1] - 0.6 * inch)
        canvas.drawString(inch, A4[1] - 0.55 * inch, "Speech-Enabled Explainable Clinical Decision Support")
        canvas.drawRightString(A4[0] - inch, A4[1] - 0.55 * inch, "B.Tech Project-I, NSUT")
        canvas.restoreState()

    frame = Frame(doc.leftMargin, doc.bottomMargin, doc.width, doc.height, id="normal")
    doc.addPageTemplates([PageTemplate(id="Normal", frames=[frame], onPage=footer)])
    s = []
    front_page(s)

    toc = TableOfContents()
    toc.levelStyles = [styles["TOCHeading1"], styles["TOCHeading2"]]
    s.append(Paragraph("Table of Contents", styles["RptTitle"]))
    s.append(Spacer(1, 0.1 * inch))
    s.append(toc)
    s.append(PageBreak())

    # ------------------------------------------------------------ Abstract
    s.append(h1("Abstract"))
    s.append(Paragraph(
        "Most healthcare AI assistants are single-model chatbots: one large language model (LLM) "
        "answers every question, keeps no memory of the patient, cannot bring in a second opinion "
        "and gives no indication of how reliable its answer is. This project builds and evaluates an "
        "alternative architecture for clinical decision support. A patient describes the problem by "
        "voice in English or Hindi; speech is transcribed with Whisper, and the clinically relevant "
        "facts (age, symptoms, conditions, medicines, allergies, readings and denied symptoms) are "
        "extracted into a structured record that the patient confirms before it is used. The record "
        "is stored in a lightweight patient digital twin that accumulates dated visits. An adaptive "
        "router scores the relevance of thirteen specialist agents, starts with a General Physician "
        "and the most relevant specialist, and adds specialists only while their weighted consensus "
        "remains weak. A consensus engine weights each opinion by relevance and self-reported "
        "confidence, reports dissent explicitly, never lets a single emergency opinion be outvoted, "
        "and flags uncertain cases for human review. The answer is returned with the likely "
        "condition, plain-language advice, cited literature and specialist attribution, and is read "
        "back aloud.", styles["AbstractBody"]))
    s.append(Paragraph(
        "On 65 MedQA licensing-exam questions the router answered 91% correctly (95% interval "
        "81-96%) using 4.6 model calls and about 4,000 tokens per question, stopping after two "
        "specialists for 59 of the 65 questions. Its confidence was well calibrated (expected "
        "calibration error 0.03), and its few lower-confidence answers were much less often correct. "
        "In a two-question pilot it used roughly a quarter of the tokens of the original MDAgents "
        "pipeline. A complete comparison against single-model baselines on the full question sets, "
        "and evaluation of speech recognition on real voices, are in progress and are reported "
        "honestly as open work.", styles["AbstractBody"]))
    s.append(Paragraph("<b>Keywords:</b> multi-agent LLM systems, adaptive routing, clinical decision "
                       "support, speech interface, digital twin, uncertainty calibration, explainable AI.",
                       styles["Body"]))
    s.append(PageBreak())

    # -------------------------------------------------------- 1 Introduction
    s.append(h1("1. Introduction"))
    s.append(body(
        "Clinical decision support is a demanding test for AI systems. A useful assistant must "
        "understand a patient who may not be able to type, remember what it was told before, involve "
        "the right expertise for the complaint, reconcile disagreement between experts, explain its "
        "reasoning with evidence and, above all, signal when it is unsure. This project treats "
        "healthcare as the evaluation domain for an AI-systems question: can an adaptive team of "
        "specialist LLM agents, with a speech-first interface and an explicit uncertainty signal, "
        "do better than a single monolithic model at comparable cost?"))
    s.append(body(
        "At the mid-term stage the project had reproduced the MDAgents multi-agent framework [1] on "
        "the Groq and Gemini APIs, added retrieval of PubMed and Wikipedia evidence, agreement-based "
        "confidence and a prompting-based patient digital twin inspired by DT-GPT [2]. Since then the "
        "remaining parts of the proposal have been built: a speech-in/speech-out interface in English "
        "and Hindi, clinical information extraction with patient confirmation, a fixed registry of "
        "specialist agents, an adaptive router with uncertainty-based escalation, a weighted consensus "
        "engine, open-ended recommendations for spoken complaints, an end-to-end web application, and "
        "an evaluation framework that records cost, accuracy and calibration for every approach."))
    s.append(h2("1.1 Motivation"))
    s.append(bullets([
        "<b>Monolithic reasoning.</b> A single LLM cannot represent specialist disagreement or decide "
        "when a second opinion is needed. Consulting every specialist on every case, as large "
        "multi-agent systems do, is expensive; the number consulted should depend on the case.",
        "<b>Inaccessible input.</b> Text-only interfaces exclude elderly, visually impaired, "
        "low-literacy and rural multilingual users. In India, a Hindi voice interface reaches far "
        "more people than an English chat box.",
        "<b>Lost context.</b> Chatbots forget earlier visits. A patient on warfarin who reports a "
        "toothache needs different advice from one who is not; that history must reach every "
        "specialist.",
        "<b>Overconfidence.</b> Most systems present every answer as certain. A clinical assistant "
        "must say when it is unsure, and that statement must be checked against real accuracy rather "
        "than be a cosmetic number.",
    ]))
    s.append(h2("1.2 Objective"))
    s.append(body("The objectives committed in the project proposal are:"))
    s.append(numbered([
        "Build a speech-to-structured-data pipeline (speech recognition and clinical extraction) and a "
        "single-LLM baseline for comparison (Phase I).",
        "Design an adaptive multi-agent router that selects which specialists to invoke and when to "
        "stop, based on the symptom pattern and model uncertainty, with General Physician, "
        "Cardiology, Endocrinology and Pharmacy agents and a consensus engine (Phase II).",
        "Add a simulated-data patient digital twin, evidence-linked explanations with calibrated "
        "confidence, speech output, and an end-to-end evaluation (Phase III).",
        "Evaluate the multi-agent architecture against single-LLM baselines on accuracy, cost, "
        "routing accuracy and calibration.",
    ]))

    # ------------------------------------------------------- 2 Literature
    s.append(h1("2. Literature Survey"))
    s.append(body("The work draws on five lines of research: multi-agent medical reasoning, "
                  "LLM-based digital twins, responsible health AI, speech recognition, and "
                  "uncertainty estimation for LLMs."))
    s.append(h2("2.1 MDAgents: adaptive collaboration of LLMs"))
    s.append(body(
        "Kim et al. [1] (NeurIPS 2024) classify each medical question as basic, intermediate or "
        "advanced and route it to a single agent, a panel of recruited experts, or several "
        "multidisciplinary teams, followed by moderated debate and a final decision. They report up "
        "to 11.8% improvement over earlier multi-agent baselines on ten medical benchmarks. "
        "<b>Limitation for our work:</b> the expert roles are invented afresh for every question, so "
        "routing cannot be measured against a ground truth; collaboration depth is fixed once at the "
        "start; and the system gives no calibrated confidence. <b>Role:</b> our baseline "
        "architecture and the starting point of the router."))
    s.append(h2("2.2 DT-GPT and TwinWeaver: LLM-based patient digital twins"))
    s.append(body(
        "Makarov et al. [2] fine-tune a biomedical LLM on text-serialised health records to forecast "
        "patient trajectories, averaging several sampled forecasts; TwinWeaver [3] extends this to a "
        "pan-cancer foundation model trained on 93,054 patients. <b>Limitation for our work:</b> both "
        "depend on credentialed or proprietary clinical data and fine-tuning infrastructure. "
        "<b>Role:</b> the methodological basis for our prompting-based digital twin, which serialises "
        "the patient state to text and samples repeatedly."))
    s.append(h2("2.3 RHealthTwin: responsible health digital twins"))
    s.append(body(
        "Ferdousi and Hossain [4] propose a prompt engine that structures user queries and governs "
        "responses according to WHO AI-ethics principles. <b>Role:</b> it informs our safety rules: "
        "the patient confirms extracted facts before use, uncertain answers are flagged for a doctor, "
        "and emergencies are never outvoted."))
    s.append(h2("2.4 Speech recognition"))
    s.append(body(
        "Whisper [5] is trained on 680,000 hours of weakly supervised multilingual audio and "
        "transcribes Hindi and English without task-specific training, making it suitable for an "
        "accessibility layer. <b>Limitation for our work:</b> medical vocabulary, in particular drug "
        "names, is rare in its training data and can be misheard, which matters when a misheard "
        "anticoagulant changes the advice."))
    s.append(h2("2.5 Self-consistency and calibration"))
    s.append(body(
        "Self-consistency [6] samples several answers from one model and takes the majority; it is "
        "the natural same-cost baseline for any multi-agent method. Guo et al. [7] show that modern "
        "neural networks are often over-confident and introduce expected calibration error (ECE) and "
        "post-hoc recalibration in the spirit of Platt scaling [8]. The benchmarks used are MedQA [9], "
        "drawn from US medical licensing exams, and PubMedQA [10], which asks yes/no/maybe research "
        "questions about PubMed abstracts."))
    s.append(h2("2.6 Problem statement"))
    s.append(body(
        "The literature offers multi-agent medical reasoning, LLM digital twins and speech "
        "recognition separately, but no reviewed system combines them into one pipeline in which a "
        "spoken complaint becomes a confirmed patient record, an adaptive team of specialists is "
        "assembled only as large as the case requires, and the answer carries calibrated confidence "
        "and cited evidence."))
    s.append(Paragraph(
        "<b>Formal problem.</b> Given a patient utterance <i>u</i> and an earlier patient state "
        "<i>S</i>, produce a confirmed state <i>S'</i>; then, from a pool of specialists "
        "<i>A<sub>1</sub>...A<sub>n</sub></i>, choose a subset to consult, sequentially and as small "
        "as possible, and return a decision <i>D</i> (urgency, likely condition, advice) with a "
        "confidence <i>C</i> such that <i>C</i> tracks the probability that <i>D</i> is correct, "
        "while keeping inference cost comparable to a single-model baseline.", styles["Body"]))

    # ---------------------------------------------------- 3 Methodology
    s.append(h1("3. Objective and Methodology"))
    s.append(body(
        "Figure 1 shows the complete pipeline. Each stage is a separate Python module with offline "
        "unit tests; the stages are joined in <i>pipeline.py</i> (command line) and <i>app.py</i> "
        "(web application)."))
    s.append(figure("fig_architecture.png", "System architecture. Highlighted stages form the core "
                    "research contribution.", width=4.3 * inch))
    s.append(h2("3.1 Speech recognition and speech output"))
    s.append(body(
        "Audio (recorded in the browser or uploaded) is transcribed by Whisper large-v3 hosted on "
        "Groq, with the language fixed to English or Hindi. Replies are spoken with Google "
        "text-to-speech using an Indian-English or Hindi voice. For Hindi users, the confirmation "
        "summary and the final advice are translated by an LLM instructed to keep medicine names, "
        "numbers and the emergency number 112 unchanged; if translation fails, the English text is "
        "shown rather than nothing."))
    s.append(h2("3.2 Clinical information extraction with confirmation"))
    s.append(body(
        "A fast model (gpt-oss-20b, temperature 0) converts the transcript into a JSON record: age, "
        "sex, existing conditions, medicines, allergies, current symptoms with duration, symptoms "
        "the patient denies, and vital signs. The prompt forbids inferring anything not stated, and "
        "the parser rejects implausible values (for example an age of 900) and raises an error rather "
        "than returning an empty record that would look like a healthy patient. The record is read "
        "back and the patient either accepts it or states a correction, which is appended to the "
        "transcript before extraction is repeated. Denied symptoms are kept deliberately: losing the "
        "word “no” in “no diabetes” reverses the meaning."))
    s.append(h2("3.3 Patient digital twin"))
    s.append(body(
        "The confirmed record becomes a <i>PatientState</i>: demographics, history, medications, a "
        "vitals timeline, a symptoms timeline and notes. Each visit is stamped with its date and "
        "merged into the saved state (lists are de-duplicated, timelines appended), so a medicine "
        "reported at an earlier visit still reaches the specialists. The state is rendered to text "
        "for the agents. The mid-term digital twin functions (risk assessment, trajectory forecasting "
        "and intervention ranking) remain available on the same state."))
    s.append(h2("3.4 Specialist registry and adaptive router"))
    s.append(body(
        "Unlike MDAgents, which invents roles per question, the router works from a fixed registry so "
        "that routing can be measured. The registry holds the four specialists named in the proposal "
        "(General Physician, Cardiologist, Endocrinologist, Clinical Pharmacist) and nine added for "
        "wider coverage of complaints (Neurologist, Obstetrician-Gynaecologist, Pulmonologist, "
        "Gastroenterologist, Nephrologist, Dermatologist, Psychiatrist, Paediatrician and Orthopaedic "
        "Specialist). The router proceeds as follows:"))
    s.append(numbered([
        "<b>Triage.</b> A fast model scores each specialist's relevance from 0 to 10; a keyword "
        "matcher provides a free, deterministic fallback.",
        "<b>Start small.</b> The General Physician and the most relevant specialist give independent "
        "opinions (answer, self-reported confidence 0-100, reasons).",
        "<b>Escalate on uncertainty.</b> While weighted support for the leading answer is below 0.75 "
        "or consensus confidence below 0.6, the next most relevant specialist is added, up to four.",
        "<b>Reconsider.</b> If still unsettled, every consulted specialist sees the others' opinions "
        "and may revise once.",
        "<b>Flag.</b> A case that never settles is returned with a request for human review.",
    ]))
    s.append(h2("3.5 Weighted consensus engine"))
    s.append(body(
        "Each opinion is weighted by <i>w = max(relevance, 0.1) × max(self-confidence, 0.05)</i>. "
        "Support for an answer is its share of total weight; the consensus confidence combines "
        "support with the supporters' own confidence. Dissenting opinions are listed explicitly "
        "rather than hidden by the vote. Requiring at least two agreeing opinions before stopping "
        "prevents one model's opinion of its own certainty from counting as a second opinion."))
    s.append(h2("3.6 Recommendations for spoken complaints"))
    s.append(body(
        "Benchmark questions have fixed options, but a patient's complaint does not. For complaints, "
        "the specialists vote on a closed set, the urgency (self-care, routine, urgent, emergency), "
        "which makes agreement measurable, and each also names the likely condition and advice. A "
        "moderator groups conditions that mean the same thing and writes the final advice using only "
        "treatments the specialists mentioned. Two safety rules apply: a single specialist calling "
        "the case an emergency raises the final urgency to emergency, and the emergency number is "
        "always India's 112."))
    s.append(h2("3.7 Explanation and evidence"))
    s.append(body(
        "Every answer carries the urgency, likely condition and its level of agreement, each "
        "specialist's opinion and whether it agreed, the relevance scores and step-by-step routing "
        "trace, the number of model calls, and citations from a live PubMed and Wikipedia search. "
        "Long questions are first condensed into 2-4 search terms so that retrieval returns relevant "
        "articles."))
    s.append(h2("3.8 Evaluation methodology"))
    s.append(table([
        ["Approach", "Description"],
        ["Single model (basic)", "One agent with five worked examples (MDAgents basic path)."],
        ["Self-consistency", "The same model answers five times; the majority answer wins."],
        ["MDAgents adaptive", "Original difficulty classifier with expert panels or teams."],
        ["Adaptive router (ours)", "Triage, start with two specialists, escalate on uncertainty."],
    ], [1.8 * inch, 4.4 * inch], "Table 1: Approaches compared. All use gpt-oss-120b and the same "
       "retrieval, and every question is identical across approaches (seeded option order)."))
    s.append(body(
        "Every result row records its model calls and tokens. <i>compare_results.py</i> reports "
        "accuracy with a 95% Wilson interval, cost per question, expected calibration error before "
        "and after recalibration (fitted on one half of the questions and scored on the other), and "
        "an exact McNemar test against the baseline on the questions both answered. Routing is "
        "scored on hand-written cases labelled with the specialists each needs. Runs can be resumed "
        "after an API quota stop without repeating answered questions."))

    # ------------------------------------- 4 Platform, results and discussion
    s.append(h1("4. Simulation Platform and Requirements"))
    s.append(body("The system runs on an ordinary laptop: all models are hosted and called over the network, so no GPU or local training is needed. Tables 2 and 3 list the software and hardware used."))
    s.append(table([
        ["Component", "Technology"],
        ["Language", "Python 3.14"],
        ["Specialist and moderator model", "openai/gpt-oss-120b via the Groq API"],
        ["Triage, extraction, translation", "openai/gpt-oss-20b via the Groq API"],
        ["Speech recognition", "Whisper large-v3 via the Groq API"],
        ["Speech synthesis", "gTTS (Google text-to-speech), Indian-English and Hindi voices"],
        ["Evidence retrieval", "NCBI PubMed E-utilities and Wikipedia REST API (no local corpus)"],
        ["User interface", "Streamlit web application (app.py)"],
        ["Evaluation", "MedQA (100 questions), PubMedQA (90), 60 routing cases; unittest (41 tests)"],
        ["Source code", "github.com/Dakshbir/btp-7sem"],
    ], [2.2 * inch, 4.0 * inch], "Table 2: Software platform."))
    s.append(table([
        ["Level", "Specification"],
        ["Minimum", "Any modern laptop, 8 GB RAM, 2 GB free disk, internet connection"],
        ["Recommended", "16 GB RAM, microphone, Groq API key (paid tier for full evaluations)"],
        ["GPU", "Not required: all models are hosted; nothing is trained locally"],
    ], [1.4 * inch, 4.8 * inch], "Table 3: Hardware requirements."))
    s.append(body(
        "The free Groq tier limits gpt-oss-120b to 8,000 tokens per minute and 200,000 tokens per "
        "day. This shapes both the user experience (a full consultation takes one to three minutes) "
        "and the evaluation schedule (all four approaches on 100 questions need about 2.8 million "
        "tokens)."))

    s.append(h2("4.1 The application"))
    s.append(body(
        "Figures 2 to 5 are screenshots of the running application for a fictional case typed in by "
        "the patient: “I am 21. Since yesterday I am feeling a sore throat and a heavy stomach. I also "
        "checked my temperature and found it to be 100 degree Fahrenheit.” The consultation shown "
        "is a real run of the system, not a mock-up."))
    s.append(figure("01_home.png", "Home screen: voice recording or typed input, progress steps, "
                    "language choice and returning-patient upload."))
    s.append(figure("02_confirm.png", "Confirmation step: extracted facts shown as tiles. The "
                    "temperature of 100 °F was converted to 37.8 °C."))
    s.append(figure("03_advice.png", "Advice: urgency banner (colour, icon and words), plain-language "
                    "advice and the spoken reply."))
    s.append(figure("04_why.png", "Explanation: agreement, specialist opinions and why each "
                    "specialist was chosen. The router stopped after two agreeing specialists "
                    "(five model calls)."))
    s.append(figure("07_evaluation.png", "Evaluation results page: benchmark accuracy, cost "
                    "and calibration read live from the result files.", width=5.6 * inch))
    s.append(body(
        "In this run the router ranked the Gastroenterologist (80%) and General Physician (60%) as "
        "most relevant, ahead of the Clinical Pharmacist (50%). Both consulted specialists independently "
        "judged the case suitable for self-care with likely viral pharyngitis (100% condition agreement), "
        "so the router stopped without escalating. The advice still lists warning signs that call for "
        "emergency care. Two weaknesses are visible: the condition tile truncates long names, and the "
        "advice suggests acetaminophen without the patient having been asked about allergies or other "
        "medicines, which the confirmation step leaves to the patient to add."))

    s.append(h2("4.2 Results and discussion"))
    s.append(italic_bold("Accuracy, cost and calibration of the router"))
    s.append(table([
        ["Measure", "Router on MedQA (gpt-oss-120b)"],
        ["Questions answered", "65 of 100 (run paused by the daily API limit; 0 failures)"],
        ["Accuracy", "91% (59 of 65), 95% interval 81-96%"],
        ["Model calls per question", "4.6 on average"],
        ["Tokens per question", "about 3,950"],
        ["Specialists consulted", "2 for 59 questions; escalated to 4 for 6 questions"],
        ["Expected calibration error", "0.03 (0.06 after recalibration on held-out halves)"],
    ], [2.2 * inch, 4.0 * inch], "Table 4: Router results on MedQA."))
    s.append(figure("fig_calibration.png", "Stated confidence against accuracy for the router. The "
                    "three lower-confidence answers were correct only once.", width=3.9 * inch))
    s.append(body(
        "The router's confidence is informative rather than cosmetic: 62 answers had confidence "
        "above 0.8 and 94% of them were correct, while the three answers between 0.6 and 0.8 were "
        "correct only once. The low calibration error should be read with care: most answers sit in "
        "one high-confidence region, and recalibration on halves of only 65 questions did not improve "
        "it. A larger set of hard questions is needed to test calibration at low confidence."))
    s.append(figure("fig_panel_size.png", "Number of specialists consulted per question and accuracy "
                    "at each panel size.", width=3.9 * inch))
    s.append(body(
        "Adaptivity worked as intended: on 91% of questions two agreeing specialists were enough, and "
        "the six questions that escalated to four specialists were harder (4 of 6 correct). Cost "
        "therefore follows difficulty rather than being fixed for every question."))
    s.append(figure("fig_cost.png", "Tokens per question for each approach on the same two MedQA "
                    "questions (pilot run).", width=4.6 * inch))
    s.append(body(
        "In a pilot on two identical questions, all four approaches answered one of the two "
        "correctly, but the router used about 2,600 tokens per question against 9,800 for the "
        "single-model baseline (whose five worked examples are regenerated for every question) and "
        "11,500 for MDAgents adaptive. Two questions say nothing about relative accuracy; they only "
        "establish the cost difference and that every approach runs end to end."))

    s.append(italic_bold("Routing accuracy"))
    s.append(body(
        "Sixty short cases were written, each labelled with the specialists it needs. With the "
        "deterministic keyword triage the router reached precision 0.81, recall 0.66 and exact match "
        "0.48. An earlier run of the LLM triage on the first 40 cases (four specialists) reached "
        "recall 1.00 but precision 0.62, over-selecting the pharmacist. The labels were written by "
        "the project team and have not yet been independently reviewed, so these figures are "
        "indicative only."))
    s.append(italic_bold("Speech and extraction"))
    s.append(body(
        "Round trips were tested with synthetic voices (gTTS) in English and Hindi. A Hindi recording "
        "of a 58-year-old diabetic on metformin with chest pain and breathlessness was transcribed "
        "almost perfectly and extracted completely, and the system advised emergency care in Hindi. "
        "In one English sample, however, “takes warfarin” was transcribed as “Take "
        "swafferan” and recorded as an unknown medicine. Warfarin is an anticoagulant whose "
        "interactions change the advice, so this is a safety-relevant failure; it is the main reason "
        "the confirmation step exists, and a check of extracted drug names against a drug list is "
        "planned. Accuracy on real voices, accents and background noise has not yet been measured."))
    s.append(italic_bold("Engineering findings"))
    s.append(bullets([
        "Reasoning models spend their token budget on hidden reasoning; with the default cap of 700 "
        "tokens, search-term and triage calls sometimes returned empty replies, silently degrading "
        "retrieval and triage. Raising the cap to 3,000 fixed both.",
        "In the original MDAgents code, debate messages were logged but never delivered to their "
        "recipient, a one-sample vote reported 100% confidence, and yes/no/maybe answers were not "
        "counted. All were fixed before evaluation, since that code is a comparison arm.",
        "When the daily quota ran out, the fallback to Gemini hung for ten minutes on a stale "
        "credential. Daily-limit errors now fail immediately with a plain explanation.",
    ]))
    s.append(italic_bold("Discussion and limitations"))
    s.append(body(
        "The router reached high accuracy at low and difficulty-dependent cost, and produced a "
        "confidence signal that separates reliable from unreliable answers. Whether it is more "
        "accurate than a single strong model is not yet established: gpt-oss-120b may score highly on "
        "MedQA on its own, and the baselines have so far been run only in the pilot. MedQA measures "
        "exam knowledge, not the quality of advice for real patients; a test set of patient "
        "complaints labelled with the correct urgency is being prepared for that purpose. All "
        "speech results use synthetic voices, and the agreement shown in the application has not "
        "been calibrated for open-ended complaints. The system is a research prototype and has not "
        "been clinically validated."))

    # ---------------------------------------------------------- 5 Conclusion
    s.append(h1("5. Conclusion"))
    s.append(body(
        "The project delivers the end-to-end system described in the proposal: speech input in "
        "English and Hindi, extraction of clinical facts confirmed by the patient, a digital twin "
        "that accumulates visits, an adaptive router over thirteen specialist agents that consults "
        "only as many as the case requires, a weighted consensus engine with explicit dissent and "
        "safety overrides, evidence-linked explanations, spoken replies, and a web application that "
        "presents all of this to the user. On 65 MedQA questions the router was 91% accurate with "
        "well-calibrated confidence while consulting two specialists for most questions, and in a "
        "pilot it used about a quarter of the tokens of the original multi-agent pipeline."))
    s.append(body("Work remaining for the next phase:"))
    s.append(numbered([
        "Complete the benchmark comparison (single model, self-consistency, MDAgents and router) on "
        "100 MedQA and 90 PubMedQA questions, with significance tests.",
        "Independently review the routing cases and add urgency labels, to measure routing accuracy "
        "and urgency accuracy for patient complaints.",
        "Measure speech-recognition word error rate and extraction accuracy on consented recordings "
        "from real speakers, and add a drug-name check.",
        "Rate response relevance and explanation quality with a rubric, and add guideline "
        "references and the what-if treatment comparison to the main application.",
        "Prepare a conference-length paper from the evaluation.",
    ]))

    # ---------------------------------------------------------- References
    s.append(h1("References"))
    refs = [
        "Y. Kim, C. Park, H. Jeong, Y. S. Chan, X. Xu, D. McDuff, H. Lee, M. Ghassemi, C. Breazeal and "
        "H. W. Park, “MDAgents: An Adaptive Collaboration of LLMs for Medical Decision-Making,” "
        "Advances in Neural Information Processing Systems (NeurIPS), 2024.",
        "N. Makarov, M. Bordukova, P. Quengdaeng, D. Garger, R. Rodriguez-Esteban, F. Schmich and "
        "M. P. Menden, “Large language models forecast patient health trajectories enabling digital "
        "twins,” npj Digital Medicine, vol. 8, no. 1, p. 588, 2025.",
        "N. Makarov, M. Bordukova, L. Voith von Voithenberg et al., “TwinWeaver: An LLM-Based "
        "Foundation Model Framework for Pan-Cancer Digital Twins,” arXiv:2601.20906, 2026.",
        "R. Ferdousi and M. A. Hossain, “RHealthTwin: Towards Responsible and Multimodal Digital "
        "Twins for Personalized Well-being,” IEEE Journal of Biomedical and Health Informatics, 2025.",
        "A. Radford, J. W. Kim, T. Xu, G. Brockman, C. McLeavey and I. Sutskever, “Robust Speech "
        "Recognition via Large-Scale Weak Supervision,” Proc. International Conference on Machine "
        "Learning (ICML), 2023.",
        "X. Wang, J. Wei, D. Schuurmans, Q. Le, E. Chi, S. Narang, A. Chowdhery and D. Zhou, "
        "“Self-Consistency Improves Chain of Thought Reasoning in Language Models,” "
        "International Conference on Learning Representations (ICLR), 2023.",
        "C. Guo, G. Pleiss, Y. Sun and K. Q. Weinberger, “On Calibration of Modern Neural "
        "Networks,” Proc. International Conference on Machine Learning (ICML), 2017.",
        "J. Platt, “Probabilistic Outputs for Support Vector Machines and Comparisons to "
        "Regularized Likelihood Methods,” Advances in Large Margin Classifiers, MIT Press, 1999.",
        "D. Jin, E. Pan, N. Oufattole, W.-H. Weng, H. Fang and P. Szolovits, “What Disease Does "
        "This Patient Have? A Large-Scale Open Domain Question Answering Dataset from Medical "
        "Exams,” Applied Sciences, vol. 11, no. 14, 2021.",
        "Q. Jin, B. Dhingra, Z. Liu, W. Cohen and X. Lu, “PubMedQA: A Dataset for Biomedical "
        "Research Question Answering,” Proc. EMNLP-IJCNLP, 2019.",
        "Q. McNemar, “Note on the sampling error of the difference between correlated proportions "
        "or percentages,” Psychometrika, vol. 12, no. 2, pp. 153-157, 1947.",
        "OpenAI, “gpt-oss-120b and gpt-oss-20b Model Card,” 2025.",
        "Project proposal, “Adaptive Multi-Agent Digital Twin Framework for Speech-Enabled "
        "Explainable Clinical Decision Support,” submitted to Prof. M. P. S. Bhatia, NSUT.",
    ]
    for i, r in enumerate(refs, 1):
        s.append(Paragraph(f"[{i}]&nbsp;&nbsp;{r}", styles["Body"]))

    doc.multiBuild(s)


if __name__ == "__main__":
    build()
    print("Generated", OUT)
