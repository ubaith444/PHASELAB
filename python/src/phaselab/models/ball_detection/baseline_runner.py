"""Failure categorization, JSONL prediction export, and dual-model comparison (Phase 1.3.2)."""

from __future__ import annotations

from collections import Counter
from enum import Enum
from pathlib import Path

from pydantic import BaseModel

from phaselab.datasets.ball_detection.schema import (
    BallFrameAnnotation,
    BallScale,
    BallVisibility,
    FrameCategory,
    MotionBlurLevel,
    NormalizedYOLOBBox,
    OcclusionLevel,
)
from phaselab.models.ball_detection.evaluator import evaluate_ball_predictions
from phaselab.models.ball_detection.schema import (
    BallEvaluationReport,
    BallFramePrediction,
)


class FailureCategory(str, Enum):
    """Categorized ball detection failure modes."""

    SMALL_BALL = "small_ball"
    BLUR = "blur"
    OCCLUSION = "occlusion"
    BACKGROUND_CONFUSION = "background_confusion"
    DUPLICATE_DETECTION = "duplicate_detection"


class FailureSummary(BaseModel):
    """Counts and example frame_ids per failure category."""

    counts: dict[str, int]
    examples: dict[str, list[str]]


def save_predictions_jsonl(predictions: list[BallFramePrediction], path: Path) -> Path:
    """Export frame-level ball predictions deterministically as JSONL."""
    path.parent.mkdir(parents=True, exist_ok=True)
    lines = [p.model_dump_json() for p in sorted(predictions, key=lambda x: (x.frame_index, x.frame_id))]
    path.write_text("\n".join(lines) + ("\n" if lines else ""), encoding="utf-8")
    return path


def categorize_failures(
    predictions: list[BallFramePrediction],
    ground_truth: list[BallFrameAnnotation],
    iou_threshold: float = 0.50,
    max_examples_per_category: int = 5,
) -> FailureSummary:
    """Categorize FN/FP failures into small_ball, blur, occlusion, background_confusion, duplicate_detection."""
    pred_map = {p.frame_id: p for p in predictions}
    counts: Counter[str] = Counter({c.value: 0 for c in FailureCategory})
    examples: dict[str, list[str]] = {c.value: [] for c in FailureCategory}

    def _record(cat: FailureCategory, fid: str) -> None:
        counts[cat.value] += 1
        if len(examples[cat.value]) < max_examples_per_category and fid not in examples[cat.value]:
            examples[cat.value].append(fid)

    for gt in ground_truth:
        if gt.category == FrameCategory.IGNORE:
            continue
        pred = pred_map.get(gt.frame_id)
        pred_boxes = []
        if pred is not None:
            for det in pred.detections:
                pred_boxes.append(
                    NormalizedYOLOBBox.from_xyxy(
                        det.x1, det.y1, det.x2, det.y2, img_w=pred.width, img_h=pred.height
                    )
                )

        # Duplicate detection: >1 prediction in a single-ball frame or overlapping predictions
        if len(pred_boxes) > max(1, len(gt.annotations)):
            _record(FailureCategory.DUPLICATE_DETECTION, gt.frame_id)

        # Negative frame with false positives -> background confusion
        if gt.category == FrameCategory.NEGATIVE and len(pred_boxes) > 0:
            _record(FailureCategory.BACKGROUND_CONFUSION, gt.frame_id)
            continue

        # Positive frame: check each GT box for match
        for ann in gt.annotations:
            matched = any(ann.bbox.iou(pb) >= iou_threshold for pb in pred_boxes)
            if not matched:
                if ann.ball_scale in (BallScale.TINY, BallScale.SMALL):
                    _record(FailureCategory.SMALL_BALL, gt.frame_id)
                if ann.motion_blur in (MotionBlurLevel.MEDIUM, MotionBlurLevel.HIGH):
                    _record(FailureCategory.BLUR, gt.frame_id)
                if (
                    ann.visibility == BallVisibility.PARTIAL
                    or ann.occlusion in (OcclusionLevel.LOW, OcclusionLevel.MEDIUM, OcclusionLevel.HIGH)
                ):
                    _record(FailureCategory.OCCLUSION, gt.frame_id)

    return FailureSummary(counts=dict(counts), examples=examples)


def compare_ball_baselines(
    football_model_preds: list[BallFramePrediction],
    coco_model_preds: list[BallFramePrediction],
    ground_truth: list[BallFrameAnnotation],
    football_model_name: str = "yolo11n_football",
    coco_model_name: str = "yolo11n_coco_sports_ball",
) -> dict[str, BallEvaluationReport]:
    """Evaluate both a football-specific detector and a COCO sports-ball reference."""
    return {
        football_model_name: evaluate_ball_predictions(
            predictions=football_model_preds,
            ground_truth=ground_truth,
            experiment_name=football_model_name,
            model_name=football_model_name,
        ),
        coco_model_name: evaluate_ball_predictions(
            predictions=coco_model_preds,
            ground_truth=ground_truth,
            experiment_name=coco_model_name,
            model_name=coco_model_name,
        ),
    }
