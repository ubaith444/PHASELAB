"""Automated tests for Phase 1.3.2 Pretrained Sports-Ball Detector Baseline."""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace

import cv2
import numpy as np
import pytest

from phaselab.datasets.ball_detection import (
    BallBoxAnnotation,
    BallFrameAnnotation,
    BallScale,
    BallVisibility,
    FrameCategory,
    MotionBlurLevel,
    NormalizedYOLOBBox,
    OcclusionLevel,
)
from phaselab.models.ball_detection import (
    COCO_SPORTS_BALL_CLASS_ID,
    BallDetectorConfig,
    PretrainedBallDetector,
    categorize_failures,
    compare_ball_baselines,
    evaluate_ball_predictions,
    export_annotated_video,
    save_predictions_jsonl,
)


class _MockBoxes:
    def __init__(self, xyxy: list[list[float]], conf: list[float], cls: list[int]) -> None:
        self.xyxy = np.array(xyxy, dtype=np.float32)
        self.conf = np.array(conf, dtype=np.float32)
        self.cls = np.array(cls, dtype=np.float32)

    def __len__(self) -> int:
        return len(self.conf)


class _MockYOLOBackend:
    def __init__(self, raise_error: bool = False) -> None:
        self.raise_error = raise_error

    def predict(self, **kwargs):
        if self.raise_error:
            raise RuntimeError("Mock inference failure")
        return [
            SimpleNamespace(
                boxes=_MockBoxes(
                    xyxy=[[40.0, 30.0, 60.0, 50.0], [10.0, 10.0, 20.0, 20.0]],
                    conf=[0.85, 0.90],
                    cls=[COCO_SPORTS_BALL_CLASS_ID, 0],  # class 0 should be filtered out
                )
            )
        ]


def test_detector_predict_and_error_handling() -> None:
    detector = PretrainedBallDetector(
        config=BallDetectorConfig(conf_threshold=0.25),
        model_backend=_MockYOLOBackend(),
    )
    frame = np.zeros((100, 200, 3), dtype=np.uint8)
    pred = detector.predict_frame(frame, frame_id="f0", frame_index=0)
    assert pred.width == 200
    assert pred.height == 100
    assert len(pred.detections) == 1
    assert pred.detections[0].class_id == COCO_SPORTS_BALL_CLASS_ID
    assert pred.error is None

    # Invalid frame handling
    bad_pred = detector.predict_frame(np.array([]), frame_id="bad", frame_index=1)
    assert bad_pred.error is not None
    assert bad_pred.detections == []

    # Inference failure handling
    failing_detector = PretrainedBallDetector(
        config=BallDetectorConfig(),
        model_backend=_MockYOLOBackend(raise_error=True),
    )
    fail_pred = failing_detector.predict_frame(frame, frame_id="fail", frame_index=2)
    assert fail_pred.error is not None
    assert "Inference failed" in fail_pred.error


def test_evaluation_metrics_and_slices(tmp_path: Path) -> None:
    detector = PretrainedBallDetector(
        config=BallDetectorConfig(conf_threshold=0.25),
        model_backend=_MockYOLOBackend(),
    )
    frame = np.zeros((100, 200, 3), dtype=np.uint8)
    p0 = detector.predict_frame(frame, frame_id="f0", frame_index=0)
    p1 = detector.predict_frame(frame, frame_id="f1", frame_index=1)

    gt_box = NormalizedYOLOBBox.from_xyxy(40.0, 30.0, 60.0, 50.0, img_w=200, img_h=100)
    gt = [
        BallFrameAnnotation(
            frame_id="f0",
            match_id="m1",
            video_id="v1",
            frame_index=0,
            timestamp_sec=0.0,
            image_path="f0.jpg",
            label_path="f0.txt",
            width=200,
            height=100,
            category=FrameCategory.POSITIVE,
            annotator_id="ann_1",
            annotations=[
                BallBoxAnnotation(
                    bbox=gt_box,
                    visibility=BallVisibility.VISIBLE,
                    occlusion=OcclusionLevel.NONE,
                    motion_blur=MotionBlurLevel.NONE,
                    ball_scale=BallScale.SMALL,
                )
            ],
        ),
        BallFrameAnnotation(
            frame_id="f1",
            match_id="m1",
            video_id="v1",
            frame_index=1,
            timestamp_sec=0.04,
            image_path="f1.jpg",
            label_path="f1.txt",
            width=200,
            height=100,
            category=FrameCategory.NEGATIVE,
            annotator_id="ann_1",
            annotations=[],
        ),
    ]

    report = evaluate_ball_predictions(
        predictions=[p0, p1],
        ground_truth=gt,
        output_json_path=tmp_path / "report.json",
        output_md_path=tmp_path / "report.md",
    )
    assert report.overall.true_positives == 1
    assert report.overall.false_positives == 1
    assert report.overall.false_negatives == 0
    assert report.overall.precision == pytest.approx(0.5, abs=1e-4)
    assert report.overall.recall == pytest.approx(1.0, abs=1e-4)
    assert "small" in report.slices
    assert "clear" in report.slices
    assert (tmp_path / "report.json").exists()
    assert (tmp_path / "report.md").exists()


def test_export_annotated_video(tmp_path: Path) -> None:
    in_vid = tmp_path / "in.mp4"
    out_vid = tmp_path / "out.mp4"
    fourcc = cv2.VideoWriter_fourcc(*"mp4v")
    writer = cv2.VideoWriter(str(in_vid), fourcc, 4.0, (160, 120))
    for _ in range(3):
        writer.write(np.zeros((120, 160, 3), dtype=np.uint8))
    writer.release()

    detector = PretrainedBallDetector(
        config=BallDetectorConfig(),
        model_backend=_MockYOLOBackend(),
    )
    preds = export_annotated_video(in_vid, out_vid, detector, match_id="m1")
    assert len(preds) == 3
    assert out_vid.exists()
    assert out_vid.stat().st_size > 0


def test_failure_categorization_jsonl_and_dual_comparison(tmp_path: Path) -> None:
    from phaselab.models.ball_detection import BallDetectionPrediction, BallFramePrediction

    gt_box = NormalizedYOLOBBox.from_xyxy(40.0, 30.0, 60.0, 50.0, img_w=200, img_h=100)
    gt = [
        BallFrameAnnotation(
            frame_id="f0",
            match_id="m1",
            video_id="v1",
            frame_index=0,
            timestamp_sec=0.0,
            image_path="f0.jpg",
            label_path="f0.txt",
            width=200,
            height=100,
            category=FrameCategory.POSITIVE,
            annotator_id="ann_1",
            annotations=[
                BallBoxAnnotation(
                    bbox=gt_box,
                    visibility=BallVisibility.PARTIAL,
                    occlusion=OcclusionLevel.MEDIUM,
                    motion_blur=MotionBlurLevel.HIGH,
                    ball_scale=BallScale.TINY,
                )
            ],
        ),
        BallFrameAnnotation(
            frame_id="f1",
            match_id="m1",
            video_id="v1",
            frame_index=1,
            timestamp_sec=0.04,
            image_path="f1.jpg",
            label_path="f1.txt",
            width=200,
            height=100,
            category=FrameCategory.NEGATIVE,
            annotator_id="ann_1",
            annotations=[],
        ),
    ]

    # Football-specific model misses f0 (empty) and has duplicate FP on f1
    fb_preds = [
        BallFramePrediction(frame_id="f0", frame_index=0, width=200, height=100, latency_ms=5.0, detections=[]),
        BallFramePrediction(
            frame_id="f1",
            frame_index=1,
            width=200,
            height=100,
            latency_ms=5.0,
            detections=[
                BallDetectionPrediction(x1=10, y1=10, x2=20, y2=20, confidence=0.6, class_id=0, class_name="football"),
                BallDetectionPrediction(x1=12, y1=12, x2=22, y2=22, confidence=0.5, class_id=0, class_name="football"),
            ],
        ),
    ]
    coco_preds = [
        BallFramePrediction(
            frame_id="f0",
            frame_index=0,
            width=200,
            height=100,
            latency_ms=6.0,
            detections=[
                BallDetectionPrediction(x1=40, y1=30, x2=60, y2=50, confidence=0.8, class_id=32, class_name="sports ball")
            ],
        ),
        BallFramePrediction(frame_id="f1", frame_index=1, width=200, height=100, latency_ms=6.0, detections=[]),
    ]

    jsonl_path = save_predictions_jsonl(fb_preds, tmp_path / "preds.jsonl")
    assert jsonl_path.exists()

    failures = categorize_failures(fb_preds, gt)
    assert failures.counts["small_ball"] == 1
    assert failures.counts["blur"] == 1
    assert failures.counts["occlusion"] == 1
    assert failures.counts["background_confusion"] == 1
    assert failures.counts["duplicate_detection"] == 1

    reports = compare_ball_baselines(fb_preds, coco_preds, gt)
    assert reports["yolo11n_coco_sports_ball"].overall.recall == pytest.approx(1.0, abs=1e-4)
    assert reports["yolo11n_football"].overall.recall == pytest.approx(0.0, abs=1e-4)
