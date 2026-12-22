"""Unit tests for the evaluation module."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from core.evaluate import (
    compare_fields,
    discover_labelled_samples,
    evaluate_comparison,
    format_report,
    normalize_value,
)


def test_normalize_value_handles_none_whitespace_and_case() -> None:
    assert normalize_value(None) == ""
    assert normalize_value("  Riya   Sharma \n") == "riya sharma"
    assert normalize_value("PASS", case_sensitive=True) == "PASS"


def test_discover_labelled_samples_pairs_and_reports_unmatched(tmp_path) -> None:
    raw_dir = tmp_path / "raw"
    label_dir = tmp_path / "label"
    raw_dir.mkdir()
    label_dir.mkdir()

    (raw_dir / ".gitkeep").write_text("", encoding="utf-8")
    (raw_dir / "ms_01.jpeg").write_bytes(b"a")
    (raw_dir / "ms_unlabelled.png").write_bytes(b"b")
    (label_dir / "ms_01.json").write_text("{}", encoding="utf-8")
    (label_dir / "orphan.json").write_text("{}", encoding="utf-8")

    paired, unmatched_raw, unmatched_labels = discover_labelled_samples(raw_dir, label_dir)
    assert [(r.name, l.name) for r, l in paired] == [("ms_01.jpeg", "ms_01.json")]
    assert [p.name for p in unmatched_raw] == ["ms_unlabelled.png"]
    assert [p.name for p in unmatched_labels] == ["orphan.json"]


def test_compare_fields_counts_missing_wrong_and_errors() -> None:
    expected = {
        "student_name": "Simran Kaur",
        "roll_no": "2203210",
        "total_marks": "",
        "result_status": "FAIL",
    }
    predicted = {
        "student_name": "Simran Kaur",
        "roll_no": None,
        "total_marks": None,
        "result_status": "PASS",
    }

    res = compare_fields(expected, predicted)
    assert res["correct_fields"] == 2  # student_name + empty total_marks
    assert res["total_fields"] == 4
    assert res["exact_match"] is False
    assert res["fields"]["roll_no"]["kind"] == "missing"
    assert res["fields"]["result_status"]["kind"] == "wrong"

    errored = compare_fields(expected, predicted, pipeline_ok=False)
    assert errored["correct_fields"] == 0
    assert errored["exact_match"] is False


def test_evaluate_comparison_computes_baseline_vs_preprocessed(tmp_path) -> None:
    raw_dir = tmp_path / "raw"
    label_dir = tmp_path / "label"
    raw_dir.mkdir()
    label_dir.mkdir()

    samples = {
        "s1": {
            "student_name": "Riya Sharma",
            "roll_no": "2307654",
            "total_marks": "442",
            "result_status": "PASS",
        },
        "s2": {
            "student_name": "Aman Verma",
            "roll_no": "2301128",
            "total_marks": "315",
            "result_status": "PASS",
        },
    }
    for stem, label in samples.items():
        (raw_dir / f"{stem}.jpeg").write_bytes(b"img")
        (label_dir / f"{stem}.json").write_text(json.dumps(label), encoding="utf-8")

    def fake_runner(path: Path, preprocess: bool = True, psm: int = 3, out_dir=None):
        stem = path.stem
        if not preprocess and stem == "s2":
            # Baseline fails completely on noisy s2
            return {
                "status": "ok",
                "fields": {
                    "student_name": None,
                    "roll_no": None,
                    "total_marks": None,
                    "result_status": None,
                },
                "error": None,
            }
        return {"status": "ok", "fields": samples[stem], "error": None}

    report = evaluate_comparison(
        raw_dir=raw_dir,
        label_dir=label_dir,
        out_dir=tmp_path / "out",
        runner=fake_runner,
    )

    assert report["baseline"]["field_accuracy"] == 50.0
    assert report["preprocessed"]["field_accuracy"] == 100.0
    assert report["comparison"]["field_accuracy_delta"] == 50.0
    assert report["baseline"]["sample_accuracy"] == 50.0
    assert report["preprocessed"]["sample_accuracy"] == 100.0

    summary = format_report(report)
    assert "50.00% -> 100.00%" in summary


def test_evaluate_comparison_raises_when_no_paired_samples(tmp_path) -> None:
    raw_dir = tmp_path / "raw"
    label_dir = tmp_path / "label"
    raw_dir.mkdir()
    label_dir.mkdir()

    with pytest.raises(ValueError):
        evaluate_comparison(raw_dir=raw_dir, label_dir=label_dir)
