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


def _read_image(image_path: str | Path):
    configure_tesseract()
    image = cv2.imread(str(image_path))
    if image is None:
        raise ValueError(f"Could not read image at: {image_path}")
    return image


def extract_text(image_path: str | Path, psm: int = 3) -> str:
    """Run Tesseract OCR on an image file and return raw extracted text."""
    image = _read_image(image_path)
    return pytesseract.image_to_string(image, config=f"--psm {psm}")


def extract_words(
    image_path: str | Path,
    psm: int = 3,
    min_conf: float = 0.0,
) -> list[dict]:
    """Run Tesseract OCR and return word tokens with boxes and confidence (0-100)."""
    image = _read_image(image_path)
    data = pytesseract.image_to_data(
        image,
        config=f"--psm {psm}",
        output_type=pytesseract.Output.DICT,
    )

    words: list[dict] = []
    for i, raw_text in enumerate(data["text"]):
        text = raw_text.strip()
        if not text:
            continue
        conf = float(data["conf"][i])
        if conf < 0 or conf < min_conf:
            continue
        words.append(
            {
                "text": text,
                "conf": conf,
                "left": int(data["left"][i]),
                "top": int(data["top"][i]),
                "width": int(data["width"][i]),
                "height": int(data["height"][i]),
                "block_num": int(data["block_num"][i]),
                "line_num": int(data["line_num"][i]),
                "word_num": int(data["word_num"][i]),
            }
        )
    return words
