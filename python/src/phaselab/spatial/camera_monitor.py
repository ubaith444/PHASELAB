"""2.3 Dynamic Camera Handling: shot transitions, drift invalidation, validity intervals."""

from __future__ import annotations

from dataclasses import dataclass

import cv2
import numpy as np


@dataclass
class CalibrationInterval:
    """Validity interval for a specific calibration_id."""

    calibration_id: str
    start_frame: int
    end_frame: int
    is_valid: bool = True
    invalidation_reason: str | None = None


def detect_shot_transition(
    prev_frame_bgr: np.ndarray,
    curr_frame_bgr: np.ndarray,
    hist_corr_threshold: float = 0.70,
) -> bool:
    """Detect abrupt shot cuts using HSV histogram correlation."""
    h1 = cv2.calcHist([cv2.cvtColor(prev_frame_bgr, cv2.COLOR_BGR2HSV)], [0, 1], None, [16, 16], [0, 180, 0, 256])
    h2 = cv2.calcHist([cv2.cvtColor(curr_frame_bgr, cv2.COLOR_BGR2HSV)], [0, 1], None, [16, 16], [0, 180, 0, 256])
    cv2.normalize(h1, h1)
    cv2.normalize(h2, h2)
    corr = float(cv2.compareHist(h1, h2, cv2.HISTCMP_CORREL))
    return corr < hist_corr_threshold
