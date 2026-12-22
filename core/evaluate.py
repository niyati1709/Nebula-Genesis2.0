"""Evaluation module comparing baseline and preprocessed extraction against ground-truth labels."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Callable, Iterable

from pipeline import REPO_ROOT, SUPPORTED_EXTENSIONS, process
from schemas.marksheet import FIELDS

RunnerFn = Callable[..., dict[str, Any]]


def normalize_value(value: Any, case_sensitive: bool = False) -> str:
    """Normalize an extracted or expected field value for fair comparison."""
    if value is None:
        return ""
    collapsed = " ".join(str(value).split())
    return collapsed if case_sensitive else collapsed.casefold()


def discover_labelled_samples(
    raw_dir: str | Path,
    label_dir: str | Path,
) -> tuple[list[tuple[Path, Path]], list[Path], list[Path]]:
    """Pair raw input files with matching <stem>.json labels."""
    raw_root = Path(raw_dir)
    label_root = Path(label_dir)

    if not raw_root.is_dir():
        raise FileNotFoundError(f"Raw data directory not found: {raw_root}")
    if not label_root.is_dir():
        raise FileNotFoundError(f"Label directory not found: {label_root}")

    raw_by_stem: dict[str, Path] = {}
    for path in sorted(raw_root.iterdir()):
        if (
            path.is_file()
            and not path.name.startswith(".")
            and path.suffix.lower() in SUPPORTED_EXTENSIONS
        ):
            raw_by_stem[path.stem] = path

    labels_by_stem: dict[str, Path] = {}
    for path in sorted(label_root.iterdir()):
        if (
            path.is_file()
            and not path.name.startswith(".")
            and path.suffix.lower() == ".json"
        ):
            labels_by_stem[path.stem] = path

    paired: list[tuple[Path, Path]] = []
    unmatched_raw: list[Path] = []
    for stem, raw_path in raw_by_stem.items():
        if stem in labels_by_stem:
            paired.append((raw_path, labels_by_stem[stem]))
        else:
            unmatched_raw.append(raw_path)

    unmatched_labels = [
        label_path
        for stem, label_path in labels_by_stem.items()
        if stem not in raw_by_stem
    ]
    return paired, unmatched_raw, unmatched_labels


def compare_fields(
    expected: dict[str, Any],
    predicted: dict[str, Any],
    field_names: Iterable[str] = FIELDS.keys(),
    case_sensitive: bool = False,
    pipeline_ok: bool = True,
) -> dict[str, Any]:
    """Compare predicted fields against expected ground-truth fields."""
    names = list(field_names)
    details: dict[str, dict[str, Any]] = {}
    correct_count = 0

    for field in names:
        exp_raw = expected.get(field)
        pred_raw = predicted.get(field)
        exp_norm = normalize_value(exp_raw, case_sensitive=case_sensitive)
        pred_norm = normalize_value(pred_raw, case_sensitive=case_sensitive)

        if not pipeline_ok:
            is_match = False
            kind = "error"
        elif exp_norm == pred_norm:
            is_match = True
            kind = "correct"
            correct_count += 1
        elif pred_norm == "":
            is_match = False
            kind = "missing"
        else:
            is_match = False
            kind = "wrong"

        details[field] = {
            "expected": exp_raw,
            "predicted": pred_raw,
            "match": is_match,
            "kind": kind,
        }

    total_count = len(names)
    return {
        "fields": details,
        "correct_fields": correct_count,
        "total_fields": total_count,
        "exact_match": pipeline_ok and correct_count == total_count,
    }


def _pct(correct: int, total: int) -> float:
    return round((correct / total) * 100, 2) if total > 0 else 0.0


def evaluate_mode(
    samples: list[tuple[Path, Path]],
    preprocess: bool,
    psm: int = 3,
    out_dir: str | Path | None = None,
    case_sensitive: bool = False,
    runner: RunnerFn | None = None,
) -> dict[str, Any]:
    """Run extraction across all paired samples for one mode and compute accuracy."""
    run_pipeline = runner or process
    field_names = list(FIELDS.keys())
    per_field_correct = {field: 0 for field in field_names}

    sample_results: list[dict[str, Any]] = []
    exact_matches = 0
    correct_fields_total = 0
    fields_total = 0
    error_samples = 0

    for raw_path, label_path in samples:
        expected = json.loads(label_path.read_text(encoding="utf-8"))
        pipeline_result = run_pipeline(
            raw_path, preprocess=preprocess, psm=psm, out_dir=out_dir
        )
        pipeline_ok = pipeline_result.get("status") == "ok"
        if not pipeline_ok:
            error_samples += 1

        predicted = pipeline_result.get("fields") or {}
        comparison = compare_fields(
            expected=expected,
            predicted=predicted,
            field_names=field_names,
            case_sensitive=case_sensitive,
            pipeline_ok=pipeline_ok,
        )

        if comparison["exact_match"]:
            exact_matches += 1
        correct_fields_total += comparison["correct_fields"]
        fields_total += comparison["total_fields"]

        for field in field_names:
            if comparison["fields"][field]["match"]:
                per_field_correct[field] += 1

        sample_results.append(
            {
                "stem": raw_path.stem,
                "raw_file": str(raw_path),
                "label_file": str(label_path),
                "status": pipeline_result.get("status"),
                "error": pipeline_result.get("error"),
                "exact_match": comparison["exact_match"],
                "correct_fields": comparison["correct_fields"],
                "total_fields": comparison["total_fields"],
                "fields": comparison["fields"],
            }
        )

    total_samples = len(samples)
    per_field = {
        field: {
            "correct": per_field_correct[field],
            "total": total_samples,
            "accuracy": _pct(per_field_correct[field], total_samples),
        }
        for field in field_names
    }

    return {
        "preprocessed": preprocess,
        "total_samples": total_samples,
        "error_samples": error_samples,
        "exact_matches": exact_matches,
        "sample_accuracy": _pct(exact_matches, total_samples),
        "correct_fields": correct_fields_total,
        "total_fields": fields_total,
        "field_accuracy": _pct(correct_fields_total, fields_total),
        "per_field": per_field,
        "samples": sample_results,
    }


def evaluate_comparison(
    raw_dir: str | Path = REPO_ROOT / "data" / "raw",
    label_dir: str | Path = REPO_ROOT / "data" / "label",
    psm: int = 3,
    out_dir: str | Path | None = None,
    case_sensitive: bool = False,
    runner: RunnerFn | None = None,
) -> dict[str, Any]:
    """Evaluate baseline (no preprocessing) vs preprocessed extraction on the same dataset."""
    paired, unmatched_raw, unmatched_labels = discover_labelled_samples(raw_dir, label_dir)
    if not paired:
        raise ValueError(f"No paired raw/label samples found in {raw_dir} and {label_dir}")

    base_out = Path(out_dir) if out_dir else REPO_ROOT / "outputs" / "eval"
    baseline = evaluate_mode(
        paired,
        preprocess=False,
        psm=psm,
        out_dir=base_out / "baseline",
        case_sensitive=case_sensitive,
        runner=runner,
    )
    preprocessed = evaluate_mode(
        paired,
        preprocess=True,
        psm=psm,
        out_dir=base_out / "preprocessed",
        case_sensitive=case_sensitive,
        runner=runner,
    )

    per_field_delta = {
        field: {
            "before": baseline["per_field"][field]["accuracy"],
            "after": preprocessed["per_field"][field]["accuracy"],
            "delta": round(
                preprocessed["per_field"][field]["accuracy"]
                - baseline["per_field"][field]["accuracy"],
                2,
            ),
        }
        for field in FIELDS
    }

    sample_changes = [
        {
            "stem": base_s["stem"],
            "before_correct": base_s["correct_fields"],
            "after_correct": prep_s["correct_fields"],
            "total_fields": base_s["total_fields"],
            "delta_fields": prep_s["correct_fields"] - base_s["correct_fields"],
        }
        for base_s, prep_s in zip(baseline["samples"], preprocessed["samples"])
    ]

    return {
        "raw_dir": str(raw_dir),
        "label_dir": str(label_dir),
        "psm": psm,
        "case_sensitive": case_sensitive,
        "total_samples": len(paired),
        "unmatched_raw": [str(p) for p in unmatched_raw],
        "unmatched_labels": [str(p) for p in unmatched_labels],
        "baseline": baseline,
        "preprocessed": preprocessed,
        "comparison": {
            "field_accuracy_before": baseline["field_accuracy"],
            "field_accuracy_after": preprocessed["field_accuracy"],
            "field_accuracy_delta": round(
                preprocessed["field_accuracy"] - baseline["field_accuracy"], 2
            ),
            "sample_accuracy_before": baseline["sample_accuracy"],
            "sample_accuracy_after": preprocessed["sample_accuracy"],
            "sample_accuracy_delta": round(
                preprocessed["sample_accuracy"] - baseline["sample_accuracy"], 2
            ),
            "per_field": per_field_delta,
            "sample_changes": sample_changes,
        },
    }


def format_report(report: dict[str, Any]) -> str:
    """Format an evaluation comparison report as a readable CLI summary."""
    comp = report["comparison"]
    base = report["baseline"]
    prep = report["preprocessed"]

    lines = [
        "=== Nebula Evaluation Report ===",
        f"Samples evaluated : {report['total_samples']}",
        (
            f"Overall field acc : {comp['field_accuracy_before']:.2f}% -> "
            f"{comp['field_accuracy_after']:.2f}% "
            f"({comp['field_accuracy_delta']:+.2f} pp) "
            f"[{base['correct_fields']}/{base['total_fields']} -> "
            f"{prep['correct_fields']}/{prep['total_fields']}]"
        ),
        (
            f"Exact sample acc  : {comp['sample_accuracy_before']:.2f}% -> "
            f"{comp['sample_accuracy_after']:.2f}% "
            f"({comp['sample_accuracy_delta']:+.2f} pp) "
            f"[{base['exact_matches']}/{base['total_samples']} -> "
            f"{prep['exact_matches']}/{prep['total_samples']}]"
        ),
    ]

    if report["unmatched_raw"]:
        lines.append(
            f"Unmatched raw     : {', '.join(Path(p).name for p in report['unmatched_raw'])}"
        )
    if report["unmatched_labels"]:
        lines.append(
            f"Unmatched labels  : {', '.join(Path(p).name for p in report['unmatched_labels'])}"
        )

    lines.append("\nPer-field accuracy:")
    lines.append(f"{'Field':<16} {'Baseline':>10} {'Preprocessed':>14} {'Delta':>10}")
    for field, stats in comp["per_field"].items():
        lines.append(
            f"{field:<16} {stats['before']:>9.2f}% {stats['after']:>13.2f}% {stats['delta']:>+9.2f}%"
        )

    lines.append("\nPer-sample breakdown:")
    for base_s, prep_s in zip(base["samples"], prep["samples"]):
        delta = prep_s["correct_fields"] - base_s["correct_fields"]
        mismatches = [
            f"{k}({v['kind']}: exp={v['expected']!r}, got={v['predicted']!r})"
            for k, v in prep_s["fields"].items()
            if not v["match"]
        ]
        line = (
            f"- {base_s['stem']:<20} "
            f"{base_s['correct_fields']}/{base_s['total_fields']} -> "
            f"{prep_s['correct_fields']}/{prep_s['total_fields']} ({delta:+d})"
        )
        if prep_s["error"]:
            line += f" | ERROR: {prep_s['error']}"
        elif mismatches:
            line += f" | Mismatches: {'; '.join(mismatches)}"
        lines.append(line)

    return "\n".join(lines)
