"""Unit tests for OpenCV preprocessing helpers."""

from __future__ import annotations

import cv2
import numpy as np
import pytest

from core import preprocess


def test_compute_blur_score_distinguishes_sharp_and_blurry() -> None:
    sharp = np.zeros((200, 200), dtype=np.uint8)
    cv2.putText(sharp, "MARKSHEET", (10, 110), cv2.FONT_HERSHEY_SIMPLEX, 1.0, 255, 2)
    blurry = cv2.GaussianBlur(sharp, (15, 15), 5.0)

    assert preprocess.compute_blur_score(sharp) > preprocess.compute_blur_score(blurry)


def test_to_gray_and_upscale_resizes_small_image() -> None:
    small_bgr = np.full((100, 250, 3), 200, dtype=np.uint8)
    gray = preprocess.to_gray_and_upscale(small_bgr, target_min_width=1000)

    assert gray.ndim == 2
    assert gray.shape[1] == 1000
    assert gray.shape[0] == 400


def test_normalize_background_preserves_dimensions() -> None:
    gray = np.full((120, 160), 180, dtype=np.uint8)
    normalized = preprocess.normalize_background(gray)
    assert normalized.shape == gray.shape
    assert normalized.dtype == np.uint8


def test_preprocess_image_preserves_original_and_writes_outputs(
    monkeypatch, tmp_path
) -> None:
    img = np.full((200, 400, 3), 255, dtype=np.uint8)
    cv2.putText(img, "Name: Test", (20, 100), cv2.FONT_HERSHEY_SIMPLEX, 1.0, (0, 0, 0), 2)

    src = tmp_path / "sample.png"
    assert cv2.imwrite(str(src), img)
    original_bytes = src.read_bytes()

    monkeypatch.setattr(preprocess, "fix_orientation", lambda g: (g, 0))

    out_dir = tmp_path / "outputs"
    result = preprocess.preprocess_image(src, out_dir=out_dir)

    assert src.read_bytes() == original_bytes
    assert result.raw_path.is_file()
    assert result.clean_path.is_file()
    assert result.rotation_deg == 0


def test_preprocess_image_raises_on_missing_or_corrupt_file(tmp_path) -> None:
    with pytest.raises(FileNotFoundError):
        preprocess.preprocess_image(tmp_path / "does_not_exist.png")

    corrupt = tmp_path / "corrupt.jpg"
    corrupt.write_bytes(b"not-a-valid-jpeg")
    with pytest.raises(ValueError):
        preprocess.preprocess_image(corrupt, out_dir=tmp_path / "out")
