"""Stage 1: OpenCV image preprocessing for scanned marksheets."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import cv2
import numpy as np
import pytesseract

from core.models.tesseract import configure_tesseract


@dataclass
class PreprocessResult:
    raw_path: Path
    clean_path: Path
    blur_score: float
    is_blurry: bool
    rotation_deg: int
    skew_deg: float


def compute_blur_score(gray: np.ndarray) -> float:
    """Measure sharpness via Laplacian variance (lower = blurrier)."""
    return float(cv2.Laplacian(gray, cv2.CV_64F).var())


def to_gray_and_upscale(img: np.ndarray, target_min_width: int = 1000) -> np.ndarray:
    """Convert BGR image to grayscale and upscale small images."""
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    _, width = gray.shape[:2]
    if width < target_min_width:
        scale = target_min_width / width
        gray = cv2.resize(gray, None, fx=scale, fy=scale, interpolation=cv2.INTER_CUBIC)
    return gray


def fix_orientation(gray: np.ndarray, min_conf: float = 3.0) -> tuple[np.ndarray, int]:
    """Fix 90/180/270 degree rotation using Tesseract OSD."""
    configure_tesseract()
    try:
        osd = pytesseract.image_to_osd(gray, output_type=pytesseract.Output.DICT)
    except pytesseract.TesseractError:
        return gray, 0

    angle = osd.get("rotate", 0)
    conf = float(osd.get("orientation_conf", 0.0))
    if angle == 0 or conf < min_conf:
        return gray, 0

    rotate_map = {
        90: cv2.ROTATE_90_CLOCKWISE,
        180: cv2.ROTATE_180,
        270: cv2.ROTATE_90_COUNTERCLOCKWISE,
    }
    if angle in rotate_map:
        return cv2.rotate(gray, rotate_map[angle]), angle
    return gray, 0


def deskew(
    gray: np.ndarray,
    min_angle: float = 0.5,
    max_angle: float = 35.0,
    min_lines: int = 5,
) -> tuple[np.ndarray, float]:
    """Straighten tilted pages using the median angle of near-horizontal lines."""
    edges = cv2.Canny(gray, 50, 150)
    lines = cv2.HoughLinesP(
        edges, 1, np.pi / 180, threshold=100, minLineLength=150, maxLineGap=20
    )
    if lines is None:
        return gray, 0.0

    angles = []
    for x1, y1, x2, y2 in lines.reshape(-1, 4):
        angle = np.degrees(np.arctan2(y2 - y1, x2 - x1))
        if -max_angle < angle < max_angle:
            angles.append(angle)

    if len(angles) < min_lines:
        return gray, 0.0

    skew_angle = float(np.median(angles))
    if abs(skew_angle) < min_angle:
        return gray, 0.0

    h, w = gray.shape[:2]
    matrix = cv2.getRotationMatrix2D((w // 2, h // 2), skew_angle, 1.0)
    rotated = cv2.warpAffine(
        gray,
        matrix,
        (w, h),
        flags=cv2.INTER_CUBIC,
        borderMode=cv2.BORDER_REPLICATE,
    )
    return rotated, skew_angle


def normalize_background(gray: np.ndarray, sigma: float = 35.0) -> np.ndarray:
    """Remove shadows, low lighting, and creases via Gaussian illumination division."""
    background = cv2.GaussianBlur(gray, (0, 0), sigmaX=sigma)
    return cv2.divide(gray, background, scale=255)


def preprocess_image(
    input_path: str | Path,
    out_dir: str | Path = "outputs",
    target_min_width: int = 1000,
    blur_threshold: float = 200.0,
) -> PreprocessResult:
    """Clean an image without modifying the original and return metadata."""
    src = Path(input_path)
    if not src.is_file():
        raise FileNotFoundError(f"Image not found: {src}")

    img = cv2.imread(str(src))
    if img is None:
        raise ValueError(f"Could not decode image: {src}")

    dest = Path(out_dir)
    dest.mkdir(parents=True, exist_ok=True)

    raw_path = dest / f"{src.stem}_raw.png"
    cv2.imwrite(str(raw_path), img)

    raw_gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    blur_score = compute_blur_score(raw_gray)

    clean = to_gray_and_upscale(img, target_min_width=target_min_width)
    clean, rotation_deg = fix_orientation(clean)
    clean, skew_deg = deskew(clean)
    clean = normalize_background(clean)

    clean_path = dest / f"{src.stem}_clean.png"
    cv2.imwrite(str(clean_path), clean)

    return PreprocessResult(
        raw_path=raw_path,
        clean_path=clean_path,
        blur_score=blur_score,
        is_blurry=blur_score < blur_threshold,
        rotation_deg=rotation_deg,
        skew_deg=skew_deg,
    )
