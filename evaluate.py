"""CLI entry point to evaluate baseline vs preprocessed extraction accuracy."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from core.evaluate import evaluate_comparison, format_report
from pipeline import REPO_ROOT


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Evaluate Nebula marksheet extraction with and without preprocessing."
    )
    parser.add_argument(
        "--raw-dir",
        default=str(REPO_ROOT / "data" / "raw"),
        help="Directory containing raw marksheet images/PDFs (default: data/raw).",
    )
    parser.add_argument(
        "--label-dir",
        default=str(REPO_ROOT / "data" / "label"),
        help="Directory containing ground-truth JSON labels (default: data/label).",
    )
    parser.add_argument(
        "--psm",
        type=int,
        default=3,
        help="Tesseract page segmentation mode (default: 3).",
    )
    parser.add_argument(
        "--case-sensitive",
        action="store_true",
        help="Require exact case match when comparing extracted and expected values.",
    )
    parser.add_argument(
        "--out",
        default=str(REPO_ROOT / "outputs" / "eval_report.json"),
        help="Path to write full JSON evaluation report (default: outputs/eval_report.json).",
    )
    args = parser.parse_args()

    report = evaluate_comparison(
        raw_dir=args.raw_dir,
        label_dir=args.label_dir,
        psm=args.psm,
        case_sensitive=args.case_sensitive,
    )
    print(format_report(report))

    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(f"\nSaved full JSON report to: {out_path}")


if __name__ == "__main__":
    main()
