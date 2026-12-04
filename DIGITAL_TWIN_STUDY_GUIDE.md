# Digital Twin Module — Study Guide

**Reference file:** `digital_twin.py` (companion demo: `digital_twin_app.py`)
**Purpose of this document:** explain every function in plain language, but with enough technical precision that you can defend it in front of a panel.

---

## Table of Contents

1. [The Big Idea — What "Digital Twin" Actually Means Here](#1-the-big-idea)
2. [`PatientState` — The Twin Itself](#2-patientstate)
3. [`render_state_as_context()` — Turning the Twin into Text](#3-render_state_as_context)
4. [`generate_synthetic_patient()` — Making a Demo Patient](#4-generate_synthetic_patient)
5. [`update_state()` — The Twin Evolves](#5-update_state)
6. [`assess_risk()` — How Confident Is the System, Really?](#6-assess_risk)
7. [`forecast_trajectory()` — Predicting the Future (DT-GPT Style)](#7-forecast_trajectory)
8. [`explain_prediction()` — Asking "Why?"](#8-explain_prediction)
9. [`simulate_intervention()` — What-If Branching](#9-simulate_intervention)
10. [`rank_interventions()` — Comparing Options Fairly](#10-rank_interventions)
11. [End-to-End Example — All Functions Working Together](#11-end-to-end-example)
12. [Design Decisions & Honest Limitations](#12-design-decisions--limitations)
13. [Panel Q&A Cheat Sheet](#13-panel-qa-cheat-sheet)

---

## 1. The Big Idea

Here's the one sentence to remember: **the digital twin is not a trained AI model — it's a Python object that gets turned into text and shown to an LLM every time something needs to be predicted, explained, or compared.**

There's no neural network anywhere in this file. No training loop, no dataset of patients to learn from. Instead:

- A patient's current state (demographics, vitals, symptoms, history) lives in a plain Python object called `PatientState`.
- Whenever the system needs to do something "smart" with that patient — assess risk, forecast a lab value, explain a prediction, compare treatments — the code converts `PatientState` into a readable paragraph of text and sends it to an LLM (via Groq or Gemini) with a specific instruction.
- The LLM's answer is parsed back into a structured result (a risk level, a number, a ranking) using regular expressions, not by training anything.

This matches the rest of the project's philosophy (see `utils.py` / MDAgents): **specialization through prompting, not through training.**

### Which papers is this grounded in?

Two papers matter here, and it's worth being precise about which idea came from which:

- **DT-GPT** ("Large language models forecast patient health trajectories enabling digital twins", Makarov et al., *npj Digital Medicine*, 2025) is the direct methodological basis for `forecast_trajectory()` and `explain_prediction()`. DT-GPT *fine-tunes* a biomedical LLM (BioMistral-7B) on real patient records converted to text, generates several predicted trajectories per patient, and averages them into one forecast — plus it keeps a chatbot-style interface so you can ask it "why did you predict that?" This module reproduces that exact idea, just via **prompting instead of fine-tuning** (no GPU/training infrastructure or real patient data access at this stage).
- The original **"AI-Augmented Digital Twins for Personalized Patient Monitoring"** paper supplied the overall 6-layer framing (data acquisition → twin core → risk prediction → treatment simulation → feedback loop → dashboard) that the rest of the functions below map onto.

### Be upfront about the limitation

DT-GPT's own experiments show that a **fine-tuned** model clearly beats a **zero-shot** (non-fine-tuned) LLM at this forecasting task — sometimes the zero-shot version even loses to simple statistical baselines. Every function in this module is doing the zero-shot version. That's stated plainly in the code's own comments — this module demonstrates the **architecture and pattern** DT-GPT validated, not a claim of matching DT-GPT's actual benchmark numbers. If a panelist asks "how accurate is this compared to DT-GPT's paper?", the honest answer is: *it isn't benchmarked against real data yet — that would need the fine-tuning and clinical dataset access DT-GPT had, which is explicitly future work.*

### Quick map: paper concept → what's actually in the code

| Concept from the paper | What it became in code |
|---|---|
| Data Acquisition / Preprocessing | `generate_synthetic_patient()` + manually building a `PatientState` |
| Digital Twin Core (a trained VAE + Bayesian LSTM) | `PatientState` (a plain structured object) + `update_state()` |
| Risk Prediction (attention-LSTM + Monte Carlo dropout) | `assess_risk()` |
| Trajectory Forecasting | `forecast_trajectory()` — grounded in DT-GPT |
| Treatment Simulation | `simulate_intervention()` + `rank_interventions()` |
| Interpretability chatbot | `explain_prediction()` — grounded in DT-GPT |
| Feedback Loop | **Not built** — named as future work |
| Dashboard | `digital_twin_app.py` (the Streamlit app) |

---

## 2. `PatientState`

This *is* the digital twin. Everything else in the file just reads it, updates it, or renders it.

```python
@dataclass
class PatientState:
    patient_id: str
    demographics: dict = field(default_factory=dict)     # {"age": 54, "sex": "F"}
    history: list = field(default_factory=list)           # ["Type 2 diabetes", "Hypertension"]
    medications: list = field(default_factory=list)       # ["Metformin 500mg BID"]
    vitals_timeline: list = field(default_factory=list)    # [{"t": "Day 1 08:00", "hr": 88, ...}]
    symptoms_timeline: list = field(default_factory=list)  # [{"t": "Day 1 08:00", "complaint": "..."}]
    notes: list = field(default_factory=list)              # accumulated interpretive notes
    is_hypothetical: bool = False
    hypothetical_of: str = None   # which intervention this branch simulates, if any
```

It's a Python **dataclass** — a plain container class where you just declare the fields and Python auto-generates the constructor. There's no custom logic here except two small helpers:

- `to_dict()` — converts it to a plain dictionary (used whenever the state needs to be shown in the Streamlit UI, or embedded inside another function's JSON output).
- `from_dict()` — the reverse, rebuilds a `PatientState` from a dictionary.

**Why a plain structured object instead of a "learned latent vector" (which is what the original paper's VAE would produce)?** Because every field is human-readable. Anyone — a clinician, a panelist, you during your viva — can look at a `PatientState` and immediately understand what the system "knows" about the patient. There's no decoding step, no mystery vector of numbers. That's the whole point of trading a trained representation for a structured one: you get interpretability for free.

`is_hypothetical` and `hypothetical_of` exist so that a *simulated* "what if we tried this treatment" state can be told apart from the patient's *real* current state — this flag is what `render_state_as_context()` checks to add a disclaimer.

---

## 3. `render_state_as_context()`

```python
def render_state_as_context(state: PatientState, current_complaint: str = None) -> str:
```

This is the **most important function in the file**, even though it looks the simplest. It takes a `PatientState` object and turns it into a plain paragraph of text — the exact same kind of text block that the MDAgents multi-agent pipeline expects as its "question" input.

**What it does, step by step:**

1. Writes a one-line demographics summary ("Patient: 78 F.").
2. If there's a medical history, lists it as a sentence.
3. If there are current medications, lists those too.
4. If there's a vitals timeline, prints each entry as a dated bullet (e.g. `- Day 1 08:00: HR 88, BP 130/85, SPO2 97`).
5. Same treatment for the symptoms timeline and for any accumulated notes.
6. If this is a *simulated* projection (`hypothetical_of` is set), it appends an explicit disclaimer line naming which intervention is being simulated — so nobody downstream mistakes a hypothetical for the real patient.
7. If a "current complaint" string was passed in, appends it last.
8. Joins everything with newlines and returns one text block.

**Why this matters architecturally:** nothing downstream needs to know this text came from a digital twin instead of a textbook question. This is literally the same plug-in point MDAgents already uses for its own benchmark questions — the digital twin didn't need any special-case code anywhere else in the project to work with the existing multi-agent pipeline.

---

## 4. `generate_synthetic_patient()`

```python
def generate_synthetic_patient(scenario: str, model=None, patient_id: str = "sim-001") -> PatientState:
```

Invents a believable starting patient for a scenario you describe in plain English (e.g. `"elderly patient with suspected sepsis after surgery"`). This exists because real hospital data (like MIMIC-III) requires special credentialing to access — this gives you a zero-barrier way to demo the system.

**Step by step:**

1. An `Agent` is created with a system prompt that explicitly says: generate *illustrative, simulated* data — not a real patient.
2. It's asked to reply with **strict JSON only** (no markdown, no chit-chat) in an exact shape: demographics, history, medications, 3 vitals readings showing a believable trend, and 2–3 symptoms.
3. The raw response is cleaned (stripping any stray ` ```json ` fences a model might add despite instructions) and parsed with `json.loads()`.
4. If parsing succeeds, a real `PatientState` is built from the parsed fields.
5. **If parsing fails for any reason** (bad JSON, missing fields, wrong types) — the function does **not** crash. It falls back to a minimal `PatientState` with a note that clearly says generation failed and this is a placeholder.

**Why this matters:** this "try strict parsing, degrade gracefully instead of crashing" pattern shows up everywhere in this project (same idea as MDAgents' recruiter-response parsing). LLMs asked for JSON don't always comply perfectly — the system should visibly degrade, never silently break.

---

## 5. `update_state()`

```python
def update_state(state: PatientState, observation: dict, model=None) -> PatientState:
```

This is how the twin "evolves" — a new vitals reading or reported symptom comes in, and the twin absorbs it.

**Step by step:**

1. If the incoming `observation` dict has a `'vitals'` key, that reading is appended directly to `vitals_timeline`.
2. If it has a `'symptom'` key, that's appended to `symptoms_timeline`.
3. A fresh "monitoring assistant" agent is shown the **freshly updated, full** patient state and asked: in 1–2 sentences, is there anything clinically notable here (worsening trend, new concerning symptom)? If nothing changed, say so briefly.
4. That short note gets appended to `state.notes`, tagged with the timestamp of the observation.
5. The (now mutated) state object is returned.

**Note on mutation:** unlike `simulate_intervention()` (section 9), which deliberately never touches the original object, `update_state()` *does* mutate the state in place — because this represents something that actually happened to the real patient, not a hypothetical.

**Connection to the paper:** in the original architecture, this role belongs to a trained Bayesian LSTM whose hidden state acts like a running "physiological clock." Here, that running summary is a plain English sentence appended to a list, instead of a mathematical vector. That's easier to explain to anyone reading it, but it also means you lose the smooth, mathematically well-defined state transitions a real trained recurrent model would give you — an honest tradeoff worth naming if asked.

---

## 6. `assess_risk()`

```python
def assess_risk(state: PatientState, model=None) -> dict:
```

Estimates how likely the patient is to deteriorate soon, as one of four risk levels — **with a real, calculated confidence score**, not just a number the model makes up.

**Step by step:**

1. A "risk assessor" agent is given the rendered patient state and asked to pick one of:
   - (A) Low — stable
   - (B) Moderate — needs closer monitoring
   - (C) High — needs prompt review
   - (D) Critical — needs immediate intervention

   ...with 2–3 sentences of reasoning, ending in an exact format: `Risk Level: (X)`.

2. Instead of calling `.chat()` once, the code calls `agent.temp_responses(prompt)`. This samples the **same** question multiple times — once per temperature value listed in the `ENSEMBLE_TEMPERATURES` environment variable. By default, that variable only has one value (temperature 0), so by default this is really just one sample. If you set `ENSEMBLE_TEMPERATURES="0.0,0.5,1.0"`, you'd get three independent answers instead.

3. `consensus_confidence()` (a function shared with MDAgents itself — nothing new was written for the digital twin) extracts the letter each sample chose using a regex anchored on the word "Answer:"/"Risk Level:", counts votes with a `Counter`, and computes:

   ```
   confidence = (number of samples that picked the majority answer) / (total number of samples with an extractable answer)
   ```

4. `majority_vote()` picks which sample's full explanation text to show — the one matching the winning letter.

5. Returns a dictionary: `risk_level`, `confidence`, `confidence_detail` (the full vote breakdown), and `reasoning`.

**Why frame risk as A/B/C/D instead of a free-form probability?** So this function could reuse the *exact same*, already-tested confidence-scoring machinery MDAgents' final-decision step uses. No new extraction logic had to be written.

**Connection to the paper:** this is the stand-in for "Monte Carlo dropout uncertainty." A trained model with MC dropout gets run many times with random neurons turned off, and you measure how much the outputs vary. Here, the same *prompt* gets run many times at different temperatures, and you measure how much the *answers* agree. Same underlying idea — sample repeatedly, measure the spread — different mechanism.

---

## 7. `forecast_trajectory()`

```python
def forecast_trajectory(state: PatientState, variable: str, horizon_labels: list, model=None) -> dict:
```

This is the function most directly copying **DT-GPT's actual headline experiment**: forecast one specific clinical number (e.g. "temperature (C)") at several future points in time, given everything known about the patient so far.

**Step by step:**

1. A "trajectory forecaster" agent gets the rendered patient state.
2. It's asked for the value of the named variable at every label you give it — e.g. `["Day 2", "Day 3", "Day 4"]` — in a strict one-line-per-timepoint format:
   ```
   Day 2: <value>
   Day 3: <value>
   Day 4: <value>
   ```
3. `agent.temp_responses()` generates one or more independent samples (again, controlled by `ENSEMBLE_TEMPERATURES`).
4. Each sample's text is scanned with a small regex per label — `r'{label}:\s*([-+]?[0-9]*\.?[0-9]+)'` — to pull out a number, or `None` if that line wasn't found or wasn't numeric.
5. For each time point, whichever values *were* successfully parsed across all the samples are averaged and rounded to 2 decimal places. **This is exactly DT-GPT's own procedure** — the paper generates multiple completions per patient and averages them into one stable forecast (their Methods section, "Inference / Forecasting").
6. Returns: the variable name, the horizon labels, the averaged `predicted_values`, how many samples went in, and the raw per-sample numbers (kept around for transparency).

**Real example from testing:** for a synthetic elderly post-op sepsis patient, this correctly forecast a *declining* fever curve — 38.8 → 38.2 → 37.8 °C across Days 2–4 — which is clinically sensible (an infection responding to presumed treatment).

**Be ready to say plainly:** with the default single-sample setting, "averaging" is trivial — there's only one number, so averaging it with itself changes nothing. The averaging only becomes meaningful once `ENSEMBLE_TEMPERATURES` is explicitly set for multi-sample runs. That's an intentional cost/accuracy tradeoff, consistent with how the rest of the codebase handles this exact same knob.

---

## 8. `explain_prediction()`

```python
def explain_prediction(state: PatientState, prediction: dict, model=None) -> str:
```

Reproduces DT-GPT's chatbot/interpretability feature directly: given a prediction this module already made (from `assess_risk()` or `forecast_trajectory()`), ask the model **which specific facts about the patient most likely drove it**.

**Step by step:**

1. A "prediction explainer" agent is created.
2. The prediction dictionary is turned into a JSON string (`json.dumps(prediction, default=str)` — the `default=str` part matters because confidence-detail dictionaries can contain values that aren't natively JSON-serializable).
3. The model is shown the patient's current state *and* that prediction, and asked for a 2–4 sentence explanation naming the specific data points that most likely drove it.
4. Returns the plain-text explanation.

**Real example from testing:** given a declining-fever forecast, the model correctly pointed to the patient's age, the "suspected sepsis" diagnosis, and the current high-but-declining temperature reading as the drivers — a grounded, specific explanation, not generic filler text.

**Why this is deliberately a "thin" function:** it doesn't implement any new explainability machinery of its own — it's just a follow-up question on the *same conversation context* every other function already builds. This is actually the exact point DT-GPT's paper makes: a model that's been trained (or in our case, prompted) as a forecasting tool still keeps its general conversational ability, so you can just ask it about its own output directly. No separate "explainer model" is needed.

---

## 9. `simulate_intervention()`

```python
def simulate_intervention(state: PatientState, intervention: str, model=None) -> PatientState:
```

Projects what a patient's state might plausibly look like a few hours after a hypothetical treatment (e.g. "start broad-spectrum IV antibiotics") — **without ever touching the real patient's data.** It returns a brand-new `PatientState` object.

**Step by step:**

1. An "intervention simulator" agent is shown the current state plus the hypothetical intervention text.
2. It's asked to project ONE plausible next vitals reading and (if relevant) a symptom change, in a strict field-per-line format: `HR`, `BP`, `SpO2`, `TEMP_C`, `RR`, `SYMPTOM`, `RATIONALE`.
3. A small helper, `_parse_projection()`, runs one regex per vitals field to pull out whatever the model actually returned.
4. A **new** `PatientState` is built by *copying* every list/dict from the original (`list(state.vitals_timeline)`, not reusing the same list) so the original is never touched. The intervention text gets appended to the new state's medications, `is_hypothetical` is set to `True`, and `hypothetical_of` records which intervention this is.
5. If projected vitals were successfully parsed, they get appended (tagged `"projected"`). Same for a projected symptom, unless the model said "none."
6. The new, independent state object is returned.

**Why copy instead of mutate?** Because this makes it safe to call the function several times from the *same* starting state, for *different* interventions, without them stepping on each other. That's exactly what `rank_interventions()` (next section) relies on.

---

## 10. `rank_interventions()`

```python
def rank_interventions(state: PatientState, interventions: list, model=None, current_complaint: str = None) -> dict:
```

Compares several hypothetical treatments for one patient and gives a direct ranking. **Understanding why this replaced an earlier design is just as important as understanding how the current version works — expect to be asked this.**

### 10.1 What the old version did, and why it was replaced

The earlier design re-ran the **entire MDAgents pipeline** (recruit specialists → debate → moderator decision) completely independently, once per intervention, on that intervention's simulated state. Each run produced its own confidence score.

The problem: those confidence scores **were not comparable to each other**. If intervention A came back with confidence 1.0 and intervention B came back with 0.67, that does *not* mean "A is the better treatment." It means "the team of specialists recruited *for scenario A* happened to agree with each other more than the *separately recruited* team for scenario B." Different agents, different debate, no shared reference point. On top of that, it was expensive — a full recruitment-and-debate cycle per intervention, so comparing 3 options meant 3x the cost and wait time.

### 10.2 How it works now

1. For every intervention in the list, call `simulate_intervention()` to get its own projected `PatientState`. This is the only part that scales with the number of interventions, and it's cheap — one quick call each, no debate involved.
2. A single "intervention comparator" agent is created.
3. **One** prompt is built showing: the patient's *current* real state, then every projected state laid out side by side, clearly labeled (`--- Option 1: start antibiotics ---`, `--- Option 2: continue monitoring ---`, etc.).
4. The model is asked to rank all the options from most to least clinically favorable, briefly explain the key tradeoffs, and finish with an exact marker line: `Ranking: <option numbers in order>`.
5. The response is parsed for that `Ranking:` line. (One real bug found during testing: some models put a markdown bold marker right after the colon and wrap to the *next line* before the actual ranking — e.g. `Ranking:**\n1 > 2**`. The fix: take the first non-empty line after the marker and strip stray asterisks, rather than assuming the ranking is on the same line.)
6. Returns: the interventions, every projected state (as a dictionary), the full reasoning text, and the parsed ranking.

**Why this is a genuinely fair comparison:** it's **one** model call seeing **all** the options **together**, in the same context window — not several independent, isolated judgments stitched together afterward.

**Real example from testing:** for a septic patient, the model correctly ranked "start antibiotics" above "continue monitoring only," and backed it up with a real comparison table across heart rate, blood pressure, temperature, oxygen saturation, and confusion — showing the antibiotics option improving on every metric and the monitoring-only option worsening. Not a vague preference — a reasoned, evidence-referenced ranking.

---

## 11. End-to-End Example

Here's how a typical session actually uses all of this together (matches what happens in `digital_twin_app.py`):

1. You pick a scenario → **`generate_synthetic_patient()`** builds a starting `PatientState` (one LLM call, parsed from JSON).
2. Click "Assess current risk" → **`assess_risk()`** renders the state, samples the risk question, computes agreement-based confidence → you see a risk badge like "High, 100% confidence."
3. Click "Explain this prediction" → **`explain_prediction()`** is called with that same risk result → a plain-language justification appears.
4. You add a new observation (say, a new vitals reading) → **`update_state()`** appends it and writes an interpretive note → the patient state in the app updates.
5. You type a variable name and some future dates → **`forecast_trajectory()`** samples and averages a forecast → shown as a small table.
6. You list a few hypothetical treatments → **`rank_interventions()`** calls **`simulate_intervention()`** once per option internally, then does one comparison call → you see a ranking, the reasoning, and each option's projected state in an expandable section.

---

## 12. Design Decisions & Limitations

### What was done deliberately, and why

- **No trained models, anywhere.** Every capability here is a prompt sent to a general-purpose LLM (Groq or Gemini) — consistent with the rest of this project.
- **Text is the universal interface.** `PatientState` is never handed to an LLM as raw structured data — it always goes through `render_state_as_context()` first, which is also exactly what makes it compatible with MDAgents' own input format, with zero special-casing needed.
- **Copy, don't mutate, for hypotheticals.** `simulate_intervention()` always returns a brand-new object. Only `update_state()` changes the real patient state, and only because a real observation happened.
- **Reuse existing confidence tools.** `assess_risk()` and `forecast_trajectory()` both lean on `consensus_confidence()`/`majority_vote()` from `utils.py` — the same functions MDAgents itself uses — instead of inventing separate logic.
- **Fail soft, not hard.** JSON parsing, regex field extraction — all of it degrades gracefully (returning `None`, or a clearly-labeled placeholder) instead of crashing when a model doesn't format its answer exactly as asked.

### What's honestly still missing

- **Zero-shot vs. fine-tuned gap** — as covered in Section 1, DT-GPT's own results show fine-tuning clearly wins over zero-shot prompting for this task. This module is entirely the zero-shot version.
- **Simulated data only.** No real patient data or EHR integration — explicitly scoped as an illustrative prototype, matching the BTP proposal's own framing.
- **No feedback loop yet.** The original architecture calls for logging predictions against real outcomes over time to improve — not built in this pass.
- **Averaging is trivial by default.** Both `assess_risk()` and `forecast_trajectory()` only produce a *meaningful* average once `ENSEMBLE_TEMPERATURES` is explicitly configured with more than one value.
- **No ground truth for `rank_interventions()`.** Its ranking is a model judgment, not something checked against real clinical outcomes — again, consistent with the "illustrative simulation" scope stated throughout this module.

---

## 13. Panel Q&A Cheat Sheet

**Q: Is this a real digital twin, or just an LLM answering questions?**
A: The "twin" is the persistent, structured `PatientState` object — it's what evolves over time and gets re-rendered to the LLM on every call. The LLM plays the role the paper's trained models (VAE, LSTM, etc.) would play, but the actual state that gets updated, projected, and compared lives outside the LLM, in plain Python.

**Q: Why not just fine-tune a model like DT-GPT actually did?**
A: No GPU/training setup or real clinical data access at this stage — named openly as a limitation and a concrete next step, not hidden. The design is intentionally set up so a fine-tuned model could later slot into these same functions without redesigning `PatientState` or the pipeline around it.

**Q: How is "confidence" actually computed — does the model just state a number?**
A: No. The same question is sampled multiple times (`agent.temp_responses()`), each sample's answer letter is extracted with a regex, and confidence is `(majority vote count) / (total extractable answers)` — a plain calculation, not something the model reports about itself.

**Q: What happens if the LLM doesn't format its answer the way you asked?**
A: Every parsing step fails soft: a missing regex match returns `None` for that field, JSON parsing failures fall back to a clearly labeled placeholder state, and a missing "Ranking:" marker just leaves that field empty while the full reasoning text is still returned.

**Q: Why was `compare_interventions()` (the old version) replaced?**
A: It re-ran the full MDAgents debate independently per intervention, producing confidence scores from separately-recruited teams that weren't valid to compare against each other, and cost N times as much. `rank_interventions()` shows every option in one call instead — cheaper, and an actually comparative judgment.

**Q: Has any of this been validated against real clinical outcomes?**
A: No — it's explicitly scoped as an illustrative, simulated-data prototype. Validation so far has meant checking that outputs are internally coherent and clinically plausible on live model output (e.g. a fever forecast that matches the scenario's implied treatment response), not a benchmark against real patient data.

**Q: Does the digital twin connect to the MDAgents multi-agent system?**
A: `render_state_as_context()` produces the exact text format MDAgents' pipeline expects as its question input, so a digital-twin state *can* be fed straight into the multi-agent system like any other question. `rank_interventions()` deliberately does **not** do this anymore for comparing interventions (see Section 10.1), but the integration point still exists and is used elsewhere in the project.
