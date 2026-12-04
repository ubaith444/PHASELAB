"""Tests for Phase 1.2.3 detection taxonomy, class validation, and schema alignment."""

from __future__ import annotations

import pytest

from phaselab.models.detection.schemas import BoundingBox, PlayerDetection
from phaselab.models.detection.taxonomy import (
    ACTIVE_CLASS_IDS,
    DetectionClassId,
    DetectionClassName,
    VisibilityState,
    is_active_class,
    validate_detection_class,
)


def test_active_taxonomy_constants() -> None:
    assert ACTIVE_CLASS_IDS == (0,)
    assert DetectionClassId.PERSON.value == 0
    assert DetectionClassName.PERSON.value == "person"
    assert is_active_class(0) is True
    assert is_active_class(32) is False  # ball excluded


def test_validate_detection_class_valid_and_invalid() -> None:
    assert validate_detection_class(0, "person") == DetectionClassName.PERSON

    # Ball (COCO 32) is explicitly excluded in Phase 1.2
    with pytest.raises(ValueError, match="excluded in Phase 1.2"):
        validate_detection_class(32, "sports ball")

    # Unknown class ID
    with pytest.raises(ValueError, match="Unsupported detection class_id"):
        validate_detection_class(99, "referee")

    # Mismatched class name
    with pytest.raises(ValueError, match="does not match class_id"):
        validate_detection_class(0, "player")


def test_player_detection_schema_enforces_taxonomy_and_visibility() -> None:
    bbox = BoundingBox(x1=10.0, y1=20.0, x2=50.0, y2=80.0)
    det = PlayerDetection(
        detection_id="det-1",
        frame_index=0,
        timestamp_sec=0.0,
        class_id=0,
        class_name="person",
        confidence=0.9,
        bbox=bbox,
        video_id="vid-1",
        job_id="job-1",
    )
    assert det.visibility == VisibilityState.UNKNOWN
    assert det.track_id is None
    assert det.player_id is None

    # Reject excluded ball class in PlayerDetection
    with pytest.raises(ValueError, match="excluded in Phase 1.2"):
        PlayerDetection(
            detection_id="det-2",
            frame_index=0,
            class_id=32,
            class_name="sports ball",
            confidence=0.8,
            bbox=bbox,
            video_id="vid-1",
            job_id="job-1",
        )
