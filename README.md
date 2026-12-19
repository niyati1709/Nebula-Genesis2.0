# Nebula — Verifiable Academic Record Intelligence

Genesis 2.0 (Problem Statement 03 / 04 · Data & AI Track)

A Python pipeline that turns messy, scanned academic records (marksheets) into validated, structured JSON/SQLite records with per-field confidence scores, conflict detection, and a human-in-the-loop review queue.

> **Status:** Early baseline prototype on `main` (PDF rendering + Tesseract OCR + regex extraction). 10 labelled marksheet samples added to `data/raw/` and `data/label/` (plus `sample.pdf`). Image input support, preprocessing, validation, evaluation, and the review app are in progress.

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

## Run the Current Prototype

```bash
python pipeline.py
```

By default this renders page 1 of `sample.pdf` to `page1.png`, extracts fields with Tesseract, prints JSON, and saves `output.json`. You can also pass a custom PDF path:

```bash
python pipeline.py path/to/marksheet.pdf
```

> **Note:** The current `pipeline.py` only accepts **PDF** inputs via PyMuPDF. Direct image input (`.jpeg`/`.png`) for the samples in `data/raw/` will be added with the preprocessing pipeline.

## Repository Layout

```text
Nebula-Genesis2.0/
├── app.py                  # Streamlit review app (placeholder)
├── pipeline.py             # CLI / pipeline entry point
├── core/
│   └── models/
│       └── tesseract.py    # Portable Tesseract OCR wrapper & path resolution
├── inputs/
│   ├── pdf_reader.py       # PDF page rendering (PyMuPDF)
│   └── extractor.py        # Field extraction from OCR output
├── schemas/
│   └── marksheet.py        # Field patterns (to expand into Pydantic schemas)
├── data/
│   ├── raw/                # 10 raw marksheet images (30+ target for final eval)
│   └── label/              # Matching ground-truth JSON labels (10 + sample.json)
├── tests/                  # Unit & regression tests
├── sample.pdf              # Fictional sample marksheet for quick smoke tests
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
