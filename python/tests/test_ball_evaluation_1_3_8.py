"""Tests for Phase 1.3.8 ground-truth evaluation metrics, matching, and reporting."""

from __future__ import annotations

import json
from pathlib import Path

from phaselab.core.detection.ball.contracts import (
    BallBoundingBox,
    BallFrameObservation,
    BallInferenceMetadata,
    BallObservationStatus,
)
from phaselab.core.detection.ball.evaluation import (
    BallSizeGroup,
    classify_ball_size,
    compute_evaluation_metrics,
    match_prediction_to_gt,
    write_evaluation_reports,
)
from phaselab.datasets.annotations import BoundingBoxXYXY
from phaselab.datasets.ball_annotation_protocol import (
    AnnotationStatus,
    BallAnnotationRecord,
    BallVisibility,
    BlurLevel,
)


def _meta() -> BallInferenceMetadata:
    return BallInferenceMetadata(
        model_name="yolo11n",
        model_version="11.0.0",
        configuration_id="ball_inference_1_3_4",
    )


def test_size_classification_and_one_to_one_matching() -> None:
    assert classify_ball_size(BoundingBoxXYXY(x1=0, y1=0, x2=10, y2=10)) == BallSizeGroup.SMALL
    assert classify_ball_size(BoundingBoxXYXY(x1=0, y1=0, x2=20, y2=20)) == BallSizeGroup.MEDIUM
    assert classify_ball_size(BoundingBoxXYXY(x1=0, y1=0, x2=40, y2=40)) == BallSizeGroup.LARGE

    b1 = BallBoundingBox(x1=100, y1=100, x2=120, y2=120, centre_x=110, centre_y=110)
    b2 = BallBoundingBox(x1=100, y1=100, x2=120, y2=120, centre_x=110, centre_y=110)
    m = match_prediction_to_gt(b1, b2, iou_threshold=0.5, max_centre_distance_px=5.0)
    assert m.matched is True
    assert m.iou == 1.0
    assert m.centre_distance_px == 0.0


def test_manual_metrics_and_exclusions_and_reports(tmp_path: Path) -> None:
    gts = [
        # Frame 1: small ball, TP
        BallAnnotationRecord(
            video_id="v1", match_id="m1", frame_index=1, pts=0.04, image_width=1920, image_height=1080,
            bbox=BoundingBoxXYXY(x1=100, y1=100, x2=110, y2=110), centre_x=105, centre_y=105,
            visibility=BallVisibility.SMALL_DISTANT, blur_level=BlurLevel.NONE,
            annotation_status=AnnotationStatus.APPROVED, annotator_id="a1", reviewer_id="r1",
        ),
        # Frame 2: fully occluded, should NOT count as FN
        BallAnnotationRecord(
            video_id="v1", match_id="m1", frame_index=2, pts=0.08, image_width=1920, image_height=1080,
            bbox=None, centre_x=None, centre_y=None,
            visibility=BallVisibility.FULLY_OCCLUDED, blur_level=BlurLevel.NONE,
            annotation_status=AnnotationStatus.APPROVED, annotator_id="a1", reviewer_id="r1",
        ),
        # Frame 3: unusable, should be excluded
        BallAnnotationRecord(
            video_id="v1", match_id="m1", frame_index=3, pts=0.12, image_width=1920, image_height=1080,
            bbox=None, centre_x=None, centre_y=None,
            visibility=BallVisibility.UNUSABLE_FRAME, blur_level=BlurLevel.NONE,
            annotation_status=AnnotationStatus.APPROVED, annotator_id="a1", reviewer_id="r1",
        ),
    ]
    obs = [
        BallFrameObservation(
            video_id="v1", frame_index=1, pts=0.04, image_width=1920, image_height=1080,
            status=BallObservationStatus.DETECTED,
            selected_bbox=BallBoundingBox(x1=100, y1=100, x2=110, y2=110, centre_x=105, centre_y=105),
            confidence=0.9, metadata=_meta(),
        ),
        BallFrameObservation(
            video_id="v1", frame_index=2, pts=0.08, image_width=1920, image_height=1080,
            status=BallObservationStatus.NOT_DETECTED, metadata=_meta(),
        ),
        BallFrameObservation(
            video_id="v1", frame_index=3, pts=0.12, image_width=1920, image_height=1080,
            status=BallObservationStatus.INVALID_FRAME, reason="corrupted", metadata=_meta(),
        ),
    ]

    metrics = compute_evaluation_metrics(obs, gts)
    assert metrics["evaluated_frames"] == 2
    assert metrics["excluded_frames"] == 1
    assert metrics["tp"] == 1
    assert metrics["fp"] == 0
    assert metrics["fn"] == 0
    assert metrics["precision"] == 1.0
    assert metrics["recall"] == 1.0
    assert metrics["small_ball_recall"] == 1.0
    assert metrics["map50"] == 1.0

    json_p = tmp_path / "metrics.json"
    csv_p = tmp_path / "metrics.csv"
    md_p = tmp_path / "report.md"
    write_evaluation_reports(metrics, json_p, csv_p, md_p)
    assert json.loads(json_p.read_text(encoding="utf-8"))["tp"] == 1
    assert csv_p.exists()
    assert md_p.exists()
