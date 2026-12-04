"""Detection evaluation metrics (Precision, Recall, F1, mAP50, mAP50-95, AP_small)."""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum

from pydantic import BaseModel, Field

from phaselab.models.detection.schemas import BoundingBox, PlayerDetection


class CameraCondition(StrEnum):
    """Football camera/scene conditions for stratified evaluation."""

    WIDE_ANGLE = "wide_angle"
    DISTANT_SMALL = "distant_small"
    CROWDED = "crowded"
    OCCLUSION = "occlusion"
    MOTION_BLUR = "motion_blur"
    DIFFICULT_LIGHTING = "difficult_lighting"
    CLOSE_UP = "close_up"
    CAMERA_ANGLE = "camera_angle"


@dataclass(frozen=True, slots=True)
class GroundTruthBox:
    """Single ground-truth person annotation in original-frame pixel coordinates."""

    frame_index: int
    bbox: BoundingBox
    condition: CameraCondition | None = None

    @property
    def area(self) -> float:
        return (self.bbox.x2 - self.bbox.x1) * (self.bbox.y2 - self.bbox.y1)


class DetectionMetrics(BaseModel):
    """Standard object detection evaluation metrics."""

    precision: float = Field(ge=0.0, le=1.0)
    recall: float = Field(ge=0.0, le=1.0)
    f1_score: float = Field(ge=0.0, le=1.0)
    map50: float = Field(ge=0.0, le=1.0)
    map50_95: float = Field(ge=0.0, le=1.0)
    ap_small: float = Field(ge=0.0, le=1.0)
    true_positives: int = Field(ge=0)
    false_positives: int = Field(ge=0)
    false_negatives: int = Field(ge=0)


def compute_iou(a: BoundingBox, b: BoundingBox) -> float:
    """Compute Intersection-over-Union between two BoundingBoxes."""
    ix1 = max(a.x1, b.x1)
    iy1 = max(a.y1, b.y1)
    ix2 = min(a.x2, b.x2)
    iy2 = min(a.y2, b.y2)
    inter_w = max(0.0, ix2 - ix1)
    inter_h = max(0.0, iy2 - iy1)
    inter = inter_w * inter_h
    if inter <= 0.0:
        return 0.0
    area_a = (a.x2 - a.x1) * (a.y2 - a.y1)
    area_b = (b.x2 - b.x1) * (b.y2 - b.y1)
    union = area_a + area_b - inter
    return inter / union if union > 0.0 else 0.0


def _compute_ap_at_iou(
    predictions: list[PlayerDetection],
    ground_truths: list[GroundTruthBox],
    iou_threshold: float,
) -> tuple[float, int, int, int]:
    """Compute Average Precision (all-point interpolation) and TP/FP/FN at one IoU."""
    if not ground_truths and not predictions:
        return 1.0, 0, 0, 0
    if not ground_truths:
        return 0.0, 0, len(predictions), 0
    if not predictions:
        return 0.0, 0, 0, len(ground_truths)

    sorted_preds = sorted(predictions, key=lambda p: p.confidence, reverse=True)
    gt_by_frame: dict[int, list[tuple[int, GroundTruthBox]]] = {}
    for idx, gt in enumerate(ground_truths):
        gt_by_frame.setdefault(gt.frame_index, []).append((idx, gt))

    matched_gt: set[int] = set()
    tp_flags: list[int] = []
    fp_flags: list[int] = []

    for pred in sorted_preds:
        best_iou = 0.0
        best_gt_idx = -1
        for gt_idx, gt in gt_by_frame.get(pred.frame_index, []):
            if gt_idx in matched_gt:
                continue
            iou = compute_iou(pred.bbox, gt.bbox)
            if iou >= iou_threshold and iou > best_iou:
                best_iou = iou
                best_gt_idx = gt_idx
        if best_gt_idx >= 0:
            matched_gt.add(best_gt_idx)
            tp_flags.append(1)
            fp_flags.append(0)
        else:
            tp_flags.append(0)
            fp_flags.append(1)

    tp_cum = 0
    fp_cum = 0
    precisions: list[float] = []
    recalls: list[float] = []
    total_gt = len(ground_truths)

    for tp, fp in zip(tp_flags, fp_flags):
        tp_cum += tp
        fp_cum += fp
        precisions.append(tp_cum / (tp_cum + fp_cum))
        recalls.append(tp_cum / total_gt)

    # 11-point / monotonic envelope AP
    mrec = [0.0, *recalls, 1.0]
    mpre = [0.0, *precisions, 0.0]
    for i in range(len(mpre) - 2, -1, -1):
        mpre[i] = max(mpre[i], mpre[i + 1])

    ap = 0.0
    for i in range(1, len(mrec)):
        if mrec[i] != mrec[i - 1]:
            ap += (mrec[i] - mrec[i - 1]) * mpre[i]

    tp_total = sum(tp_flags)
    fp_total = sum(fp_flags)
    fn_total = total_gt - tp_total
    return ap, tp_total, fp_total, fn_total


def evaluate_detections(
    predictions: list[PlayerDetection],
    ground_truths: list[GroundTruthBox],
) -> DetectionMetrics:
    """Compute Precision, Recall, F1, mAP50, mAP50-95, and AP_small."""
    ap50, tp, fp, fn = _compute_ap_at_iou(predictions, ground_truths, 0.50)
    precision = tp / (tp + fp) if (tp + fp) > 0 else 0.0
    recall = tp / (tp + fn) if (tp + fn) > 0 else 0.0
    f1 = (2 * precision * recall / (precision + recall)) if (precision + recall) > 0 else 0.0

    iou_levels = [0.50 + 0.05 * k for k in range(10)]
    aps = [_compute_ap_at_iou(predictions, ground_truths, thr)[0] for thr in iou_levels]
    map50_95 = sum(aps) / len(aps)

    small_gts = [gt for gt in ground_truths if gt.area < 32.0 * 32.0]
    ap_small = _compute_ap_at_iou(predictions, small_gts, 0.50)[0] if small_gts else 0.0

    return DetectionMetrics(
        precision=round(precision, 6),
        recall=round(recall, 6),
        f1_score=round(f1, 6),
        map50=round(ap50, 6),
        map50_95=round(map50_95, 6),
        ap_small=round(ap_small, 6),
        true_positives=tp,
        false_positives=fp,
        false_negatives=fn,
    )


def evaluate_by_condition(
    predictions: list[PlayerDetection],
    ground_truths: list[GroundTruthBox],
) -> dict[str, DetectionMetrics]:
    """Stratify evaluation metrics by CameraCondition."""
    results: dict[str, DetectionMetrics] = {}
    for cond in CameraCondition:
        cond_gts = [gt for gt in ground_truths if gt.condition == cond]
        if not cond_gts:
            continue
        cond_frames = {gt.frame_index for gt in cond_gts}
        cond_preds = [p for p in predictions if p.frame_index in cond_frames]
        results[cond.value] = evaluate_detections(cond_preds, cond_gts)
    return results


def sweep_confidence_thresholds(
    predictions: list[PlayerDetection],
    ground_truths: list[GroundTruthBox],
    thresholds: tuple[float, ...] = (0.10, 0.25, 0.40, 0.50, 0.65),
) -> dict[float, DetectionMetrics]:
    """Evaluate Precision/Recall/F1 across multiple confidence thresholds."""
    return {
        thr: evaluate_detections(
            [p for p in predictions if p.confidence >= thr],
            ground_truths,
        )
        for thr in thresholds
    }
