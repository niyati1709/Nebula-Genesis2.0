"""Entry point for the Nebula marksheet extraction pipeline."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from core.preprocess import preprocess_image
from inputs.extractor import extract_fields
from inputs.pdf_reader import pdf_to_image
from schemas.marksheet import FIELDS

REPO_ROOT = Path(__file__).resolve().parent
IMAGE_EXTENSIONS = {".png", ".jpg", ".jpeg", ".bmp", ".tif", ".tiff", ".webp"}
SUPPORTED_EXTENSIONS = IMAGE_EXTENSIONS | {".pdf"}


def _error_response(input_path: Path, message: str, preprocessed: bool) -> dict:
    return {
        "status": "error",
        "input_file": str(input_path),
        "preprocessed": preprocessed,
        "blur_score": None,
        "is_blurry": None,
        "rotation_deg": None,
        "skew_deg": None,
        "raw_image": None,
        "clean_image": None,
        "fields": {key: None for key in FIELDS},
        "error": message,
    }


def process(
    input_path: str | Path,
    preprocess: bool = True,
    psm: int = 3,
    out_dir: str | Path | None = None,
) -> dict:
    """Run ingestion, optional preprocessing, and field extraction on a PDF or image."""
    src = Path(input_path)
    output_root = Path(out_dir) if out_dir else REPO_ROOT / "outputs"

    if not src.is_file():
        return _error_response(src, f"Input file not found: {src}", preprocess)
    if src.stat().st_size == 0:
        return _error_response(src, f"Input file is empty: {src}", preprocess)

    ext = src.suffix.lower()
    if ext not in SUPPORTED_EXTENSIONS:
        return _error_response(src, f"Unsupported file format: {ext or 'none'}", preprocess)

    output_root.mkdir(parents=True, exist_ok=True)

    try:
        if ext == ".pdf":
            rendered_path = output_root / f"{src.stem}_page1.png"
            image_path = pdf_to_image(src, out_path=rendered_path)
        else:
            image_path = src

        if preprocess:
            prep = preprocess_image(image_path, out_dir=output_root)
            fields = extract_fields(prep.clean_path, FIELDS, psm=psm)
            return {
                "status": "ok",
                "input_file": str(src),
                "preprocessed": True,
                "blur_score": round(prep.blur_score, 1),
                "is_blurry": prep.is_blurry,
                "rotation_deg": prep.rotation_deg,
                "skew_deg": round(prep.skew_deg, 2),
                "raw_image": str(prep.raw_path),
                "clean_image": str(prep.clean_path),
                "fields": fields,
                "error": None,
            }

        fields = extract_fields(image_path, FIELDS, psm=psm)
        return {
            "status": "ok",
            "input_file": str(src),
            "preprocessed": False,
            "blur_score": None,
            "is_blurry": None,
            "rotation_deg": 0,
            "skew_deg": 0.0,
            "raw_image": str(image_path),
            "clean_image": None,
            "fields": fields,
            "error": None,
        }
    except Exception as exc:
        return _error_response(src, f"{type(exc).__name__}: {exc}", preprocess)


def process_directory(
    dir_path: str | Path,
    preprocess: bool = True,
    psm: int = 3,
    out_dir: str | Path | None = None,
) -> list[dict]:
    """Process all supported PDF/image files in a directory (ignores hidden files like .gitkeep)."""
    folder = Path(dir_path)
    files = sorted(
        p
        for p in folder.iterdir()
        if p.is_file() and not p.name.startswith(".") and p.suffix.lower() in SUPPORTED_EXTENSIONS
    )
    return [process(f, preprocess=preprocess, psm=psm, out_dir=out_dir) for f in files]


def main() -> None:
    parser = argparse.ArgumentParser(description="Run Nebula marksheet extraction pipeline.")
    parser.add_argument(
        "input_path",
        nargs="?",
        default=str(REPO_ROOT / "data" / "raw"),
        help="Path to a PDF/image file or directory (default: data/raw)",
    )
    parser.add_argument(
        "--no-preprocess",
        action="store_true",
        help="Skip OpenCV preprocessing (baseline mode).",
    )
    parser.add_argument(
        "--psm",
        type=int,
        default=3,
        help="Tesseract page segmentation mode (default: 3).",
    )
    args = parser.parse_args()

    target = Path(args.input_path)
    if target.is_dir():
        result: dict | list[dict] = process_directory(
            target, preprocess=not args.no_preprocess, psm=args.psm
        )
    else:
        result = process(target, preprocess=not args.no_preprocess, psm=args.psm)

    output_json = json.dumps(result, indent=2)
    print(output_json)
    (REPO_ROOT / "output.json").write_text(output_json + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
