"""One-to-one prediction-to-ground-truth matching for ball detection."""

from __future__ import annotations

import math
from dataclasses import dataclass

from phaselab.core.detection.ball.contracts import BallBoundingBox
from phaselab.core.detection.ball.small_object_experiments import compute_iou


@dataclass(frozen=True)
class MatchResult:
    """Result of one-to-one matching on a single frame."""

    matched: bool
    iou: float | None
    centre_distance_px: float | None


def compute_centre_distance(a: BallBoundingBox, b: BallBoundingBox) -> float:
    """Euclidean distance in pixels between two bounding-box centres."""
    return math.hypot(a.centre_x - b.centre_x, a.centre_y - b.centre_y)


def match_prediction_to_gt(
    pred_bbox: BallBoundingBox | None,
    gt_bbox: BallBoundingBox | None,
    iou_threshold: float = 0.5,
    max_centre_distance_px: float | None = None,
) -> MatchResult:
    """Match a single frame's selected prediction to ground truth (one-to-one)."""
    if pred_bbox is None or gt_bbox is None:
        return MatchResult(matched=False, iou=None, centre_distance_px=None)

    iou = compute_iou(pred_bbox, gt_bbox)
    dist = compute_centre_distance(pred_bbox, gt_bbox)
    iou_ok = iou >= iou_threshold
    dist_ok = max_centre_distance_px is None or dist <= max_centre_distance_px
    return MatchResult(matched=iou_ok and dist_ok, iou=round(iou, 4), centre_distance_px=round(dist, 4))
