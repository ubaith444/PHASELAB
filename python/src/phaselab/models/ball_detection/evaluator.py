"""Evaluation pipeline for Phase 1.3.2 Pretrained Sports-Ball Detector Baseline."""

from __future__ import annotations

import platform
from pathlib import Path

from phaselab.datasets.ball_detection.schema import (
    BallFrameAnnotation,
    BallScale,
    BallVisibility,
    FrameCategory,
    MotionBlurLevel,
    NormalizedYOLOBBox,
    OcclusionLevel,
)
from phaselab.models.ball_detection.schema import (
    BallEvaluationReport,
    BallFramePrediction,
    BallSliceMetrics,
)


def _compute_ap(
    pred_records: list[tuple[str, float, NormalizedYOLOBBox]],
    gt_by_frame: dict[str, list[NormalizedYOLOBBox]],
    iou_threshold: float,
) -> tuple[float, int, int, int]:
    """Compute Average Precision and TP/FP/FN counts at a given IoU threshold."""
    total_gt = sum(len(boxes) for boxes in gt_by_frame.values())
    if total_gt == 0:
        fp = len(pred_records)
        return (1.0 if fp == 0 else 0.0), 0, fp, 0

    if not pred_records:
        return 0.0, 0, 0, total_gt

    sorted_preds = sorted(pred_records, key=lambda x: x[1], reverse=True)
    matched: dict[str, list[bool]] = {
        fid: [False] * len(boxes) for fid, boxes in gt_by_frame.items()
    }

    tp_list: list[int] = []
    fp_list: list[int] = []

    for fid, _conf, pbox in sorted_preds:
        gt_boxes = gt_by_frame.get(fid, [])
        best_iou = 0.0
        best_idx = -1
        for idx, gbox in enumerate(gt_boxes):
            if matched[fid][idx]:
                continue
            iou = pbox.iou(gbox)
            if iou > best_iou:
                best_iou = iou
                best_idx = idx
        if best_idx >= 0 and best_iou >= iou_threshold:
            matched[fid][best_idx] = True
            tp_list.append(1)
            fp_list.append(0)
        else:
            tp_list.append(0)
            fp_list.append(1)

    tp_cum = 0
    fp_cum = 0
    precisions: list[float] = []
    recalls: list[float] = []
    for tp_i, fp_i in zip(tp_list, fp_list):
        tp_cum += tp_i
        fp_cum += fp_i
        precisions.append(tp_cum / (tp_cum + fp_cum))
        recalls.append(tp_cum / total_gt)

    # All-point interpolation
    mrec = [0.0, *recalls, 1.0]
    mpre = [0.0, *precisions, 0.0]
    for i in range(len(mpre) - 2, -1, -1):
        mpre[i] = max(mpre[i], mpre[i + 1])
    ap = sum(
        (mrec[i + 1] - mrec[i]) * mpre[i + 1]
        for i in range(len(mrec) - 1)
        if mrec[i + 1] != mrec[i]
    )

    fn_total = total_gt - tp_cum
    return float(ap), tp_cum, fp_cum, fn_total


def _evaluate_subset(
    slice_name: str,
    gt_frames: list[BallFrameAnnotation],
    pred_map: dict[str, BallFramePrediction],
) -> BallSliceMetrics:
    gt_by_frame: dict[str, list[NormalizedYOLOBBox]] = {}
    pred_records: list[tuple[str, float, NormalizedYOLOBBox]] = []

    for gt in gt_frames:
        if gt.category == FrameCategory.IGNORE:
            continue
        gt_by_frame[gt.frame_id] = [ann.bbox for ann in gt.annotations]
        pred = pred_map.get(gt.frame_id)
        if pred is not None:
            for det in pred.detections:
                nbox = NormalizedYOLOBBox.from_xyxy(
                    det.x1, det.y1, det.x2, det.y2, img_w=pred.width, img_h=pred.height
                )
                pred_records.append((gt.frame_id, det.confidence, nbox))

    num_frames = len(gt_by_frame)
    ap50, tp, fp, fn = _compute_ap(pred_records, gt_by_frame, iou_threshold=0.50)

    thresholds = [0.50 + 0.05 * k for k in range(10)]
    aps = [_compute_ap(pred_records, gt_by_frame, iou_threshold=t)[0] for t in thresholds]
    ap50_95 = sum(aps) / len(aps)

    precision = tp / (tp + fp) if (tp + fp) > 0 else 0.0
    recall = tp / (tp + fn) if (tp + fn) > 0 else 0.0
    f1 = (2 * precision * recall / (precision + recall)) if (precision + recall) > 0 else 0.0
    fp_per_frame = fp / num_frames if num_frames > 0 else 0.0
    miss_rate = fn / (tp + fn) if (tp + fn) > 0 else 0.0

    return BallSliceMetrics(
        slice_name=slice_name,
        num_frames=num_frames,
        num_gt_boxes=tp + fn,
        num_pred_boxes=len(pred_records),
        true_positives=tp,
        false_positives=fp,
        false_negatives=fn,
        precision=round(precision, 6),
        recall=round(recall, 6),
        f1_score=round(f1, 6),
        ap50=round(ap50, 6),
        ap50_95=round(ap50_95, 6),
        false_positives_per_frame=round(fp_per_frame, 6),
        miss_rate=round(miss_rate, 6),
    )


def evaluate_ball_predictions(
    predictions: list[BallFramePrediction],
    ground_truth: list[BallFrameAnnotation],
    experiment_name: str = "ball_detection_baseline_yolo11n",
    dataset_version: str = "1.0.0",
    model_name: str = "yolo11n",
    model_weights: str = "yolo11n.pt",
    conf_threshold: float = 0.25,
    output_json_path: Path | None = None,
    output_md_path: Path | None = None,
) -> BallEvaluationReport:
    """Evaluate ball predictions against ground truth and compute stratified metrics."""
    pred_map = {p.frame_id: p for p in predictions}
    valid_gt = [g for g in ground_truth if g.category != FrameCategory.IGNORE]

    overall = _evaluate_subset("overall", valid_gt, pred_map)

    # Stratified slices
    small_gt = [
        g for g in valid_gt
        if any(a.ball_scale in (BallScale.TINY, BallScale.SMALL) for a in g.annotations)
    ]
    blurred_gt = [
        g for g in valid_gt
        if any(a.motion_blur in (MotionBlurLevel.MEDIUM, MotionBlurLevel.HIGH) for a in g.annotations)
    ]
    occluded_gt = [
        g for g in valid_gt
        if any(
            a.visibility == BallVisibility.PARTIAL
            or a.occlusion in (OcclusionLevel.LOW, OcclusionLevel.MEDIUM, OcclusionLevel.HIGH)
            for a in g.annotations
        )
    ]
    clear_gt = [
        g for g in valid_gt
        if any(
            a.visibility == BallVisibility.VISIBLE
            and a.occlusion == OcclusionLevel.NONE
            and a.motion_blur == MotionBlurLevel.NONE
            for a in g.annotations
        )
    ]

    slices: dict[str, BallSliceMetrics] = {}
    for name, subset in [
        ("small", small_gt),
        ("blurred", blurred_gt),
        ("partially_occluded", occluded_gt),
        ("clear", clear_gt),
    ]:
        if subset:
            slices[name] = _evaluate_subset(name, subset, pred_map)

    latencies = [p.latency_ms for p in predictions if p.error is None]
    mean_lat = sum(latencies) / len(latencies) if latencies else 0.0
    fps = (1000.0 / mean_lat) if mean_lat > 0.0 else 0.0

    report = BallEvaluationReport(
        experiment_name=experiment_name,
        dataset_version=dataset_version,
        model_name=model_name,
        model_weights=model_weights,
        conf_threshold=conf_threshold,
        hardware_info={
            "platform": platform.platform(),
            "python_version": platform.python_version(),
        },
        mean_latency_ms=round(mean_lat, 3),
        fps=round(fps, 2),
        overall=overall,
        slices=slices,
    )

    if output_json_path is not None:
        output_json_path.parent.mkdir(parents=True, exist_ok=True)
        output_json_path.write_text(report.model_dump_json(indent=2), encoding="utf-8")
    if output_md_path is not None:
        output_md_path.parent.mkdir(parents=True, exist_ok=True)
        output_md_path.write_text(report.to_markdown(), encoding="utf-8")

    return report
