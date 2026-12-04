# Datasets Used in This Project

Each file below is one benchmark dataset, consolidated from its original `train.jsonl` + `test.jsonl` files (found under `data/<name>/`) into a single, readable JSON file with each record tagged by its original split.

Image-based datasets (PMC-VQA, Path-VQA) keep only their text/metadata here; the accompanying image files remain in `data/<name>/images/` since they are binary, not text records.

| Dataset | Full Name | Source | Records |
|---|---|---|---|
| `medqa.json` | MedQA (USMLE-style multiple choice) | GBaker/MedQA-USMLE-4-options (Hugging Face) | 10 train + 20 test |
| `pubmedqa.json` | PubMedQA (yes/no/maybe, context-based) | qiaojin/PubMedQA, pqa_labeled config (Hugging Face) | 10 train + 30 test |
| `ddxplus.json` | DDXPlus (differential diagnosis) | aai530-group6/ddxplus (Hugging Face) | 10 train + 30 test |
| `symcat.json` | SymCat (symptom-based diagnosis) | public GitHub mirror of a symcat.com scrape (teliov/symcat-to-synthea) | 10 train + 30 test |
| `medbullets.json` | Medbullets (USMLE-style clinical questions) | HanjieChen/ChallengeClinicalQA (official repo) | 10 train + 30 test |
| `pmcvqa.json` | PMC-VQA (image + text visual QA) | RadGenome/PMC-VQA (Hugging Face) | 10 train + 30 test |
| `pathvqa.json` | Path-VQA (pathology image + text visual QA, yes/no subset) | flaviagiammarino/path-vqa (Hugging Face) | 10 train + 30 test |

All datasets were fetched via `prepare_data.py` from their original public sources (Hugging Face or GitHub, as listed above) - no manual data entry.
