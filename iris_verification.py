from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class IrisCheck:
    ok: bool
    reason: str


def basic_iris_quality_check(image_path: str) -> IrisCheck:
    """
    Optional OpenCV-based quality checks (best-effort).
    If OpenCV isn't available, we accept the capture.
    """
    try:
        import cv2  # type: ignore
    except Exception:
        return IrisCheck(True, "OpenCV not available; skipped quality checks.")

    try:
        img = cv2.imread(str(Path(image_path)))
        if img is None:
            return IrisCheck(False, "Could not read iris image.")
        h, w = img.shape[:2]
        if h < 200 or w < 200:
            return IrisCheck(False, "Iris image resolution too low.")
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        blur = cv2.Laplacian(gray, cv2.CV_64F).var()
        if blur < 40:
            return IrisCheck(False, "Iris image too blurry; recapture.")
        return IrisCheck(True, "Basic quality checks passed.")
    except Exception:
        return IrisCheck(True, "Quality checks skipped due to an error.")

