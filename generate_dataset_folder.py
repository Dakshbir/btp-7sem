"""
Consolidates each of the 7 fetched benchmark datasets (in data/<name>/) into
a single, readable file per dataset under dataset/, for showing to the
supervisor - one file per dataset instead of nested train/test folders.

Run:
    python generate_dataset_folder.py
"""
import json
import os

DATA_DIR = "data"
OUT_DIR = "dataset"

DATASET_INFO = {
    "medqa": {
        "full_name": "MedQA (USMLE-style multiple choice)",
        "source": "GBaker/MedQA-USMLE-4-options (Hugging Face)",
    },
    "pubmedqa": {
        "full_name": "PubMedQA (yes/no/maybe, context-based)",
        "source": "qiaojin/PubMedQA, pqa_labeled config (Hugging Face)",
    },
    "ddxplus": {
        "full_name": "DDXPlus (differential diagnosis)",
        "source": "aai530-group6/ddxplus (Hugging Face)",
    },
    "symcat": {
        "full_name": "SymCat (symptom-based diagnosis)",
        "source": "public GitHub mirror of a symcat.com scrape (teliov/symcat-to-synthea)",
    },
    "medbullets": {
        "full_name": "Medbullets (USMLE-style clinical questions)",
        "source": "HanjieChen/ChallengeClinicalQA (official repo)",
    },
    "pmcvqa": {
        "full_name": "PMC-VQA (image + text visual QA)",
        "source": "RadGenome/PMC-VQA (Hugging Face)",
    },
    "pathvqa": {
        "full_name": "Path-VQA (pathology image + text visual QA, yes/no subset)",
        "source": "flaviagiammarino/path-vqa (Hugging Face)",
    },
}


def load_jsonl(path):
    records = []
    if not os.path.exists(path):
        return records
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                records.append(json.loads(line))
    return records


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    readme_lines = [
        "# Datasets Used in This Project",
        "",
        "Each file below is one benchmark dataset, consolidated from its original "
        "`train.jsonl` + `test.jsonl` files (found under `data/<name>/`) into a single, "
        "readable JSON file with each record tagged by its original split.",
        "",
        "Image-based datasets (PMC-VQA, Path-VQA) keep only their text/metadata here; "
        "the accompanying image files remain in `data/<name>/images/` since they are "
        "binary, not text records.",
        "",
        "| Dataset | Full Name | Source | Records |",
        "|---|---|---|---|",
    ]

    for name, info in DATASET_INFO.items():
        src_dir = os.path.join(DATA_DIR, name)
        train = [dict(r, split="train") for r in load_jsonl(os.path.join(src_dir, "train.jsonl"))]
        test = [dict(r, split="test") for r in load_jsonl(os.path.join(src_dir, "test.jsonl"))]
        combined = train + test

        out_path = os.path.join(OUT_DIR, f"{name}.json")
        with open(out_path, "w", encoding="utf-8") as f:
            json.dump({
                "dataset": info["full_name"],
                "source": info["source"],
                "num_train": len(train),
                "num_test": len(test),
                "records": combined,
            }, f, indent=2, ensure_ascii=False)

        print(f"Wrote {out_path}: {len(train)} train + {len(test)} test = {len(combined)} records")
        readme_lines.append(f"| `{name}.json` | {info['full_name']} | {info['source']} | "
                             f"{len(train)} train + {len(test)} test |")

    readme_lines += [
        "",
        "All datasets were fetched via `prepare_data.py` from their original public "
        "sources (Hugging Face or GitHub, as listed above) - no manual data entry.",
    ]
    with open(os.path.join(OUT_DIR, "README.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(readme_lines) + "\n")
    print(f"Wrote {os.path.join(OUT_DIR, 'README.md')}")


if __name__ == "__main__":
    main()
