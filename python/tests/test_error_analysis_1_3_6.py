"""Tests for Phase 1.3.6 blur, occlusion, and false-positive evaluation."""

from __future__ import annotations

from phaselab.core.detection.ball.contracts import (
    BallBoundingBox,
    BallFrameObservation,
    BallInferenceMetadata,
    BallObservationStatus,
)
from phaselab.core.detection.ball.error_analysis import evaluate_observations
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


def _gt(
    frame_index: int,
    vis: BallVisibility,
    blur: BlurLevel = BlurLevel.NONE,
    has_box: bool = True,
) -> BallAnnotationRecord:
    return BallAnnotationRecord(
        video_id="v1",
        match_id="m1",
        frame_index=frame_index,
        pts=frame_index * 0.04,
        image_width=1920,
        image_height=1080,
        bbox=BoundingBoxXYXY(x1=100, y1=100, x2=120, y2=120) if has_box else None,
        centre_x=110.0 if has_box else None,
        centre_y=110.0 if has_box else None,
        visibility=vis,
        blur_level=blur,
        annotation_status=AnnotationStatus.APPROVED,
        annotator_id="a1",
        reviewer_id="r1",
    )


def test_evaluate_observations_empty_and_excluded() -> None:
    report = evaluate_observations([], [])
    assert report["evaluated_count"] == 0
    assert report["overall"]["precision"] is None


def test_evaluate_observations_tp_fp_fn_and_grouping() -> None:
    gts = [
        _gt(1, BallVisibility.VISIBLE, BlurLevel.NONE, has_box=True),
        _gt(2, BallVisibility.PARTIALLY_OCCLUDED, BlurLevel.HIGH, has_box=True),
        _gt(3, BallVisibility.OUT_OF_FRAME, BlurLevel.NONE, has_box=False),
        _gt(4, BallVisibility.UNUSABLE_FRAME, BlurLevel.NONE, has_box=False),
    ]
    obs = [
        BallFrameObservation(
            video_id="v1",
            frame_index=1,
            pts=0.04,
            image_width=1920,
            image_height=1080,
            status=BallObservationStatus.DETECTED,
            selected_bbox=BallBoundingBox(x1=100, y1=100, x2=120, y2=120, centre_x=110, centre_y=110),
            confidence=0.9,
            metadata=_meta(),
        ),
        BallFrameObservation(
            video_id="v1",
            frame_index=2,
            pts=0.08,
            image_width=1920,
            image_height=1080,
            status=BallObservationStatus.NOT_DETECTED,
            metadata=_meta(),
        ),
        BallFrameObservation(
            video_id="v1",
            frame_index=3,
            pts=0.12,
            image_width=1920,
            image_height=1080,
            status=BallObservationStatus.DETECTED,
            selected_bbox=BallBoundingBox(x1=300, y1=300, x2=320, y2=320, centre_x=310, centre_y=310),
            confidence=0.6,
            metadata=_meta(),
        ),
        BallFrameObservation(
            video_id="v1",
            frame_index=4,
            pts=0.16,
            image_width=1920,
            image_height=1080,
            status=BallObservationStatus.INVALID_FRAME,
            reason="corrupted",
            metadata=_meta(),
        ),
    ]

    report = evaluate_observations(obs, gts)
    assert report["evaluated_count"] == 3
    assert report["excluded_count"] == 1
    assert report["overall"]["tp"] == 1
    assert report["overall"]["fp"] == 1
    assert report["overall"]["fn"] == 1
    assert report["overall"]["precision"] == 0.5
    assert report["overall"]["recall"] == 0.5
    assert "high" in report["by_blur"]
    assert "partially_occluded" in report["by_visibility"]
    assert "m1" in report["by_match"]
    assert len(report["false_positives"]) == 1
    assert len(report["missed_detections"]) == 1
