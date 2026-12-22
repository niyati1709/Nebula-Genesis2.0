# Nebula — Verifiable Academic Record Intelligence

Genesis 2.0 (Problem Statement 03 / 04 · Data & AI Track)

A Python pipeline that turns messy, scanned academic records (marksheets) into validated, structured JSON/SQLite records with per-field confidence scores, conflict detection, and a human-in-the-loop review queue.

> **Status:** Week 1 extraction pipeline on `main` (PDF + image ingestion, OpenCV preprocessing, Tesseract OCR + regex extraction, baseline vs. preprocessed evaluation, and `pytest` suite). 10 labelled marksheet samples are in `data/raw/` and `data/label/` (target: 20+ for Week 1). Validation schemas and the Streamlit review app are planned next.

## Prerequisites

- Python 3.11+ (tested on Python 3.13)
- [Tesseract OCR](https://github.com/tesseract-ocr/tesseract) installed and available on `PATH`
  - If Tesseract is installed in a non-standard location, set the `TESSERACT_CMD` environment variable to the executable path.

## Setup

```bash
# From inside Nebula-Genesis2.0/
python -m venv .venv

# Windows PowerShell
.\.venv\Scripts\Activate.ps1
# macOS / Linux
source .venv/bin/activate

pip install -r requirements.txt
```

## Run the Pipeline

```bash
# Process all supported images/PDFs in data/raw/ with OpenCV preprocessing (default)
python pipeline.py

# Run baseline mode without preprocessing
python pipeline.py --no-preprocess

# Process a single file (image or PDF) with a specific Tesseract PSM
python pipeline.py path/to/marksheet.jpeg --psm 6
```

This prints structured JSON to stdout, saves `output.json`, and writes raw/clean comparison images to `outputs/` without modifying original files in `data/raw/`.

## Evaluate Accuracy (Baseline vs. Preprocessed)

```bash
python evaluate.py
```

`evaluate.py` pairs files in `data/raw/` with `<stem>.json` in `data/label/`, runs both `--no-preprocess` (baseline) and `preprocess=True` modes on the same samples, compares every field (counting missing/wrong fields and pipeline errors as failures), prints a per-field and per-sample summary, and saves the full JSON report to `outputs/eval_report.json`.

## Run Tests

```bash
pytest -v
```

Tests cover regex field extraction (`inputs/extractor.py`), OpenCV preprocessing (`core/preprocess.py`), evaluation metrics (`core/evaluate.py`), and edge cases in `pipeline.py` (missing, 0-byte empty, corrupted image/PDF, and unsupported file formats).

## Buddy Checks

Before merging any feature branch to `main`:
1. Teammate (non-author) pulls the branch, activates `.venv`, and installs `pip install -r requirements.txt`.
2. Run `pytest -v` and confirm all unit and edge-case tests pass.
3. Run `python evaluate.py` (requires Tesseract OCR) and verify baseline vs. preprocessed accuracy is reproducible on `data/raw/`.
4. Run `python pipeline.py` on an unseen sample and verify raw inputs in `data/raw/` remain unmodified.

## Repository Layout

```text
Nebula-Genesis2.0/
├── app.py                  # Streamlit review app (placeholder)
├── evaluate.py             # CLI entry point for baseline vs. preprocessed evaluation
├── pipeline.py             # CLI / pipeline entry point (PDF, image, and batch directory)
├── core/
│   ├── evaluate.py         # Dataset pairing, field comparison, and accuracy aggregation
│   ├── preprocess.py       # OpenCV preprocessing (upscale, OSD rotate, deskew, shadow clean)
│   └── models/
│       └── tesseract.py    # Portable Tesseract OCR wrapper & path resolution
├── inputs/
│   ├── pdf_reader.py       # PDF page rendering (PyMuPDF)
│   └── extractor.py        # Field extraction from OCR output
├── schemas/
│   └── marksheet.py        # Field patterns (to expand into Pydantic schemas)
├── data/
│   ├── raw/                # 10 raw marksheet images (20+ target for Week 1)
│   └── label/              # Matching ground-truth JSON labels
├── tests/                  # Pytest unit & edge-case tests
├── requirements.txt
└── .gitignore
```

## Dataset

The repo currently contains **10 labelled image samples** (`data/raw/` + `data/label/`) plus the root smoke-test PDF (`sample.pdf` + `data/label/sample.json`), working toward the Week 1 target of 20+ (and final target of 30+).

- **Privacy:** All marksheets are fictional (no real student records or identity documents).
- **Labelling:** Ground-truth JSON files in `data/label/` were written **before** running OCR so labels aren't biased by extractor errors.
- **Naming convention:** Each raw file matches its label file by stem, e.g. `data/raw/ms_03_angled.jpeg` ↔ `data/label/ms_03_angled.json`.
- **Label schema:** Matches `FIELDS` in `schemas/marksheet.py`:
  ```json
  {
    "student_name": "Riya Sharma",
    "roll_no": "2307654",
    "total_marks": "442",
    "result_status": "PASS"
  }
  ```
  - All values are strings; confirm with the team whether missing/obscured fields should use `null` (matching `extractor.py`) or `""`.

### Current Sample Inventory

| File stem | Condition | Category | Notes |
| --- | --- | --- | --- |
| `sample` (`sample.pdf`) | Clean digital PDF | Clean | Smoke-test file at repo root |
| `ms_01_clean` | Straight-on, clear | Clean | PASS |
| `ms_02_clean` | Straight-on, clear | Clean | PASS |
| `ms_03_angled` | Tilted / perspective skew | Noisy | PASS |
| `ms_04_rotated` (`.png`) | Rotated 90° | Hard | PASS; printed total `534/600` ≠ sum of 5 listed subjects (`443/500`) — good conflict-check test case |
| `ms_05_shadow` | Shadow across text | Noisy | PASS |
| `ms_06_lowlight` | Dim / uneven lighting | Noisy | PASS |
| `ms_07_crumpled` | Crumpled / creased paper | Hard | PASS |
| `ms_08_blur` | Motion / focus blur | Hard | PASS |
| `ms_09_background` | Cluttered background | Noisy | PASS |
| `ms_10_fail_cropped` | Cropped, missing total | Hard | FAIL; `total_marks` not visible |

## Team Conventions

- Keep generated files (`page*.png`, `output.json`, `*.db`) out of git.
- Do not hardcode machine-specific paths (use `TESSERACT_CMD` or `pathlib.Path`).
- Branch per feature/module and have a teammate who did not author the module review it before merging to `main`.
- Keep all sample/label JSON keys aligned with `schemas/marksheet.py`.
