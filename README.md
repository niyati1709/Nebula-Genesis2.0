# Nebula — Verifiable Academic Record Intelligence

Genesis 2.0 (Problem Statement 03 / 04 · Data & AI Track)

A Python pipeline that turns messy, scanned academic records (marksheets) into validated, structured JSON/SQLite records with per-field confidence scores, conflict detection, and a human-in-the-loop review queue.

> **Status:** Early prototype on branch `tesseract` (PDF rendering + Tesseract OCR + regex extraction). Full 3+ stage pipeline, validation layer, and review app are in progress.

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
│   ├── raw/                # Raw test marksheets (30+ target for eval)
│   └── label/              # Ground-truth JSON labels matching raw files
├── tests/                  # Unit & regression tests
├── sample.pdf              # Fictional sample marksheet for quick smoke tests
├── requirements.txt
└── .gitignore
```

## Team Conventions

- Keep generated files (`page*.png`, `output.json`, `*.db`) out of git.
- Do not hardcode machine-specific paths (use `TESSERACT_CMD` or `pathlib.Path`).
- Branch per feature/module and have a teammate who did not author the module review it before merging to `main`.
- Keep all sample/label JSON keys aligned with `schemas/marksheet.py`.
