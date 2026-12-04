"""Tests for Phase 1.3.5 small-object detection strategies."""

from __future__ import annotations

from typing import Any

from phaselab.core.detection.ball.contracts import BallBoundingBox, BallCandidate, BallObservationStatus
from phaselab.core.detection.ball.pipeline import BallPipelineConfig, FrameInput
from phaselab.core.detection.ball.small_object_experiments import (
    TileSpec,
    generate_overlapping_tiles,
    merge_overlapping_candidates,
    run_roi_with_fallback,
    run_tiled_inference,
)


class _TileStubBackend:
    def __init__(self, outputs: list[dict[str, Any]] | Exception) -> None:
        self._outputs = outputs

    def predict(self, image: Any, input_size: int) -> list[dict[str, Any]]:
        if isinstance(self._outputs, Exception):
            raise self._outputs
        return self._outputs


def test_generate_overlapping_tiles_covers_full_frame() -> None:
    tiles = generate_overlapping_tiles(1920, 1080, tile_size=640, overlap=0.2)
    assert len(tiles) >= 6
    assert any(t.x_offset == 0 and t.y_offset == 0 for t in tiles)
    assert any(t.x_offset + t.width == 1920 and t.y_offset + t.height == 1080 for t in tiles)


def test_merge_overlapping_candidates_deduplicates() -> None:
    b1 = BallBoundingBox(x1=100, y1=100, x2=120, y2=120, centre_x=110, centre_y=110)
    b2 = BallBoundingBox(x1=102, y1=102, x2=122, y2=122, centre_x=112, centre_y=112)
    b3 = BallBoundingBox(x1=500, y1=500, x2=520, y2=520, centre_x=510, centre_y=510)

    c1 = BallCandidate(candidate_id="c1", bbox=b1, confidence=0.9)
    c2 = BallCandidate(candidate_id="c2", bbox=b2, confidence=0.7)
    c3 = BallCandidate(candidate_id="c3", bbox=b3, confidence=0.8)

    merged = merge_overlapping_candidates([c2, c1, c3], iou_threshold=0.5)
    assert [c.candidate_id for c in merged] == ["c1", "c3"]


def test_run_tiled_inference_handles_empty_and_invalid_outputs() -> None:
    cfg = BallPipelineConfig(input_size=640)
    frame = FrameInput(
        video_id="v1", frame_index=0, pts=0.0, image_width=1280, image_height=720, frame_rgb="stub"
    )

    assert run_tiled_inference(frame, _TileStubBackend([]), cfg) == []
    assert run_tiled_inference(frame, _TileStubBackend(RuntimeError("fail")), cfg) == []

    preds = [{"x1": 100.0, "y1": 100.0, "x2": 120.0, "y2": 120.0, "confidence": 0.8}]
    cands = run_tiled_inference(frame, _TileStubBackend(preds), cfg)
    assert len(cands) >= 1
    assert all(0.0 <= c.bbox.x1 < c.bbox.x2 <= 1280.0 for c in cands)


def test_roi_with_fallback() -> None:
    cfg = BallPipelineConfig(confidence_threshold=0.5)
    frame = FrameInput(
        video_id="v1", frame_index=5, pts=0.2, image_width=1920, image_height=1080, frame_rgb="stub"
    )
    roi = TileSpec(x_offset=400, y_offset=200, width=640, height=640)

    # Empty ROI triggers full-frame fallback -> NOT_DETECTED
    obs_empty = run_roi_with_fallback(frame, roi, _TileStubBackend([]), cfg)
    assert obs_empty.status == BallObservationStatus.NOT_DETECTED

    # Valid ROI detection -> DETECTED with global coordinates
    obs_det = run_roi_with_fallback(
        frame,
        roi,
        _TileStubBackend([{"x1": 100.0, "y1": 100.0, "x2": 120.0, "y2": 120.0, "confidence": 0.85}]),
        cfg,
    )
    assert obs_det.status == BallObservationStatus.DETECTED
    assert obs_det.selected_bbox is not None
    assert obs_det.selected_bbox.x1 >= 400.0
