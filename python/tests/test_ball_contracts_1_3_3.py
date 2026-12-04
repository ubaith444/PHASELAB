"""Tests for Phase 1.3.3 independent ball-detection contracts."""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from phaselab.core.detection.ball.contracts import (
    BallBoundingBox,
    BallCandidate,
    BallFrameObservation,
    BallInferenceMetadata,
    BallObservationStatus,
)


def _meta(schema_version: str = "1.3.3") -> BallInferenceMetadata:
    return BallInferenceMetadata(
        model_name="yolo11n",
        model_version="11.0.0",
        configuration_id="ball_baseline_v1",
        schema_version=schema_version,
    )


def _bbox(x1: float = 100.0, y1: float = 200.0, x2: float = 120.0, y2: float = 220.0) -> BallBoundingBox:
    return BallBoundingBox(
        x1=x1,
        y1=y1,
        x2=x2,
        y2=y2,
        centre_x=(x1 + x2) / 2.0,
        centre_y=(y1 + y2) / 2.0,
    )


def test_valid_observation_states_and_deterministic_json() -> None:
    cand = BallCandidate(candidate_id="c1", bbox=_bbox(), confidence=0.88)
    obs = BallFrameObservation(
        video_id="vid_001",
        frame_index=42,
        pts=1.68,
        image_width=1920,
        image_height=1080,
        status=BallObservationStatus.DETECTED,
        selected_bbox=cand.bbox,
        confidence=0.88,
        candidates=(cand,),
        metadata=_meta(),
    )
    json_a = obs.model_dump_json()
    json_b = obs.model_dump_json()
    assert json_a == json_b
    restored = BallFrameObservation.model_validate_json(json_a)
    assert restored == obs

    uncertain = BallFrameObservation(
        video_id="vid_001",
        frame_index=43,
        pts=1.72,
        image_width=1920,
        image_height=1080,
        status=BallObservationStatus.UNCERTAIN,
        candidates=(cand, BallCandidate(candidate_id="c2", bbox=_bbox(300, 300, 315, 315), confidence=0.41)),
        reason="multiple_low_confidence_candidates",
        metadata=_meta(),
    )
    assert len(uncertain.candidates) == 2

    not_det = BallFrameObservation(
        video_id="vid_001",
        frame_index=44,
        pts=1.76,
        image_width=1920,
        image_height=1080,
        status=BallObservationStatus.NOT_DETECTED,
        metadata=_meta(),
    )
    assert not_det.selected_bbox is None

    invalid = BallFrameObservation(
        video_id="vid_001",
        frame_index=45,
        pts=1.80,
        image_width=1920,
        image_height=1080,
        status=BallObservationStatus.INVALID_FRAME,
        reason="corrupted_decode",
        metadata=_meta(),
    )
    assert invalid.reason == "corrupted_decode"


def test_invalid_bbox_geometry_and_boundaries() -> None:
    with pytest.raises(ValidationError):
        BallBoundingBox(x1=120.0, y1=200.0, x2=100.0, y2=220.0, centre_x=110.0, centre_y=210.0)

    with pytest.raises(ValidationError):
        BallBoundingBox(x1=100.0, y1=200.0, x2=120.0, y2=220.0, centre_x=125.0, centre_y=210.0)

    with pytest.raises(ValidationError):
        BallFrameObservation(
            video_id="vid_001",
            frame_index=0,
            pts=0.0,
            image_width=1920,
            image_height=1080,
            status=BallObservationStatus.DETECTED,
            selected_bbox=_bbox(1910.0, 200.0, 1930.0, 220.0),
            confidence=0.9,
            metadata=_meta(),
        )


def test_confidence_and_status_consistency_and_missing_metadata() -> None:
    with pytest.raises(ValidationError):
        BallCandidate(candidate_id="c1", bbox=_bbox(), confidence=1.2)

    with pytest.raises(ValidationError):
        BallFrameObservation(
            video_id="vid_001",
            frame_index=1,
            pts=0.04,
            image_width=1920,
            image_height=1080,
            status=BallObservationStatus.DETECTED,
            metadata=_meta(),
        )

    with pytest.raises(ValidationError):
        BallFrameObservation(
            video_id="vid_001",
            frame_index=1,
            pts=0.04,
            image_width=1920,
            image_height=1080,
            status=BallObservationStatus.INVALID_FRAME,
            metadata=_meta(),
        )

    with pytest.raises(ValidationError):
        BallInferenceMetadata(model_name="", model_version="1.0", configuration_id="cfg")
