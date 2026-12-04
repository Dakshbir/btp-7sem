"""
A lightweight, fully LLM-orchestrated digital twin module, adapting the
architecture of "AI-Augmented Digital Twins for Personalized Patient
Monitoring" (Anne & Sharma, 2025 IEEE AI Summit) to this project's existing
design philosophy: no trained models anywhere, specialization through
prompting a general-purpose LLM (see ARCHITECTURE.md's "no separate trained
model" section - the same principle applies here).

Explicitly scoped as illustrative simulation, not a clinically validated
system - matching the BTP proposal's own framing of the digital twin as
"a lightweight, simulated-data prototype... not clinically validated."

Mapping to the paper's 6-layer architecture (see HANDOFF.md for the full
writeup) - what's here vs. what's deliberately substituted:
  - Data Acquisition / Preprocessing  -> generate_synthetic_patient() and
    manual PatientState construction (no real IoMT/EHR integration)
  - Digital Twin Core (VAE + Bayesian LSTM)  -> PatientState (a structured,
    interpretable representation instead of a learned latent vector) +
    update_state() (an LLM reasoning over the growing timeline, instead of
    a trained sequence model)
  - AI-Augmentation: Risk Prediction  -> assess_risk() (LLM-based, reuses
    utils.py's consensus_confidence for a real agreement-based confidence
    score instead of Monte Carlo dropout)
  - AI-Augmentation: Trajectory Forecasting  -> forecast_trajectory()
    (see below)
  - AI-Augmentation: Treatment Simulation  -> rank_interventions() (see
    below; supersedes an earlier version that re-ran the full MDAgents
    pipeline per intervention)
  - Feedback Loop  -> not implemented yet (would log assess_risk() calls
    against real outcomes over a session; out of scope for this pass)
  - Dashboard  -> digital_twin_app.py

Two functions (forecast_trajectory, explain_prediction) are instead modeled
directly on "Large language models forecast patient health trajectories
enabling digital twins" (Makarov et al., npj Digital Medicine, 2025 - DT-GPT),
the methodologically strongest and most directly relevant of the digital-twin
papers reviewed for this project. DT-GPT fine-tunes a biomedical LLM on
serialized EHR text to forecast lab trajectories, sampling multiple
completions per patient and averaging them (Fig. 1, Fig. 5a of that paper).
forecast_trajectory() reproduces that same "sample multiple trajectories,
average them" idea via prompting instead of fine-tuning; explain_prediction()
reproduces DT-GPT's chatbot/interpretability feature (asking the model what
most influenced a given prediction). Note DT-GPT's own ablations show
non-fine-tuned, zero-shot LLMs forecast noticeably worse than their fine-tuned
model - these functions are an explicit prompting-only approximation, not a
claim of matching DT-GPT's benchmarked accuracy; a future pass with real data
and fine-tuning infrastructure (no longer off the table long-term) could close
that gap.

rank_interventions() replaces an earlier design that re-ran the entire
MDAgents pipeline (recruitment -> debate -> moderator) once per intervention
on its simulated projected state. That produced a confidence score per
scenario, but those scores were NOT comparable to each other - each scenario
recruited and debated independently, so "confidence 1.0 vs 0.67" reflected
how much each separately-recruited team agreed among itself, not which
intervention was actually better. rank_interventions() instead shows the LLM
all projected states side-by-side in a single call and asks for a direct,
comparative ranking - cheaper (one call instead of N full pipeline runs) and
actually answers the comparison question being asked.
"""
import json
import re
from dataclasses import dataclass, field, asdict
from datetime import datetime

from utils import Agent, FAST_MODEL, consensus_confidence, majority_vote


@dataclass
class PatientState:
    patient_id: str
    demographics: dict = field(default_factory=dict)       # {"age": 54, "sex": "F", ...}
    history: list = field(default_factory=list)             # ["Type 2 diabetes", "Hypertension"]
    medications: list = field(default_factory=list)         # ["Metformin 500mg BID"]
    vitals_timeline: list = field(default_factory=list)      # [{"t": "Day 1 08:00", "hr": 88, "bp": "130/85", "spo2": 97, "temp_c": 37.1, "rr": 16}]
    symptoms_timeline: list = field(default_factory=list)    # [{"t": "Day 1 08:00", "complaint": "mild fatigue"}]
    notes: list = field(default_factory=list)                # accumulated free-text interpretive notes (from update_state)
    is_hypothetical: bool = False
    hypothetical_of: str = None                              # description of the intervention this branch simulates, if any

    def to_dict(self):
        return asdict(self)

    @staticmethod
    def from_dict(d):
        return PatientState(**d)


def render_state_as_context(state: PatientState, current_complaint: str = None) -> str:
    """Turns a PatientState into the plain-text context block MDAgents'
    process_*_query() functions consume as `question` - the same seam
    RAG evidence and benchmark questions use (see utils.py's
    get_rag_evidence_and_citations / create_question for the equivalent
    pattern). Nothing downstream needs to know this text came from a
    digital twin rather than a static dataset row."""
    lines = []
    demo = state.demographics
    age_sex = " ".join(str(v) for v in [demo.get('age'), demo.get('sex')] if v)
    lines.append(f"Patient: {age_sex or 'unknown demographics'}.")
    if state.history:
        lines.append(f"History: {', '.join(state.history)}.")
    if state.medications:
        lines.append(f"Current medications: {', '.join(state.medications)}.")

    if state.vitals_timeline:
        lines.append("\nVitals timeline:")
        for v in state.vitals_timeline:
            parts = [f"{k.upper()} {val}" for k, val in v.items() if k != 't']
            lines.append(f"- {v.get('t', '?')}: {', '.join(parts)}")

    if state.symptoms_timeline:
        lines.append("\nReported symptoms over time:")
        for s in state.symptoms_timeline:
            lines.append(f"- {s.get('t', '?')}: {s.get('complaint', '')}")

    if state.notes:
        lines.append("\nClinical notes:")
        for n in state.notes:
            lines.append(f"- {n}")

    if state.hypothetical_of:
        lines.append(f"\n[Simulated projection under hypothetical intervention: {state.hypothetical_of}. "
                      f"This is an illustrative simulation, not a clinically validated projection.]")

    if current_complaint:
        lines.append(f"\nCurrent presentation: {current_complaint}")

    return "\n".join(lines)


def update_state(state: PatientState, observation: dict, model=None) -> PatientState:
    """The 'Bayesian LSTM state updater' analog. Appends a new observation
    (a vitals reading and/or a new symptom) to the timelines, then asks the
    LLM to reason over the updated trajectory and produce a short
    interpretive note - the same role the paper's hidden state h_t plays as
    a 'physiological clock', but as a readable sentence instead of a latent
    vector, which costs nothing to explain to a clinician."""
    model = model or FAST_MODEL
    if 'vitals' in observation:
        state.vitals_timeline.append(observation['vitals'])
    if 'symptom' in observation:
        state.symptoms_timeline.append(observation['symptom'])

    instruction = ("You are a clinical monitoring assistant that reviews a patient's evolving "
                    "vitals and symptoms over time and flags notable trends. This is an "
                    "illustrative simulation, not a clinically validated assessment.")
    agent = Agent(instruction=instruction, role='monitoring assistant', model_info=model)
    agent.chat(instruction)
    context = render_state_as_context(state)
    note = agent.chat(
        f"{context}\n\nIn 1-2 sentences, note any clinically significant trend in this "
        "patient's trajectory so far (e.g. worsening vitals, new concerning symptoms). "
        "If nothing notable has changed, say so briefly."
    )
    state.notes.append(f"{observation.get('vitals', {}).get('t') or observation.get('symptom', {}).get('t') or 'update'}: {note.strip()}")
    return state


def assess_risk(state: PatientState, model=None) -> dict:
    """The 'attention-LSTM risk forecasting + Monte Carlo dropout
    uncertainty' analog. Frames risk as a small multiple-choice-style
    output (deliberately, not a free-form probability) specifically so it
    can reuse utils.py's existing, tested consensus_confidence /
    _extract_answer_letter machinery instead of writing new extraction
    logic - real agreement-based confidence across ENSEMBLE_TEMPERATURES
    samples, the same mechanism MDAgents' own final-decision step uses."""
    model = model or FAST_MODEL
    instruction = ("You are a clinical risk assessment assistant reviewing a patient's "
                    "evolving state to estimate near-term deterioration risk. This is an "
                    "illustrative simulation, not a clinically validated assessment - always "
                    "defer to real clinical judgment.")
    agent = Agent(instruction=instruction, role='risk assessor', model_info=model)
    agent.chat(instruction)
    context = render_state_as_context(state)
    prompt = (
        f"{context}\n\nBased on this patient's trajectory, assess the risk of clinical "
        "deterioration in the next few hours.\n\nRisk levels:\n"
        "(A) Low - stable, no immediate concern\n"
        "(B) Moderate - warrants closer monitoring\n"
        "(C) High - warrants prompt clinical review\n"
        "(D) Critical - warrants immediate intervention\n\n"
        "Briefly explain your reasoning (2-3 sentences), naming the most concerning "
        "trend(s) if any, then end with:\nRisk Level: (X)"
    )
    samples = agent.temp_responses(prompt)
    confidence_info = consensus_confidence(list(samples.values()))
    reasoning = majority_vote(samples)
    return {
        "risk_level": confidence_info.get("winner"),
        "confidence": confidence_info.get("confidence"),
        "confidence_detail": confidence_info,
        "reasoning": reasoning,
    }


def simulate_intervention(state: PatientState, intervention: str, model=None) -> PatientState:
    """The 'treatment simulation environment' - projects a plausible
    short-term state change under a hypothetical intervention. Explicitly
    an LLM-generated illustrative projection (matching the proposal's own
    'simulated-data, not clinically validated' scope for the whole digital
    twin), not a mechanistic or trained model. Returns a NEW PatientState
    (is_hypothetical=True) - the real state is never mutated by a what-if."""
    model = model or FAST_MODEL
    instruction = ("You are simulating a plausible short-term patient trajectory under a "
                    "hypothetical clinical intervention, for illustrative what-if comparison "
                    "only. This is not a clinically validated prediction.")
    agent = Agent(instruction=instruction, role='intervention simulator', model_info=model)
    agent.chat(instruction)
    context = render_state_as_context(state)
    response = agent.chat(
        f"{context}\n\nHypothetical intervention: {intervention}\n\n"
        "Project ONE plausible next vitals reading and, if relevant, a symptom change "
        "a few hours after this intervention, given the patient's current trajectory. "
        "Respond in exactly this format (numbers only where numeric):\n"
        "HR: <value>\nBP: <value>\nSpO2: <value>\nTEMP_C: <value>\nRR: <value>\n"
        "SYMPTOM: <brief description or 'none'>\n"
        "RATIONALE: <1 sentence>"
    )
    projected_vitals = _parse_projection(response)

    new_state = PatientState(
        patient_id=state.patient_id,
        demographics=dict(state.demographics),
        history=list(state.history),
        medications=list(state.medications) + [intervention],
        vitals_timeline=list(state.vitals_timeline),
        symptoms_timeline=list(state.symptoms_timeline),
        notes=list(state.notes),
        is_hypothetical=True,
        hypothetical_of=intervention,
    )
    if projected_vitals:
        projected_vitals['t'] = "projected"
        new_state.vitals_timeline.append(projected_vitals)
    symptom_match = re.search(r'SYMPTOM:\s*(.+)', response, re.IGNORECASE)
    if symptom_match and symptom_match.group(1).strip().lower() not in ('none', 'n/a', ''):
        new_state.symptoms_timeline.append({"t": "projected", "complaint": symptom_match.group(1).strip()})
    return new_state


def _parse_projection(text):
    fields = {"hr": "HR", "bp": "BP", "spo2": "SpO2", "temp_c": "TEMP_C", "rr": "RR"}
    result = {}
    for key, label in fields.items():
        m = re.search(rf'{label}:\s*([^\n]+)', text, re.IGNORECASE)
        if m:
            result[key] = m.group(1).strip()
    return result


def forecast_trajectory(state: PatientState, variable: str, horizon_labels: list, model=None) -> dict:
    """DT-GPT's headline task (see module docstring), reproduced via
    prompting: forecast ONE named clinical variable (e.g. 'temperature',
    'respiratory rate') at explicit future time points, given the patient's
    trajectory so far. Samples multiple independent completions (via
    Agent.temp_responses - a no-op single sample unless ENSEMBLE_TEMPERATURES
    is set, same convention as assess_risk) and averages them into a final
    forecast per time point, mirroring DT-GPT's "generate M trajectories,
    average them" (Methods, "LLMs and fine-tuning")."""
    model = model or FAST_MODEL
    instruction = ("You are forecasting a single clinical variable's likely trajectory over "
                    "time for a patient, based on their history so far. This is an "
                    "illustrative simulation, not a clinically validated prediction.")
    agent = Agent(instruction=instruction, role='trajectory forecaster', model_info=model)
    agent.chat(instruction)
    context = render_state_as_context(state)
    horizon_lines = "\n".join(f"{label}: <value>" for label in horizon_labels)
    prompt = (
        f"{context}\n\nForecast this patient's likely **{variable}** value at each of the "
        f"following future time points, based on their trajectory so far.\n\n"
        f"Respond with ONLY one line per time point, in exactly this format (numeric value only):\n"
        f"{horizon_lines}"
    )
    samples = agent.temp_responses(prompt)

    parsed_samples = []
    for text in samples.values():
        values = []
        for label in horizon_labels:
            m = re.search(rf'{re.escape(label)}:\s*([-+]?[0-9]*\.?[0-9]+)', text)
            values.append(float(m.group(1)) if m else None)
        parsed_samples.append(values)

    averaged = []
    for i in range(len(horizon_labels)):
        vals = [s[i] for s in parsed_samples if s[i] is not None]
        averaged.append(round(sum(vals) / len(vals), 2) if vals else None)

    return {
        "variable": variable,
        "horizon": horizon_labels,
        "predicted_values": averaged,
        "n_samples": len(parsed_samples),
        "raw_samples": parsed_samples,
    }


def explain_prediction(state: PatientState, prediction: dict, model=None) -> str:
    """DT-GPT's chatbot/interpretability feature (Fig. 5a of that paper),
    reproduced directly: given a prediction this module already produced
    (from assess_risk or forecast_trajectory), ask the LLM which specific
    pieces of the patient's history most likely drove it. Reuses the same
    context render as every other function here - this is a follow-up
    question on the same case, not a new subsystem."""
    model = model or FAST_MODEL
    instruction = ("You explain the reasoning behind a clinical prediction in plain language, "
                    "naming the specific patient data that most likely influenced it. This is "
                    "an illustrative simulation, not clinical advice.")
    agent = Agent(instruction=instruction, role='prediction explainer', model_info=model)
    agent.chat(instruction)
    context = render_state_as_context(state)
    prediction_summary = json.dumps(prediction, default=str)
    response = agent.chat(
        f"{context}\n\nA clinical forecasting model produced this prediction:\n{prediction_summary}\n\n"
        "In 2-4 sentences, explain which specific pieces of this patient's history, vitals, or "
        "symptoms most likely drove this prediction, and why."
    )
    return response.strip()


def rank_interventions(state: PatientState, interventions: list, model=None, current_complaint: str = None) -> dict:
    """Replaces the earlier full-MDAgents-per-intervention design (see
    module docstring for why). Projects each intervention's plausible
    near-term state via simulate_intervention(), then shows the LLM ALL
    projected states side-by-side in a single call and asks for a direct,
    comparative ranking - one call instead of N full pipeline runs, and an
    actually apples-to-apples comparison."""
    model = model or FAST_MODEL
    projected_states = [simulate_intervention(state, i, model=model) for i in interventions]

    instruction = ("You are a clinical decision-support assistant comparing several "
                    "hypothetical interventions for one patient, based on their simulated "
                    "near-term projected outcomes. This is an illustrative simulation, not "
                    "clinical advice - always defer to real clinical judgment.")
    agent = Agent(instruction=instruction, role='intervention comparator', model_info=model)
    agent.chat(instruction)

    context = render_state_as_context(state, current_complaint)
    scenarios_text = "\n\n".join(
        f"--- Option {i + 1}: {interventions[i]} ---\n{render_state_as_context(ps)}"
        for i, ps in enumerate(projected_states)
    )
    prompt = (
        f"Current patient state:\n{context}\n\n"
        f"Projected outcomes under each hypothetical intervention:\n{scenarios_text}\n\n"
        "Compare these options directly. Rank them from most to least clinically favorable, "
        "briefly explaining the key tradeoff(s), then end with exactly:\n"
        "Ranking: <option numbers in order, e.g. 2 > 1 > 3>"
    )
    response = agent.chat(prompt)
    ranking_raw = None
    ranking_match = re.search(r'Ranking:\s*(.+)', response, re.IGNORECASE | re.DOTALL)
    if ranking_match:
        # models sometimes put a markdown bold marker right after "Ranking:"
        # then wrap to the next line (e.g. "Ranking:**\n1 > 2**") - take the
        # first non-empty line after the marker and strip stray asterisks.
        first_line = next((l for l in ranking_match.group(1).splitlines() if l.strip()), "")
        ranking_raw = first_line.strip(" *").strip() or None

    return {
        "interventions": interventions,
        "projected_states": [ps.to_dict() for ps in projected_states],
        "reasoning": response.strip(),
        "ranking_raw": ranking_raw,
    }


def generate_synthetic_patient(scenario: str, model=None, patient_id: str = "sim-001") -> PatientState:
    """Generates a plausible starting PatientState for a named clinical
    scenario (e.g. 'elderly patient with suspected sepsis'). Zero-access-
    barrier alternative to real data (MIMIC-III requires PhysioNet
    credentialing - see HANDOFF.md) for demo/prototyping purposes, matching
    the proposal's own 'simulated-data' scoping. Asks for strict JSON and
    falls back to a minimal state if parsing fails, rather than crashing -
    consistent with this project's defensive-parsing convention elsewhere
    (see utils.py's _normalize_llm_list_text and its callers)."""
    model = model or FAST_MODEL
    instruction = "You generate realistic, illustrative synthetic patient scenarios for a clinical decision-support demo. This is simulated data, not a real patient."
    agent = Agent(instruction=instruction, role='scenario generator', model_info=model)
    agent.chat(instruction)
    response = agent.chat(
        f"Generate a plausible synthetic patient for this scenario: {scenario}\n\n"
        "Respond with ONLY a JSON object (no markdown, no extra text) in exactly this shape:\n"
        '{"demographics": {"age": <int>, "sex": "M"|"F"}, '
        '"history": ["condition1", ...], '
        '"medications": ["med1", ...], '
        '"vitals_timeline": [{"t": "Day 1 08:00", "hr": <int>, "bp": "<sys>/<dia>", "spo2": <int>, "temp_c": <float>, "rr": <int>}, '
        '{"t": "Day 1 14:00", ...}, {"t": "Day 2 08:00", ...}], '
        '"symptoms_timeline": [{"t": "Day 1 08:00", "complaint": "..."}, ...]}\n'
        "Include 3 vitals readings showing a plausible trend and 2-3 symptom entries."
    )
    try:
        cleaned = re.sub(r'^```(?:json)?|```$', '', response.strip(), flags=re.MULTILINE).strip()
        data = json.loads(cleaned)
        return PatientState(
            patient_id=patient_id,
            demographics=data.get('demographics', {}),
            history=data.get('history', []),
            medications=data.get('medications', []),
            vitals_timeline=data.get('vitals_timeline', []),
            symptoms_timeline=data.get('symptoms_timeline', []),
        )
    except (json.JSONDecodeError, TypeError, KeyError):
        return PatientState(
            patient_id=patient_id,
            demographics={},
            history=[scenario],
            notes=[f"[Synthetic patient generation for '{scenario}' failed to parse; using minimal placeholder state.]"],
        )
