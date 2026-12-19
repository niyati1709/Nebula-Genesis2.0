"""Render PDF pages to PNG images using PyMuPDF."""

from __future__ import annotations

from pathlib import Path

import pymupdf


def pdf_to_image(
    pdf_path: str | Path,
    out_path: str | Path = "page1.png",
    page_index: int = 0,
    dpi: int = 200,
) -> Path:
    pdf_file = Path(pdf_path)
    if not pdf_file.is_file():
        raise FileNotFoundError(f"PDF not found: {pdf_file}")

    output = Path(out_path)
    with pymupdf.open(pdf_file) as doc:
        if page_index < 0 or page_index >= len(doc):
            raise IndexError(f"Page index {page_index} out of range (pages: {len(doc)})")
        doc[page_index].get_pixmap(dpi=dpi).save(output)
    return output
