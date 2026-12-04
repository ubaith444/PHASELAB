"""Unit and integration tests for Phase 1.3.4 Ball Detection Integration."""

from __future__ import annotations

import json
from pathlib import Path
from types import SimpleNamespace

import cv2
import numpy as np
import pytest
from pydantic import ValidationError

from phaselab.models.ball_detection import (
    COCO_SPORTS_BALL_CLASS_ID,
    BallDetectionPipeline,
    BallDetectionStatus,
    BallDetectorConfig,
    BallVisibilityState,
    IntegratedBallFrameResult,
    PretrainedBallDetector,
    clamp_and_center_box,
    run_video_ball_detection,
)


class _MockBoxes:
    def __init__(self, xyxy, conf, cls) -> None:
        self.xyxy = np.array(xyxy, dtype=np.float32)
        self.conf = np.array(conf, dtype=np.float32)
        self.cls = np.array(cls, dtype=np.float32)

    def __len__(self) -> int:
        return len(self.conf)


class _MockBackend:
    def __init__(self, mode: str = "detected") -> None:
        self.mode = mode

    def predict(self, **kwargs):
        if self.mode == "error":
            raise RuntimeError("Backend failure")
        if self.mode == "empty":
            return [SimpleNamespace(boxes=_MockBoxes([], [], []))]
        return [
            SimpleNamespace(
                boxes=_MockBoxes(
                    xyxy=[[40.0, 30.0, 60.0, 50.0]],
                    conf=[0.85],
                    cls=[COCO_SPORTS_BALL_CLASS_ID],
                )
            )
        ]


def test_coordinate_clamping_and_contract_validation() -> None:
    box = clamp_and_center_box(-5.0, 10.0, 205.0, 50.0, width=200, height=100, confidence=0.9)
    assert box is not None
    assert box.x1 == 0.0
    assert box.x2 == 200.0
    assert box.center_x == 100.0
    assert box.center_y == 30.0

    # Missing status must not contain fabricated detections
    with pytest.raises(ValidationError):
        IntegratedBallFrameResult(
            frame_number=0,
            timestamp_sec=0.0,
            width=200,
            height=100,
            status=BallDetectionStatus.MISSING,
            model_version="yolo11n-1.0.0",
            detections=[box],
        )


def test_pipeline_edge_cases() -> None:
    frame = np.zeros((100, 200, 3), dtype=np.uint8)

    # Empty detection -> MISSING, visibility preserved as UNKNOWN
    empty_pipe = BallDetectionPipeline(
        PretrainedBallDetector(BallDetectorConfig(), model_backend=_MockBackend("empty"))
    )
    res_empty = empty_pipe.process_frame(frame, frame_number=0, timestamp_sec=0.0)
    assert res_empty.status == BallDetectionStatus.MISSING
    assert res_empty.detections == []
    assert res_empty.visibility == BallVisibilityState.UNKNOWN

    # Inference error -> ERROR
    err_pipe = BallDetectionPipeline(
        PretrainedBallDetector(BallDetectorConfig(), model_backend=_MockBackend("error"))
    )
    res_err = err_pipe.process_frame(frame, frame_number=1, timestamp_sec=0.04)
    assert res_err.status == BallDetectionStatus.ERROR
    assert res_err.error is not None


def test_video_ball_detection_export(tmp_path: Path) -> None:
    in_vid = tmp_path / "match.mp4"
    out_mp4 = tmp_path / "out.mp4"
    out_json = tmp_path / "out.json"

    fourcc = cv2.VideoWriter_fourcc(*"mp4v")
    writer = cv2.VideoWriter(str(in_vid), fourcc, 4.0, (160, 120))
    for _ in range(3):
        writer.write(np.zeros((120, 160, 3), dtype=np.uint8))
    writer.release()

    pipe = BallDetectionPipeline(
        PretrainedBallDetector(BallDetectorConfig(), model_backend=_MockBackend("detected"))
    )
    results = run_video_ball_detection(
        video_path=in_vid,
        pipeline=pipe,
        output_mp4_path=out_mp4,
        output_json_path=out_json,
    )
    assert len(results) == 3
    assert results[0].status == BallDetectionStatus.DETECTED
    assert out_mp4.exists() and out_mp4.stat().st_size > 0
    assert out_json.exists()
    parsed = json.loads(out_json.read_text(encoding="utf-8"))
    assert len(parsed) == 3
