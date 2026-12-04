"""Phase 1.3.1 Ball Annotation Protocol, Match Splits, and Quality Checks."""

from __future__ import annotations

from enum import Enum
from typing import Any

from pydantic import BaseModel, Field, model_validator

from phaselab.datasets.annotations import BoundingBoxXYXY


class BallVisibility(str, Enum):
    """Eight canonical ball visibility / frame states for Phase 1.3.1."""

    VISIBLE = "visible"
    SMALL_DISTANT = "small_distant"
    MOTION_BLURRED = "motion_blurred"
    PARTIALLY_OCCLUDED = "partially_occluded"
    FULLY_OCCLUDED = "fully_occluded"
    OUT_OF_FRAME = "out_of_frame"
    AMBIGUOUS = "ambiguous"
    UNUSABLE_FRAME = "unusable_frame"


class BlurLevel(str, Enum):
    """Motion blur severity."""

    NONE = "none"
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


class AnnotationStatus(str, Enum):
    """Review lifecycle status."""

    PENDING_REVIEW = "pending_review"
    APPROVED = "approved"
    DISPUTED = "disputed"
    REJECTED = "rejected"


_LOCATABLE_REQUIRED = {
    BallVisibility.VISIBLE,
    BallVisibility.SMALL_DISTANT,
    BallVisibility.MOTION_BLURRED,
    BallVisibility.PARTIALLY_OCCLUDED,
}

_NON_LOCATABLE = {
    BallVisibility.OUT_OF_FRAME,
    BallVisibility.AMBIGUOUS,
    BallVisibility.UNUSABLE_FRAME,
}


class BallAnnotationRecord(BaseModel):
    """Versioned Phase 1.3.1 ball annotation record."""

    video_id: str = Field(min_length=1)
    match_id: str = Field(min_length=1)
    frame_index: int = Field(ge=0)
    pts: float = Field(ge=0.0)
    image_width: int = Field(gt=0)
    image_height: int = Field(gt=0)
    bbox: BoundingBoxXYXY | None = None
    centre_x: float | None = Field(default=None, ge=0.0)
    centre_y: float | None = Field(default=None, ge=0.0)
    visibility: BallVisibility
    blur_level: BlurLevel
    annotation_status: AnnotationStatus = AnnotationStatus.PENDING_REVIEW
    annotator_id: str = Field(min_length=1)
    reviewer_id: str | None = None
    annotation_version: str = Field(default="1.3.1", min_length=1)

    @model_validator(mode="after")
    def _validate_protocol_rules(self) -> BallAnnotationRecord:
        has_bbox = self.bbox is not None
        has_centre = self.centre_x is not None and self.centre_y is not None

        if (self.centre_x is None) != (self.centre_y is None):
            raise ValueError("centre_x and centre_y must both be provided or both be null.")

        if self.visibility in _LOCATABLE_REQUIRED and (not has_bbox or not has_centre):
            raise ValueError(
                f"visibility={self.visibility.value} requires bbox, centre_x, and centre_y."
            )

        if self.visibility in _NON_LOCATABLE and (has_bbox or has_centre):
            raise ValueError(
                f"visibility={self.visibility.value} must have null bbox and centre coordinates."
            )

        if has_bbox and not has_centre:
            raise ValueError("centre_x and centre_y are required when bbox is present.")

        if self.bbox is not None:
            if self.bbox.x2 > self.image_width or self.bbox.y2 > self.image_height:
                raise ValueError("bbox coordinates exceed image_width/image_height bounds.")
            if self.centre_x is not None and not (self.bbox.x1 <= self.centre_x <= self.bbox.x2):
                raise ValueError("centre_x must lie within [bbox.x1, bbox.x2].")
            if self.centre_y is not None and not (self.bbox.y1 <= self.centre_y <= self.bbox.y2):
                raise ValueError("centre_y must lie within [bbox.y1, bbox.y2].")

        if self.annotation_status in {AnnotationStatus.APPROVED, AnnotationStatus.DISPUTED}:
            if not self.reviewer_id:
                raise ValueError(
                    f"reviewer_id is required when annotation_status={self.annotation_status.value}."
                )
            if self.reviewer_id == self.annotator_id:
                raise ValueError("reviewer_id must differ from annotator_id.")

        return self


class MatchSplitConfig(BaseModel):
    """Match-level train/val/test split definition preventing adjacent-frame leakage."""

    version: str = "1.3.1"
    split_unit: str = "match_id"
    train: list[str] = Field(default_factory=list)
    val: list[str] = Field(default_factory=list)
    test: list[str] = Field(default_factory=list)

    @model_validator(mode="after")
    def _validate_disjoint_matches(self) -> MatchSplitConfig:
        if self.split_unit != "match_id":
            raise ValueError("split_unit must be 'match_id' to prevent frame leakage.")
        train_set, val_set, test_set = set(self.train), set(self.val), set(self.test)
        overlap = (train_set & val_set) | (train_set & test_set) | (val_set & test_set)
        if overlap:
            raise ValueError(f"Match-level leakage detected across splits: {sorted(overlap)}")
        return self


def run_annotation_quality_checks(records: list[dict[str, Any]]) -> dict[str, Any]:
    """Validate raw annotation dicts and report completeness, duplicates, and disputes."""
    valid_records: list[BallAnnotationRecord] = []
    invalid_records: list[dict[str, Any]] = []
    seen_keys: set[tuple[str, int]] = set()
    duplicates: list[dict[str, Any]] = []
    unresolved_count = 0
    disputed_count = 0

    for idx, raw in enumerate(records):
        try:
            rec = BallAnnotationRecord.model_validate(raw)
        except Exception as exc:
            invalid_records.append({"index": idx, "error": str(exc)})
            continue

        key = (rec.video_id, rec.frame_index)
        if key in seen_keys:
            duplicates.append({"index": idx, "video_id": rec.video_id, "frame_index": rec.frame_index})
        else:
            seen_keys.add(key)

        if rec.annotation_status == AnnotationStatus.PENDING_REVIEW:
            unresolved_count += 1
        elif rec.annotation_status == AnnotationStatus.DISPUTED:
            disputed_count += 1

        valid_records.append(rec)

    return {
        "total_records": len(records),
        "valid_count": len(valid_records),
        "invalid_count": len(invalid_records),
        "duplicate_count": len(duplicates),
        "unresolved_count": unresolved_count,
        "disputed_count": disputed_count,
        "invalid_records": invalid_records,
        "duplicates": duplicates,
        "passed": len(invalid_records) == 0 and len(duplicates) == 0 and disputed_count == 0,
    }
