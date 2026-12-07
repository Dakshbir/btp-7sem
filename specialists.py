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
    # Added beyond the proposal's four, so common complaints outside the heart,
    # hormones and medicines reach someone who knows them.
    "neurology": {
        "name": "Neurologist",
        "description": "a neurologist who diagnoses and manages disorders of the brain, spinal cord and nerves",
        "keywords": [
            "headache*", "migraine*", "seizure*", "epilep*", "stroke", "weakness", "numbness",
            "tingling", "paralysis", "slurred", "aphasia", "facial droop", "dizz*", "vertigo",
            "faint*", "confusion", "memory", "dementia", "tremor*", "parkinson*", "neuropath*",
            "meningitis", "neurolog*", "unconscious", "head injury", "vision loss",
        ],
    },
    "gynecology": {
        "name": "Obstetrician-Gynaecologist",
        "description": (
            "an obstetrician-gynaecologist who manages pregnancy, menstrual, "
            "reproductive and other women's health problems"
        ),
        "keywords": [
            "pregnan*", "period*", "menstrua*", "menses", "vaginal", "pelvic pain", "ovar*",
            "uter*", "cervi*", "breast", "contracepti*", "miscarriage", "trimester",
            "gestation*", "postpartum", "menopaus*", "pcos", "infertil*", "gyn*", "obstet*",
            "labour", "labor", "amenorrh*",
        ],
    },
    "pulmonology": {
        "name": "Pulmonologist",
        "description": "a pulmonologist who diagnoses and manages lung and breathing disease",
        "keywords": [
            "cough*", "breathless*", "shortness of breath", "dyspn*", "wheez*", "asthma",
            "copd", "pneumon*", "sputum", "phlegm", "tuberculosis", "tb", "lung*",
            "pulmonar*", "spo2", "oxygen", "hemoptysis", "coughing blood", "respirat*",
        ],
    },
    "gastroenterology": {
        "name": "Gastroenterologist",
        "description": "a gastroenterologist who diagnoses and manages stomach, bowel, liver and pancreas disease",
        "keywords": [
            "abdominal pain", "stomach", "nausea", "vomit*", "diarrh*", "constipat*", "acidity",
            "heartburn", "reflux", "jaundice", "liver", "hepat*", "pancrea*", "blood in stool",
            "black stool*", "bloat*", "ulcer*", "bowel", "gastr*", "swallow*", "appendic*",
        ],
    },
    "nephrology": {
        "name": "Nephrologist",
        "description": "a nephrologist who diagnoses and manages kidney and urinary tract disease",
        "keywords": [
            "kidney*", "renal", "creatinine", "urine", "urinat*", "dysuria", "burning urination",
            "blood in urine", "hematuria", "protein*uria", "dialysis", "flank pain",
            "uti", "swelling of feet", "nephr*",
        ],
    },
    "dermatology": {
        "name": "Dermatologist",
        "description": "a dermatologist who diagnoses and manages skin, hair and nail disease",
        "keywords": [
            "rash*", "itch*", "skin", "hives", "eczema", "psoria*", "acne", "blister*",
            "mole", "lesion*", "fungal", "hair loss", "nail*", "dermat*", "pimple*",
        ],
    },
    "psychiatry": {
        "name": "Psychiatrist",
        "description": "a psychiatrist who diagnoses and manages mental health, mood, anxiety and sleep problems",
        "keywords": [
            "anxi*", "depress*", "panic", "stress*", "sad", "hopeless", "suicid*", "self harm",
            "insomnia", "can't sleep", "sleep", "mood", "hallucinat*", "psych*", "alcohol",
            "addict*", "bipolar",
        ],
    },
    "pediatrics": {
        "name": "Paediatrician",
        "description": "a paediatrician who cares for babies, children and adolescents",
        "keywords": [
            "child*", "infant*", "baby", "babies", "newborn*", "toddler*", "son", "daughter",
            "year-old boy", "year-old girl", "month-old", "vaccinat*", "pediatric*", "paediatric*",
        ],
    },
    "orthopedics": {
        "name": "Orthopaedic Specialist",
        "description": "an orthopaedic specialist who manages bone, joint, muscle and spine problems and injuries",
        "keywords": [
            "joint pain", "back pain", "knee*", "shoulder", "hip", "fracture*", "sprain*",
            "arthritis", "bone*", "spine", "neck pain", "swollen joint", "injur*", "fall",
            "osteo*", "muscle pain", "gout",
        ],
    },
}
