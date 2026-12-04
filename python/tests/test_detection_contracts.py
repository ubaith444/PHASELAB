"""Tests for Phase 1.2.5 versioned DetectionObservation data contract."""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from phaselab.models.detection.contracts import (
    DETECTION_SCHEMA_VERSION,
    DetectionModelProvenance,
    DetectionObservation,
)
from phaselab.models.detection.schemas import BoundingBox


def _valid_provenance() -> DetectionModelProvenance:
    return DetectionModelProvenance(
        model_name="yolo11n",
        model_version="ultralytics-8.4.226",
        weights_sha256="0" * 64,
        framework="ultralytics",
        framework_version="8.4.226",
        inference_device="cpu",
        inference_resolution=(640, 640),
        conf_threshold=0.25,
        iou_threshold=0.45,
        preprocessing_config={"letterbox_enabled": True},
    )


def _valid_observation(**overrides: object) -> DetectionObservation:
    payload: dict[str, object] = {
        "schema_version": DETECTION_SCHEMA_VERSION,
        "detection_id": "det-001",
        "video_id": "vid-001",
        "processing_job_id": "job-001",
        "frame_index": 12,
        "timestamp_ms": 480.0,
        "class_id": 0,
        "class_name": "person",
        "confidence": 0.87,
        "bbox": BoundingBox(x1=100.0, y1=150.0, x2=180.0, y2=350.0),
        "coordinate_space": "original_frame_pixels",
        "frame_width": 1280,
        "frame_height": 720,
        "model_provenance": _valid_provenance(),
    }
    payload.update(overrides)
    return DetectionObservation(**payload)  # type: ignore[arg-type]


def test_valid_observation_and_json_roundtrip() -> None:
    obs = _valid_observation()
    assert obs.schema_version == DETECTION_SCHEMA_VERSION
    assert obs.track_id is None
    assert obs.player_id is None

    raw_json = obs.model_dump_json()
    restored = DetectionObservation.model_validate_json(raw_json)
    assert restored == obs


def test_invalid_confidence_rejected() -> None:
    with pytest.raises(ValidationError):
        _valid_observation(confidence=1.05)
    with pytest.raises(ValidationError):
        _valid_observation(confidence=-0.1)


def test_negative_frame_index_or_timestamp_rejected() -> None:
    with pytest.raises(ValidationError):
        _valid_observation(frame_index=-1)
    with pytest.raises(ValidationError):
        _valid_observation(timestamp_ms=-5.0)


def test_invalid_bbox_and_out_of_frame_rejected() -> None:
    with pytest.raises(ValidationError):
        _valid_observation(bbox=BoundingBox(x1=200.0, y1=100.0, x2=100.0, y2=300.0))
    with pytest.raises(ValidationError):
        _valid_observation(bbox=BoundingBox(x1=100.0, y1=100.0, x2=1300.0, y2=300.0))
    with pytest.raises(ValidationError):
        _valid_observation(bbox=BoundingBox(x1=100.0, y1=100.0, x2=float("nan"), y2=300.0))


def test_missing_identifiers_or_provenance_rejected() -> None:
    with pytest.raises(ValidationError):
        _valid_observation(detection_id="   ")
    with pytest.raises(ValidationError):
        _valid_observation(model_provenance=None)


def test_schema_version_validation() -> None:
    with pytest.raises(ValidationError):
        _valid_observation(schema_version="v1")
