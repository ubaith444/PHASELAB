"""Postprocessing, filtering, and validation for raw YOLO detections."""

from __future__ import annotations

import math
import uuid
from dataclasses import dataclass

from phaselab.models.detection.geometry import restore_box_coordinates
from phaselab.models.detection.schemas import BoundingBox, PlayerDetection
from phaselab.video.preprocessing.contracts import SpatialTransform


@dataclass(frozen=True, slots=True)
class RawDetectionRecord:
    """Raw detection tuple extracted from model output before restoration."""

    x1: float
    y1: float
    x2: float
    y2: float
    confidence: float
    class_id: int


def filter_and_restore_detections(
    raw_records: list[RawDetectionRecord],
    *,
    transform: SpatialTransform,
    target_classes: tuple[int, ...],
    conf_threshold: float,
    max_detections: int,
    video_id: str,
    job_id: str,
    frame_index: int,
    timestamp_sec: float | None,
) -> list[PlayerDetection]:
    """Filter raw detections by class/confidence, restore coordinates, and validate."""
    candidates: list[PlayerDetection] = []

    for rec in raw_records:
        if rec.class_id not in target_classes:
            continue
        if not math.isfinite(rec.confidence) or rec.confidence < conf_threshold:
            continue
        if not all(math.isfinite(c) for c in (rec.x1, rec.y1, rec.x2, rec.y2)):
            continue

        ox1, oy1, ox2, oy2 = restore_box_coordinates(
            rec.x1, rec.y1, rec.x2, rec.y2, transform
        )

        # Reject degenerate boxes after clipping/restoration
        if ox2 <= ox1 or oy2 <= oy1:
            continue

        bbox = BoundingBox(x1=ox1, y1=oy1, x2=ox2, y2=oy2)
        candidates.append(
            PlayerDetection(
                detection_id=str(uuid.uuid4()),
                frame_index=frame_index,
                timestamp_sec=timestamp_sec,
                class_id=rec.class_id,
                class_name="person",
                confidence=min(1.0, max(0.0, float(rec.confidence))),
                bbox=bbox,
                video_id=video_id,
                job_id=job_id,
                track_id=None,
                player_id=None,
            )
        )

    candidates.sort(key=lambda d: d.confidence, reverse=True)
    return candidates[:max_detections]
