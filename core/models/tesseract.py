"""Portable Tesseract OCR helper with environment/PATH resolution."""

from __future__ import annotations

import os
import shutil
from pathlib import Path

import cv2
import pytesseract

_WINDOWS_FALLBACKS = (
    Path(r"C:\Program Files\Tesseract-OCR\tesseract.exe"),
    Path(r"C:\Program Files (x86)\Tesseract-OCR\tesseract.exe"),
)


def configure_tesseract() -> str:
    """Locate the Tesseract executable and configure pytesseract.

    Resolution order:
    1. TESSERACT_CMD environment variable
    2. System PATH lookup
    3. Common Windows install directories
    """
    env_cmd = os.environ.get("TESSERACT_CMD")
    if env_cmd and Path(env_cmd).is_file():
        pytesseract.pytesseract.tesseract_cmd = env_cmd
        return env_cmd

    which_cmd = shutil.which("tesseract")
    if which_cmd:
        pytesseract.pytesseract.tesseract_cmd = which_cmd
        return which_cmd

    for candidate in _WINDOWS_FALLBACKS:
        if candidate.is_file():
            cmd = str(candidate)
            pytesseract.pytesseract.tesseract_cmd = cmd
            return cmd

    raise FileNotFoundError(
        "Tesseract executable not found. Install Tesseract OCR and add it to "
        "PATH, or set the TESSERACT_CMD environment variable."
    )


def extract_text(image_path: str | Path) -> str:
    """Run Tesseract OCR on an image file and return raw extracted text."""
    configure_tesseract()
    image = cv2.imread(str(image_path))
    if image is None:
        raise ValueError(f"Could not read image at: {image_path}")
    return pytesseract.image_to_string(image)
