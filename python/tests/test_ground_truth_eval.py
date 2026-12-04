"""Tests for Phase 1.2.7 ground-truth annotation validation, matching, and reporting."""

from __future__ import annotations

from pathlib import Path

import pytest
from pydantic import ValidationError

from phaselab.models.detection.eval_report import (
    generate_evaluation_report,
    save_evaluation_report_json,
    save_evaluation_report_markdown,
)
from phaselab.models.detection.evaluation import CameraCondition, evaluate_detections
from phaselab.models.detection.ground_truth import (
    GroundTruthAnnotation,
    GroundTruthDataset,
    load_ground_truth_json,
)
from phaselab.models.detection.schemas import BoundingBox, PlayerDetection


def _pred(frame_idx: int, box: tuple[float, float, float, float], conf: float) -> PlayerDetection:
    return PlayerDetection(
        detection_id=f"pred-{frame_idx}-{conf}",
        frame_index=frame_idx,
        timestamp_sec=frame_idx * 0.04,
        class_id=0,
        class_name="person",
        confidence=conf,
        bbox=BoundingBox(x1=box[0], y1=box[1], x2=box[2], y2=box[3]),
        video_id="vid-gt",
        job_id="job-gt",
    )


def _ann(
    frame_idx: int,
    box: tuple[float, float, float, float],
    match_id: str = "match-1",
    split: str = "val",
    cond: CameraCondition | None = None,
) -> GroundTruthAnnotation:
    return GroundTruthAnnotation(
        frame_index=frame_idx,
        frame_width=1280,
        frame_height=720,
        bbox=BoundingBox(x1=box[0], y1=box[1], x2=box[2], y2=box[3]),
        match_id=match_id,
        split=split,  # type: ignore[arg-type]
        condition=cond,
    )


def test_ground_truth_validation_rejects_out_of_frame_duplicate_and_leakage() -> None:
    # Out of frame
    with pytest.raises(ValidationError):
        _ann(0, (100.0, 100.0, 1300.0, 200.0))

    # Not manually reviewed
    with pytest.raises(ValidationError):
        GroundTruthAnnotation(
            frame_index=0,
            frame_width=1280,
            frame_height=720,
            bbox=BoundingBox(x1=10.0, y1=10.0, x2=50.0, y2=50.0),
            match_id="m1",
            is_manual_review=False,
        )

    # Duplicate annotation
    with pytest.raises(ValidationError, match="Duplicate"):
        GroundTruthDataset(
            dataset_id="ds-dup",
            annotations=[_ann(0, (10.0, 10.0, 50.0, 50.0)), _ann(0, (10.0, 10.0, 50.0, 50.0))],
        )

    # Match-level split leakage
    with pytest.raises(ValidationError, match="Data leakage"):
        GroundTruthDataset(
            dataset_id="ds-leak",
            annotations=[
                _ann(0, (10.0, 10.0, 50.0, 50.0), match_id="m1", split="train"),
                _ann(1, (10.0, 10.0, 50.0, 50.0), match_id="m1", split="val"),
            ],
        )


def test_one_to_one_matching_duplicate_preds_and_empty_frames() -> None:
    # Empty predictions & empty GT
    empty_m = evaluate_detections([], [])
    assert empty_m.true_positives == 0
    assert empty_m.false_positives == 0
    assert empty_m.false_negatives == 0

    # Two predictions for 1 GT -> 1 TP, 1 FP (one-to-one matching)
    gt = [_ann(0, (100.0, 100.0, 200.0, 300.0)).to_gt_box()]
    preds = [
        _pred(0, (100.0, 100.0, 200.0, 300.0), 0.9),
        _pred(0, (102.0, 102.0, 198.0, 298.0), 0.7),
    ]
    m = evaluate_detections(preds, gt)
    assert m.true_positives == 1
    assert m.false_positives == 1
    assert m.false_negatives == 0


def test_deterministic_evaluation_and_report_generation(tmp_path: Path) -> None:
    ds = GroundTruthDataset(
        dataset_id="synthetic-test-ds",
        annotations=[
            _ann(0, (100.0, 100.0, 200.0, 300.0), cond=CameraCondition.WIDE_ANGLE),
            _ann(1, (300.0, 200.0, 360.0, 320.0), cond=CameraCondition.CROWDED),
        ],
    )
    ds_path = tmp_path / "gt.json"
    ds_path.write_text(ds.model_dump_json(indent=2), encoding="utf-8")
    loaded_ds = load_ground_truth_json(ds_path)
    assert loaded_ds.dataset_sha256 is not None

    preds = [
        _pred(0, (100.0, 100.0, 200.0, 300.0), 0.92),
        # Frame 1 missed -> 1 FN
    ]

    r1 = generate_evaluation_report(
        dataset=loaded_ds,
        predictions=preds,
        split="val",
        model_name="yolo11n",
        weight_sha256="0" * 64,
    )
    r2 = generate_evaluation_report(
        dataset=loaded_ds,
        predictions=preds,
        split="val",
        model_name="yolo11n",
        weight_sha256="0" * 64,
    )
    assert r1.overall_metrics == r2.overall_metrics
    assert r1.overall_metrics.true_positives == 1
    assert r1.overall_metrics.false_negatives == 1

    json_out = tmp_path / "report.json"
    md_out = tmp_path / "report.md"
    save_evaluation_report_json(r1, json_out)
    save_evaluation_report_markdown(r1, md_out)
    assert json_out.is_file()
    assert "yolo11n" in md_out.read_text(encoding="utf-8")
