"""
Fixed registry of the specialist agents named in the BTP proposal (Phase II).

Unlike utils.py's MDAgents paths, where a recruiter LLM invents new roles for
every question, the router works from this fixed set, so that routing can be
measured: for a given case there is a right and a wrong set of specialists.

'keywords' drive the offline fallback triage in router.py. A trailing '*'
matches any word ending ("diabet*" matches diabetes and diabetic).
"""

GENERALIST = "gp"

SPECIALISTS = {
    "gp": {
        "name": "General Physician",
        "description": (
            "a general physician who assesses the whole patient, covers conditions "
            "outside the other specialties, and spots when something is being missed"
        ),
        "keywords": [],
    },
    "cardiology": {
        "name": "Cardiologist",
        "description": "a cardiologist who diagnoses and manages heart and blood vessel disease",
        "keywords": [
            "chest pain", "chest tightness", "palpitation*", "syncope", "murmur*", "heart",
            "cardiac", "cardio*", "coronary", "angina", "myocardi*", "arrhythmi*", "atrial",
            "ventricular", "hypertens*", "blood pressure", "ecg", "ekg", "troponin",
            "orthopnea", "edema", "aortic", "mitral", "tachycardi*", "bradycardi*",
        ],
    },
    "endocrinology": {
        "name": "Endocrinologist",
        "description": "an endocrinologist who diagnoses and manages hormonal and metabolic disease",
        "keywords": [
            "diabet*", "glucose", "insulin", "hba1c", "hyperglyc*", "hypoglyc*", "thyroid*",
            "hyperthyroid*", "hypothyroid*", "goiter", "cortisol", "adrenal", "pituitary",
            "hormon*", "polyuria", "polydipsia", "ketoacidosis", "calcium", "parathyroid",
            "osteoporosis", "obesity", "cushing*", "addison*",
        ],
    },
    "pharmacy": {
        "name": "Clinical Pharmacist",
        "description": (
            "a clinical pharmacist who reviews drug choice, mechanism, dosing, "
            "interactions, contraindications and adverse effects"
        ),
        "keywords": [
            "medication*", "drug*", "dose", "dosing", "dosage", "tablet*", "prescri*",
            "side effect*", "adverse", "interaction*", "contraindicat*", "overdose",
            "toxicity", "therapy", "treated with", "started on", "taking",
            "mechanism of action", "antibiotic*", "warfarin", "metformin", "statin*",
            "inhibitor*", "pharmacotherapy",
        ],
    },
}
