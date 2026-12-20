"""Extract structured fields from OCR text using regex patterns."""

from __future__ import annotations

import re
from pathlib import Path

from core.models.tesseract import extract_text


def find_field(pattern: str, text: str) -> str | None:
    match = re.search(pattern, text, re.IGNORECASE)
    if not match:
        return None
    value = match.group(1) if match.lastindex else match.group(0)
    return value.strip()


def extract_fields(
    image_path: str | Path,
    fields: dict[str, str],
    psm: int = 3,
) -> dict[str, str | None]:
    text = extract_text(image_path, psm=psm)
    return {name: find_field(pattern, text) for name, pattern in fields.items()}
