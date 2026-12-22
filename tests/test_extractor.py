"""Unit tests for regex field extraction."""

from __future__ import annotations

from inputs import extractor
from schemas.marksheet import FIELDS


def test_find_field_matches_all_marksheet_fields() -> None:
    ocr_text = (
        "UNIVERSITY MARKSHEET\n"
        "Name: Riya Sharma\n"
        "Roll No. = 2307654\n"
        "Total Marks: 442\n"
        "Result Status: PASS\n"
    )
    assert extractor.find_field(FIELDS["student_name"], ocr_text) == "Riya Sharma"
    assert extractor.find_field(FIELDS["roll_no"], ocr_text) == "2307654"
    assert extractor.find_field(FIELDS["total_marks"], ocr_text) == "442"
    assert extractor.find_field(FIELDS["result_status"], ocr_text) == "PASS"


def test_find_field_case_insensitive_and_missing() -> None:
    ocr_text = "Name - Simran Kaur\nRoll Number: 2203210\nResult: fail\n"
    assert extractor.find_field(FIELDS["student_name"], ocr_text) == "Simran Kaur"
    assert extractor.find_field(FIELDS["roll_no"], ocr_text) == "2203210"
    assert extractor.find_field(FIELDS["total_marks"], ocr_text) is None
    assert extractor.find_field(FIELDS["result_status"], ocr_text) == "fail"


def test_extract_fields_uses_extract_text(monkeypatch, tmp_path) -> None:
    fake_img = tmp_path / "dummy.png"
    fake_img.write_bytes(b"placeholder")

    sample_text = "Name: Arjun Mehta\nRoll No: 24BCE1023\nTotal: 459\nResult: PASS\n"
    monkeypatch.setattr(extractor, "extract_text", lambda path, psm=3: sample_text)

    result = extractor.extract_fields(fake_img, FIELDS, psm=6)
    assert result == {
        "student_name": "Arjun Mehta",
        "roll_no": "24BCE1023",
        "total_marks": "459",
        "result_status": "PASS",
    }
