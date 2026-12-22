"""Edge-case and integration tests for pipeline.py."""

from __future__ import annotations

import pipeline
from schemas.marksheet import FIELDS


def test_process_missing_file_returns_error(tmp_path) -> None:
    res = pipeline.process(tmp_path / "missing.jpeg", preprocess=False)
    assert res["status"] == "error"
    assert "not found" in res["error"].lower()
    assert res["fields"] == {k: None for k in FIELDS}


def test_process_empty_file_returns_error(tmp_path) -> None:
    empty_img = tmp_path / "empty.jpeg"
    empty_img.write_bytes(b"")

    res = pipeline.process(empty_img, preprocess=True, out_dir=tmp_path / "out")
    assert res["status"] == "error"
    assert "empty" in res["error"].lower()
    assert res["fields"] == {k: None for k in FIELDS}


def test_process_unsupported_extension_returns_error(tmp_path) -> None:
    txt = tmp_path / "notes.txt"
    txt.write_text("hello", encoding="utf-8")

    res = pipeline.process(txt, preprocess=False)
    assert res["status"] == "error"
    assert "unsupported" in res["error"].lower()


def test_process_corrupted_image_returns_error(tmp_path) -> None:
    bad_img = tmp_path / "broken.png"
    bad_img.write_bytes(b"\x89PNG\r\n\x1a\nGARBAGE_BYTES")

    res_prep = pipeline.process(bad_img, preprocess=True, out_dir=tmp_path / "out")
    assert res_prep["status"] == "error"
    assert res_prep["error"] is not None

    res_base = pipeline.process(bad_img, preprocess=False, out_dir=tmp_path / "out")
    assert res_base["status"] == "error"
    assert res_base["error"] is not None


def test_process_corrupted_pdf_returns_error(tmp_path) -> None:
    bad_pdf = tmp_path / "broken.pdf"
    bad_pdf.write_bytes(b"%PDF-1.4\ncorrupted-content")

    res = pipeline.process(bad_pdf, preprocess=False, out_dir=tmp_path / "out")
    assert res["status"] == "error"
    assert res["error"] is not None


def test_process_directory_ignores_hidden_and_unsupported_files(
    monkeypatch, tmp_path
) -> None:
    (tmp_path / ".gitkeep").write_text("", encoding="utf-8")
    (tmp_path / "readme.txt").write_text("ignore", encoding="utf-8")
    (tmp_path / "a.jpeg").write_bytes(b"img-a")
    (tmp_path / "b.png").write_bytes(b"img-b")

    seen: list[str] = []

    def fake_process(path, preprocess=True, psm=3, out_dir=None):
        seen.append(path.name)
        return {"status": "ok", "input_file": str(path), "fields": {}}

    monkeypatch.setattr(pipeline, "process", fake_process)
    results = pipeline.process_directory(tmp_path, preprocess=False)

    assert len(results) == 2
    assert seen == ["a.jpeg", "b.png"]
