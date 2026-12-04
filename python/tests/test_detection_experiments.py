"""Tests for Phase 1.2.6 evaluation metrics and experiment tracking."""

from __future__ import annotations

from pathlib import Path

import pytest
from pydantic import ValidationError

from phaselab.models.detection.evaluation import (
    CameraCondition,
    GroundTruthBox,
    compute_iou,
    evaluate_by_condition,
    evaluate_detections,
    sweep_confidence_thresholds,
)
from phaselab.models.detection.experiments import (
    ExperimentConfig,
    ExperimentRecord,
    append_experiment_csv,
    save_experiment_record_json,
)
from phaselab.models.detection.schemas import BoundingBox, PlayerDetection


def _pred(frame_idx: int, box: tuple[float, float, float, float], conf: float) -> PlayerDetection:
    return PlayerDetection(
        detection_id=f"p-{frame_idx}-{conf}",
        frame_index=frame_idx,
        timestamp_sec=frame_idx * 0.04,
        class_id=0,
        class_name="person",
        confidence=conf,
        bbox=BoundingBox(x1=box[0], y1=box[1], x2=box[2], y2=box[3]),
        video_id="vid-eval",
        job_id="job-eval",
    )


def _gt(
    frame_idx: int,
    box: tuple[float, float, float, float],
    cond: CameraCondition | None = None,
) -> GroundTruthBox:
    return GroundTruthBox(
        frame_index=frame_idx,
        bbox=BoundingBox(x1=box[0], y1=box[1], x2=box[2], y2=box[3]),
        condition=cond,
    )


def test_compute_iou_exact_and_disjoint() -> None:
    a = BoundingBox(x1=0.0, y1=0.0, x2=10.0, y2=10.0)
    b = BoundingBox(x1=0.0, y1=0.0, x2=10.0, y2=10.0)
    c = BoundingBox(x1=20.0, y1=20.0, x2=30.0, y2=30.0)
    assert compute_iou(a, b) == pytest.approx(1.0)
    assert compute_iou(a, c) == pytest.approx(0.0)


def test_evaluate_detections_metrics_and_small_ap() -> None:
    gts = [
        _gt(0, (10.0, 10.0, 30.0, 30.0), CameraCondition.DISTANT_SMALL),  # area=400 (<1024)
        _gt(0, (100.0, 100.0, 200.0, 300.0), CameraCondition.WIDE_ANGLE),
    ]
    preds = [
        _pred(0, (10.0, 10.0, 30.0, 30.0), 0.9),
        _pred(0, (100.0, 100.0, 200.0, 300.0), 0.8),
        _pred(0, (400.0, 400.0, 450.0, 450.0), 0.3),  # FP
    ]
    metrics = evaluate_detections(preds, gts)
    assert metrics.true_positives == 2
    assert metrics.false_positives == 1
    assert metrics.false_negatives == 0
    assert metrics.precision == pytest.approx(2 / 3, abs=1e-4)
    assert metrics.recall == pytest.approx(1.0)
    assert metrics.ap_small == pytest.approx(1.0)

    by_cond = evaluate_by_condition(preds, gts)
    assert CameraCondition.DISTANT_SMALL.value in by_cond
    assert CameraCondition.WIDE_ANGLE.value in by_cond

    sweep = sweep_confidence_thresholds(preds, gts, thresholds=(0.25, 0.5))
    assert sweep[0.25].false_positives == 1
    assert sweep[0.5].false_positives == 0
    assert sweep[0.5].precision == pytest.approx(1.0)


def test_experiment_config_and_record_serialization(tmp_path: Path) -> None:
    with pytest.raises(ValidationError):
        ExperimentConfig(
            experiment_id="",
            model_name="yolo11n",
            imgsz=640,
            conf_threshold=0.25,
            iou_threshold=0.45,
            dataset_id="ds-1",
        )

    rec = ExperimentRecord(
        experiment_id="exp-yolo11n-640",
        model_name="yolo11n",
        imgsz=640,
        conf_threshold=0.25,
        iou_threshold=0.45,
        dataset_id="soccernet-val",
        split="val",
        status="NOT_RUN",
    )
    json_path = tmp_path / "exp.json"
    csv_path = tmp_path / "ledger.csv"
    save_experiment_record_json(rec, json_path)
    append_experiment_csv(rec, csv_path)

    loaded = ExperimentRecord.model_validate_json(json_path.read_text(encoding="utf-8"))
    assert loaded.experiment_id == "exp-yolo11n-640"
    assert loaded.status == "NOT_RUN"
    assert "exp-yolo11n-640" in csv_path.read_text(encoding="utf-8")
