"""Entry point for the Nebula marksheet extraction prototype."""

from __future__ import annotations

import json
import sys
from pathlib import Path

from inputs.extractor import extract_fields
from inputs.pdf_reader import pdf_to_image
from schemas.marksheet import FIELDS

REPO_ROOT = Path(__file__).resolve().parent


def process(pdf_path: str | Path) -> dict[str, str | None]:
    image_path = pdf_to_image(pdf_path, out_path=REPO_ROOT / "page1.png")
    return extract_fields(image_path, FIELDS)


if __name__ == "__main__":
    target_pdf = Path(sys.argv[1]) if len(sys.argv) > 1 else REPO_ROOT / "sample.pdf"
    result = process(target_pdf)
    output_json = json.dumps(result, indent=2)
    print(output_json)
    (REPO_ROOT / "output.json").write_text(output_json + "\n", encoding="utf-8")
