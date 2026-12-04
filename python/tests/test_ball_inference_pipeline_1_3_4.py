"""Tests for Phase 1.3.4 Python ball inference pipeline."""

from __future__ import annotations

from typing import Any

import pytest

from phaselab.core.detection.ball.contracts import BallObservationStatus
from phaselab.core.detection.ball.pipeline import (
    BallInferencePipeline,
    BallPipelineConfig,
    FrameInput,
    compute_letterbox_params,
    restore_bbox_coordinates,
)


class _StubBackend:
    def __init__(self, outputs: list[dict[str, Any]] | Exception) -> None:
        self._outputs = outputs

    def predict(self, image: Any, input_size: int) -> list[dict[str, Any]]:
        if isinstance(self._outputs, Exception):
            raise self._outputs
        return self._outputs


def test_letterbox_and_coordinate_restoration() -> None:
    scale, pad_x, pad_y = compute_letterbox_params(1920, 1080, 640)
    assert pytest.approx(scale, rel=1e-4) == 640 / 1920
    assert pad_x == 0.0
    assert pytest.approx(pad_y, rel=1e-4) == (640 - 360) / 2.0

    bbox = restore_bbox_coordinates(
        x1=320.0,
        y1=320.0,
        x2=340.0,
        y2=340.0,
        scale=scale,
        pad_x=pad_x,
        pad_y=pad_y,
        orig_w=1920,
        orig_h=1080,
    )
    assert pytest.approx(bbox.x1, rel=1e-3) == 960.0
    assert pytest.approx(bbox.y1, rel=1e-3) == 540.0
    assert bbox.x2 <= 1920.0
    assert bbox.y2 <= 1080.0


def test_pipeline_detected_uncertain_not_detected_and_vfr_pts() -> None:
    cfg = BallPipelineConfig(confidence_threshold=0.5, uncertain_threshold=0.2)

    # DETECTED
    pipe_det = BallInferencePipeline(
        cfg,
        _StubBackend([{"x1": 100.0, "y1": 200.0, "x2": 120.0, "y2": 220.0, "confidence": 0.85}]),
    )
    obs_det = pipe_det.process_frame(
        FrameInput(video_id="v1", frame_index=10, pts=0.417, image_width=1920, image_height=1080, frame_rgb="stub")
    )
    assert obs_det.status == BallObservationStatus.DETECTED
    assert obs_det.pts == 0.417
    assert obs_det.selected_bbox is not None
    assert len(obs_det.candidates) == 1

    # UNCERTAIN
    pipe_unc = BallInferencePipeline(
        cfg,
        _StubBackend([{"x1": 100.0, "y1": 200.0, "x2": 120.0, "y2": 220.0, "confidence": 0.30}]),
    )
    obs_unc = pipe_unc.process_frame(
        FrameInput(video_id="v1", frame_index=11, pts=0.501, image_width=1920, image_height=1080, frame_rgb="stub")
    )
    assert obs_unc.status == BallObservationStatus.UNCERTAIN
    assert obs_unc.selected_bbox is None
    assert obs_unc.reason == "below_confidence_threshold"

    # NOT_DETECTED (empty)
    pipe_empty = BallInferencePipeline(cfg, _StubBackend([]))
    obs_empty = pipe_empty.process_frame(
        FrameInput(video_id="v1", frame_index=12, pts=0.550, image_width=1920, image_height=1080, frame_rgb="stub")
    )
    assert obs_empty.status == BallObservationStatus.NOT_DETECTED


def test_pipeline_handles_invalid_candidates_corrupted_frames_and_model_errors() -> None:
    cfg = BallPipelineConfig()

    # Invalid candidate (confidence > 1.0) is dropped safely -> NOT_DETECTED
    pipe_bad_cand = BallInferencePipeline(
        cfg,
        _StubBackend([{"x1": 100.0, "y1": 200.0, "x2": 120.0, "y2": 220.0, "confidence": 1.5}]),
    )
    obs_bad = pipe_bad_cand.process_frame(
        FrameInput(video_id="v1", frame_index=1, pts=0.04, image_width=1920, image_height=1080, frame_rgb="stub")
    )
    assert obs_bad.status == BallObservationStatus.NOT_DETECTED

    # Corrupted frame -> INVALID_FRAME
    obs_corrupt = pipe_bad_cand.process_frame(
        FrameInput(
            video_id="v1",
            frame_index=2,
            pts=0.08,
            image_width=1920,
            image_height=1080,
            is_corrupted=True,
            error_reason="decode_error",
        )
    )
    assert obs_corrupt.status == BallObservationStatus.INVALID_FRAME
    assert obs_corrupt.reason == "decode_error"

    # Model exception -> INVALID_FRAME without crashing stream
    pipe_err = BallInferencePipeline(cfg, _StubBackend(RuntimeError("CUDA OOM")))
    results = pipe_err.process_frames(
        [
            FrameInput(video_id="v1", frame_index=3, pts=0.12, image_width=1920, image_height=1080, frame_rgb="stub"),
            FrameInput(video_id="v1", frame_index=4, pts=0.16, image_width=1920, image_height=1080, frame_rgb="stub"),
        ]
    )
    assert len(results) == 2
    assert all(r.status == BallObservationStatus.INVALID_FRAME for r in results)
    assert all("inference_error" in (r.reason or "") for r in results)
