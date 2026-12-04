"""Ground-truth evaluation metrics (Precision, Recall, F1, mAP@50, mAP@50-95)."""

from __future__ import annotations

from typing import Any

from phaselab.core.detection.ball.contracts import (
    BallBoundingBox,
    BallFrameObservation,
    BallObservationStatus,
)
from phaselab.core.detection.ball.evaluation.matching import match_prediction_to_gt
from phaselab.core.detection.ball.evaluation.size_analysis import BallSizeGroup, classify_ball_size
from phaselab.datasets.ball_annotation_protocol import BallAnnotationRecord, BallVisibility

_COCO_IOU_THRESHOLDS = [round(0.5 + 0.05 * i, 2) for i in range(10)]
_NON_VISIBLE_GT = {
    BallVisibility.FULLY_OCCLUDED,
    BallVisibility.OUT_OF_FRAME,
    BallVisibility.AMBIGUOUS,
}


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


def _ap_at_iou(
    pairs: list[tuple[BallFrameObservation, BallAnnotationRecord]],
    iou_thresh: float,
) -> float | None:
    scored: list[tuple[float, bool]] = []
    total_gt = 0
    for obs, gt in pairs:
        gt_bbox = _to_ball_bbox(gt) if gt.visibility not in _NON_VISIBLE_GT else None
        if gt_bbox is not None:
            total_gt += 1
        if obs.status == BallObservationStatus.DETECTED and obs.selected_bbox is not None and obs.confidence is not None:
            m = match_prediction_to_gt(obs.selected_bbox, gt_bbox, iou_threshold=iou_thresh)
            scored.append((obs.confidence, m.matched))

    if total_gt == 0:
        return None
    if not scored:
        return 0.0

    scored.sort(key=lambda x: x[0], reverse=True)
    tp_cum = 0
    fp_cum = 0
    precisions: list[float] = []
    recalls: list[float] = []
    for _, is_tp in scored:
        if is_tp:
            tp_cum += 1
        else:
            fp_cum += 1
        precisions.append(tp_cum / (tp_cum + fp_cum))
        recalls.append(tp_cum / total_gt)

    # 11-point / monotonic envelope AP
    ap = 0.0
    prev_r = 0.0
    for r, p in zip(recalls, precisions):
        ap += (r - prev_r) * p
        prev_r = r
    return round(ap, 4)


def compute_evaluation_metrics(
    observations: list[BallFrameObservation],
    annotations: list[BallAnnotationRecord],
    iou_threshold: float = 0.5,
    max_centre_distance_px: float | None = None,
) -> dict[str, Any]:
    """Compute Phase 1.3.8 evaluation metrics on paired observations and annotations."""
    gt_by_key = {(a.video_id, a.frame_index): a for a in annotations}
    valid_pairs: list[tuple[BallFrameObservation, BallAnnotationRecord]] = []
    excluded_count = 0

    for obs in observations:
        gt = gt_by_key.get((obs.video_id, obs.frame_index))
        if (
            gt is None
            or gt.visibility == BallVisibility.UNUSABLE_FRAME
            or obs.status == BallObservationStatus.INVALID_FRAME
        ):
            excluded_count += 1
            continue
        valid_pairs.append((obs, gt))

    tp = fp = fn = 0
    small_tp = small_fn = 0
    ious: list[float] = []
    dists: list[float] = []

    for obs, gt in valid_pairs:
        is_visible_gt = gt.visibility not in _NON_VISIBLE_GT and gt.bbox is not None
        gt_bbox = _to_ball_bbox(gt) if is_visible_gt else None
        pred_bbox = obs.selected_bbox if obs.status == BallObservationStatus.DETECTED else None

        if gt_bbox is not None and pred_bbox is not None:
            m = match_prediction_to_gt(pred_bbox, gt_bbox, iou_threshold, max_centre_distance_px)
            if m.matched:
                tp += 1
                if m.iou is not None:
                    ious.append(m.iou)
                if m.centre_distance_px is not None:
                    dists.append(m.centre_distance_px)
                if gt.bbox is not None and classify_ball_size(gt.bbox) == BallSizeGroup.SMALL:
                    small_tp += 1
            else:
                fp += 1
                fn += 1
                if gt.bbox is not None and classify_ball_size(gt.bbox) == BallSizeGroup.SMALL:
                    small_fn += 1
        elif gt_bbox is not None and pred_bbox is None:
            fn += 1
            if gt.bbox is not None and classify_ball_size(gt.bbox) == BallSizeGroup.SMALL:
                small_fn += 1
        elif gt_bbox is None and pred_bbox is not None:
            fp += 1

    n = len(valid_pairs)
    precision = round(tp / (tp + fp), 4) if (tp + fp) > 0 else None
    recall = round(tp / (tp + fn), 4) if (tp + fn) > 0 else None
    f1 = (
        round(2 * precision * recall / (precision + recall), 4)
        if precision is not None and recall is not None and (precision + recall) > 0
        else None
    )
    small_recall = round(small_tp / (small_tp + small_fn), 4) if (small_tp + small_fn) > 0 else None
    map50 = _ap_at_iou(valid_pairs, 0.5)
    aps = [ap for t in _COCO_IOU_THRESHOLDS if (ap := _ap_at_iou(valid_pairs, t)) is not None]
    map50_95 = round(sum(aps) / len(aps), 4) if aps else None

    return {
        "evaluated_frames": n,
        "excluded_frames": excluded_count,
        "tp": tp,
        "fp": fp,
        "fn": fn,
        "precision": precision,
        "recall": recall,
        "f1": f1,
        "map50": map50,
        "map50_95": map50_95,
        "small_ball_recall": small_recall,
        "fp_per_frame": round(fp / n, 4) if n > 0 else None,
        "mean_iou": round(sum(ious) / len(ious), 4) if ious else None,
        "mean_centre_distance_px": round(sum(dists) / len(dists), 4) if dists else None,
    }
