"""Debug visualization for Phase 1.2 player detections (never mutates source frames)."""

from __future__ import annotations

import cv2
import numpy as np

from phaselab.models.detection.schemas import FrameDetections


def draw_detections(
    frame_bgr: np.ndarray,
    frame_detections: FrameDetections,
    *,
    color: tuple[int, int, int] = (0, 255, 0),
    thickness: int = 2,
) -> np.ndarray:
    """Return a copy of frame_bgr with bounding boxes and confidence labels drawn."""
    canvas = frame_bgr.copy()
    for det in frame_detections.detections:
        x1 = int(round(det.bbox.x1))
        y1 = int(round(det.bbox.y1))
        x2 = int(round(det.bbox.x2))
        y2 = int(round(det.bbox.y2))
        cv2.rectangle(canvas, (x1, y1), (x2, y2), color, thickness)
        label = f"{det.class_name} {det.confidence:.2f}"
        cv2.putText(
            canvas,
            label,
            (x1, max(12, y1 - 6)),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.5,
            color,
            1,
            cv2.LINE_AA,
        )
    return canvas
