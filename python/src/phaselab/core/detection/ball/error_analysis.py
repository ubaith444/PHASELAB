"""Phase 1.3.6: Motion blur, occlusion, and false-positive evaluation."""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from typing import Any

from phaselab.core.detection.ball.contracts import (
    BallBoundingBox,
    BallFrameObservation,
    BallObservationStatus,
)
from phaselab.core.detection.ball.small_object_experiments import compute_iou
from phaselab.datasets.ball_annotation_protocol import (
    BallAnnotationRecord,
    BallVisibility,
)


@dataclass(frozen=True)
class CategoryMetrics:
    """Precision, recall, F1, FP/frame, and FN for a slice of frames."""

    sample_count: int
    tp: int
    fp: int
    fn: int
    precision: float | None
    recall: float | None
    f1: float | None
    fp_per_frame: float | None


def _safe_div(num: float, den: float) -> float | None:
    return round(num / den, 4) if den > 0 else None


def _to_ball_bbox(gt: BallAnnotationRecord) -> BallBoundingBox | None:
    if gt.bbox is None or gt.centre_x is None or gt.centre_y is None:
        return None
    return BallBoundingBox(
        x1=gt.bbox.x1,
        y1=gt.bbox.y1,
        x2=gt.bbox.x2,
        y2=gt.bbox.y2,
        centre_x=gt.centre_x,
        centre_y=gt.centre_y,
    )


def _compute_metrics(records: list[tuple[int, int, int]]) -> CategoryMetrics:
    tp = sum(r[0] for r in records)
    fp = sum(r[1] for r in records)
    fn = sum(r[2] for r in records)
    n = len(records)
    prec = _safe_div(tp, tp + fp)
    rec = _safe_div(tp, tp + fn)
    f1 = (
        round(2 * prec * rec / (prec + rec), 4)
        if prec is not None and rec is not None and (prec + rec) > 0
        else None
    )
    return CategoryMetrics(
        sample_count=n,
        tp=tp,
        fp=fp,
        fn=fn,
        precision=prec,
        recall=rec,
        f1=f1,
        fp_per_frame=_safe_div(fp, n),
    )


def evaluate_observations(
    observations: list[BallFrameObservation],
    annotations: list[BallAnnotationRecord],
    iou_threshold: float = 0.5,
) -> dict[str, Any]:
    """Evaluate frame-level observations against reviewed ground-truth annotations."""
    gt_by_key = {(a.video_id, a.frame_index): a for a in annotations}

    overall: list[tuple[int, int, int]] = []
    by_blur: dict[str, list[tuple[int, int, int]]] = defaultdict(list)
    by_visibility: dict[str, list[tuple[int, int, int]]] = defaultdict(list)
    by_match: dict[str, list[tuple[int, int, int]]] = defaultdict(list)
    confidences: list[float] = []
    excluded_count = 0
    false_positives: list[dict[str, Any]] = []
    missed_detections: list[dict[str, Any]] = []

    for obs in observations:
        gt = gt_by_key.get((obs.video_id, obs.frame_index))
        if gt is None or gt.visibility == BallVisibility.UNUSABLE_FRAME or obs.status == BallObservationStatus.INVALID_FRAME:
            excluded_count += 1
            continue

        gt_bbox = _to_ball_bbox(gt)
        pred_bbox = obs.selected_bbox if obs.status == BallObservationStatus.DETECTED else None
        if obs.confidence is not None:
            confidences.append(obs.confidence)

        tp = fp = fn = 0
        if gt_bbox is not None and pred_bbox is not None:
            if compute_iou(gt_bbox, pred_bbox) >= iou_threshold:
                tp = 1
            else:
                fp = 1
                fn = 1
        elif gt_bbox is not None and pred_bbox is None:
            fn = 1
        elif gt_bbox is None and pred_bbox is not None:
            fp = 1

        if fp > 0:
            false_positives.append(
                {
                    "video_id": obs.video_id,
                    "match_id": gt.match_id,
                    "frame_index": obs.frame_index,
                    "pts": obs.pts,
                    "confidence": obs.confidence,
                    "gt_visibility": gt.visibility.value,
                }
            )
        if fn > 0:
            missed_detections.append(
                {
                    "video_id": obs.video_id,
                    "match_id": gt.match_id,
                    "frame_index": obs.frame_index,
                    "pts": obs.pts,
                    "obs_status": obs.status.value,
                    "gt_visibility": gt.visibility.value,
                    "gt_blur": gt.blur_level.value,
                }
            )

        triple = (tp, fp, fn)
        overall.append(triple)
        by_blur[gt.blur_level.value].append(triple)
        by_visibility[gt.visibility.value].append(triple)
        by_match[gt.match_id].append(triple)

    return {
        "evaluated_count": len(overall),
        "excluded_count": excluded_count,
        "overall": _compute_metrics(overall).__dict__,
        "by_blur": {k: _compute_metrics(v).__dict__ for k, v in by_blur.items()},
        "by_visibility": {k: _compute_metrics(v).__dict__ for k, v in by_visibility.items()},
        "by_match": {k: _compute_metrics(v).__dict__ for k, v in by_match.items()},
        "confidence_count": len(confidences),
        "false_positives": false_positives,
        "missed_detections": missed_detections,
    }
