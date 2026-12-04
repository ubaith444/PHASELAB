"""Tests for Phase 1.3.1 ball annotation protocol, match splits, and quality checks."""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from phaselab.datasets.ball_annotation_protocol import (
    AnnotationStatus,
    BallAnnotationRecord,
    BallVisibility,
    BlurLevel,
    MatchSplitConfig,
    run_annotation_quality_checks,
)


def _base_record(**overrides: object) -> dict[str, object]:
    data: dict[str, object] = {
        "video_id": "vid_abc123",
        "match_id": "isl_2023_24_cfc_01",
        "frame_index": 100,
        "pts": 4.0,
        "image_width": 1920,
        "image_height": 1080,
        "bbox": {"x1": 500.0, "y1": 300.0, "x2": 520.0, "y2": 320.0},
        "centre_x": 510.0,
        "centre_y": 310.0,
        "visibility": BallVisibility.VISIBLE,
        "blur_level": BlurLevel.NONE,
        "annotation_status": AnnotationStatus.APPROVED,
        "annotator_id": "ann_1",
        "reviewer_id": "rev_1",
        "annotation_version": "1.3.1",
    }
    data.update(overrides)
    return data


def test_valid_visible_and_non_locatable_records() -> None:
    rec = BallAnnotationRecord.model_validate(_base_record())
    assert rec.visibility == BallVisibility.VISIBLE

    for vis in (
        BallVisibility.OUT_OF_FRAME,
        BallVisibility.AMBIGUOUS,
        BallVisibility.UNUSABLE_FRAME,
    ):
        non_loc = BallAnnotationRecord.model_validate(
            _base_record(visibility=vis, bbox=None, centre_x=None, centre_y=None)
        )
        assert non_loc.bbox is None


def test_rejects_missing_bbox_for_visible_and_bbox_for_out_of_frame() -> None:
    with pytest.raises(ValidationError):
        BallAnnotationRecord.model_validate(_base_record(bbox=None, centre_x=None, centre_y=None))

    with pytest.raises(ValidationError):
        BallAnnotationRecord.model_validate(_base_record(visibility=BallVisibility.OUT_OF_FRAME))


def test_rejects_out_of_bounds_bbox_and_bad_reviewer() -> None:
    with pytest.raises(ValidationError):
        BallAnnotationRecord.model_validate(
            _base_record(bbox={"x1": 1910.0, "y1": 300.0, "x2": 1930.0, "y2": 320.0}, centre_x=1915.0)
        )

    with pytest.raises(ValidationError):
        BallAnnotationRecord.model_validate(_base_record(reviewer_id="ann_1"))


def test_match_split_prevents_leakage() -> None:
    cfg = MatchSplitConfig(train=["m1", "m2"], val=["m3"], test=["m4"])
    assert cfg.split_unit == "match_id"

    with pytest.raises(ValidationError):
        MatchSplitConfig(train=["m1", "m2"], val=["m2"], test=["m4"])


def test_quality_checks_detect_duplicates_invalid_and_disputes() -> None:
    records = [
        _base_record(frame_index=10),
        _base_record(frame_index=10),  # duplicate
        _base_record(frame_index=11, annotation_status=AnnotationStatus.DISPUTED),
        _base_record(frame_index=12, bbox=None),  # invalid
    ]
    report = run_annotation_quality_checks(records)
    assert report["total_records"] == 4
    assert report["valid_count"] == 3
    assert report["invalid_count"] == 1
    assert report["duplicate_count"] == 1
    assert report["disputed_count"] == 1
    assert report["passed"] is False
