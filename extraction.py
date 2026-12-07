"""
Clinical information extraction: free text (usually a transcript) -> the
digital twin's PatientState.

Only what the patient actually said belongs in the record. Anything not stated
stays empty. The patient should confirm the result before it is used, since a
misheard drug name or a lost "no" can change the advice.
"""
import json
import re

from digital_twin import PatientState
from utils import Agent, FAST_MODEL

LIST_FIELDS = ("history", "medications", "allergies", "symptoms", "denied_symptoms")
VITALS = {"hr": "heart rate", "bp": "blood pressure", "spo2": "oxygen saturation",
          "temp_c": "temperature (C)", "rr": "breathing rate", "glucose": "blood sugar"}

_PROMPT = """Extract the medical facts from what the patient said.

Patient said: \"\"\"{text}\"\"\"

Rules:
- Record only what is stated. Never infer a diagnosis, drug, age or number.
- Put conditions the patient already has in "history", in standard terms
  ("sugar" means diabetes, "BP" as a condition means hypertension).
- "symptoms" are current complaints, each with how long or since when if said.
- "denied_symptoms" lists every symptom, condition or allergy the patient says they do
  NOT have (for example "no diabetes" gives "diabetes").
- Temperature in Celsius.
- Write every value in English, even if the patient spoke Hindi or another language.

Reply with ONLY this JSON object, using null or [] for anything not stated:
{{"age": null, "sex": null, "history": [], "medications": [], "allergies": [],
 "symptoms": [{{"complaint": "", "since": null}}], "denied_symptoms": [],
 "vitals": {{"hr": null, "bp": null, "spo2": null, "temp_c": null, "rr": null, "glucose": null}}}}"""


def parse_extraction(reply):
    """Returns the validated dict from the model's reply. Raises ValueError
    rather than returning an empty record, which would look like a healthy
    patient who said nothing."""
    found = re.search(r"\{.*\}", reply or "", re.DOTALL)
    if not found:
        raise ValueError("Extraction reply contained no JSON object")
    data = json.loads(found.group(0))  # JSONDecodeError is a ValueError

    clean = {"age": None, "sex": None, "vitals": {}}
    age = data.get("age")
    if isinstance(age, (int, float, str)) and str(age).strip().isdigit() and 0 < int(age) < 125:
        clean["age"] = int(age)
    sex = str(data.get("sex") or "").strip().lower()[:1]
    clean["sex"] = {"m": "M", "f": "F"}.get(sex)

    for field in LIST_FIELDS:
        items = data.get(field) or []
        clean[field] = items if isinstance(items, list) else [items]
    clean["symptoms"] = [
        {"complaint": str(s.get("complaint")).strip(), "since": s.get("since")}
        if isinstance(s, dict) else {"complaint": str(s).strip(), "since": None}
        for s in clean["symptoms"]
        if (s.get("complaint") if isinstance(s, dict) else s)
    ]
    for field in LIST_FIELDS:
        if field != "symptoms":
            clean[field] = [str(i).strip() for i in clean[field] if i and str(i).strip()]

    vitals = data.get("vitals") or {}
    clean["vitals"] = {k: vitals[k] for k in VITALS if vitals.get(k) not in (None, "")}
    return clean


def to_patient_state(data, patient_id="patient-001", t="now"):
    demographics = {k: data[k] for k in ("age", "sex") if data[k] is not None}
    return PatientState(
        patient_id=patient_id,
        demographics=demographics,
        history=data["history"] + [f"Allergy: {a}" for a in data["allergies"]],
        medications=data["medications"],
        vitals_timeline=[{"t": t, **data["vitals"]}] if data["vitals"] else [],
        symptoms_timeline=[
            {"t": t,
             "complaint": s["complaint"] + (f" (since {s['since']})" if s["since"] else "")}
            for s in data["symptoms"]],
        notes=[f"Patient says they do not have: {', '.join(data['denied_symptoms'])}"]
        if data["denied_symptoms"] else [],
    )


def merge_states(old, new):
    """Adds a new visit's record to a saved one. Newer age/sex win; lists are
    joined without duplicates; timelines and notes keep their history."""
    def joined(a, b):
        seen = {x.lower() for x in a}
        return a + [x for x in b if x.lower() not in seen]

    old.demographics.update(new.demographics)
    old.history = joined(old.history, new.history)
    old.medications = joined(old.medications, new.medications)
    old.vitals_timeline += new.vitals_timeline
    old.symptoms_timeline += new.symptoms_timeline
    old.notes += new.notes
    return old


def extract(text, model=None, agent_factory=Agent):
    instruction = "You extract medical facts from patient speech, adding nothing."
    agent = agent_factory(instruction=instruction, role="extractor", model_info=model or FAST_MODEL)
    reply = agent.chat(f"{instruction}\n\n{_PROMPT.format(text=text)}",
                       temperature=0.0, max_tokens=3000)
    return parse_extraction(reply)


def summarize(data):
    """Plain-language read-back for the patient to confirm."""
    def listed(items):
        return ", ".join(items) if items else "not mentioned"

    symptoms = [s["complaint"] + (f" (since {s['since']})" if s["since"] else "")
                for s in data["symptoms"]]
    lines = [
        f"Age: {data['age'] or 'not mentioned'}",
        f"Sex: {data['sex'] or 'not mentioned'}",
        f"Symptoms: {listed(symptoms)}",
        f"Do not have: {listed(data['denied_symptoms'])}",
        f"Existing conditions: {listed(data['history'])}",
        f"Medicines: {listed(data['medications'])}",
        f"Allergies: {listed(data['allergies'])}",
        f"Readings: {listed([f'{VITALS[k]} {v}' for k, v in data['vitals'].items()])}",
    ]
    return "\n".join(lines)
