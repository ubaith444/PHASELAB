"""Canonical, versioned football annotation schemas (M4)."""

from __future__ import annotations

from enum import Enum
from typing import Any

from pydantic import BaseModel, Field, model_validator


class ObjectType(str, Enum):
    """Canonical physical object classes."""

    PLAYER = "PLAYER"
    BALL = "BALL"
    PERSON = "PERSON"


class RoleType(str, Enum):
    """Semantic role attribute (separate from ObjectType)."""

    GOALKEEPER = "GOALKEEPER"
    REFEREE = "REFEREE"
    UNKNOWN = "UNKNOWN"


class TeamSide(str, Enum):
    """Semantic team attribute (separate from ObjectType)."""

    HOME = "HOME"
    AWAY = "AWAY"
    UNKNOWN = "UNKNOWN"


class VisibilityState(str, Enum):
    """Visibility / occlusion / uncertainty state."""

    VISIBLE = "VISIBLE"
    PARTIALLY_OCCLUDED = "PARTIALLY_OCCLUDED"
    HEAVILY_OCCLUDED = "HEAVILY_OCCLUDED"
    TRUNCATED = "TRUNCATED"
    UNCERTAIN = "UNCERTAIN"


class ReviewStatus(str, Enum):
    """Human review status for an individual annotation."""

    UNREVIEWED = "UNREVIEWED"
    REVIEWED = "REVIEWED"
    APPROVED = "APPROVED"
    DISPUTED = "DISPUTED"


class FrameAnnotationStatus(str, Enum):
    """Distinguishes unannotated frames from reviewed empty frames."""

    UNANNOTATED = "UNANNOTATED"
    REVIEWED_EMPTY = "REVIEWED_EMPTY"
    ANNOTATED = "ANNOTATED"


class TaskProtocol(str, Enum):
    """Four separate task-specific annotation protocols."""

    PLAYER_DETECTION = "PLAYER_DETECTION"
    BALL_DETECTION = "BALL_DETECTION"
    PLAYER_TRACKING = "PLAYER_TRACKING"
    TEAM_CLASSIFICATION = "TEAM_CLASSIFICATION"


class BoundingBoxXYXY(BaseModel):
    """Bounding box in XYXY absolute pixel coordinates on original decoded frames."""

    x1: float = Field(ge=0.0)
    y1: float = Field(ge=0.0)
    x2: float = Field(gt=0.0)
    y2: float = Field(gt=0.0)

    @model_validator(mode="after")
    def _validate_order(self) -> BoundingBoxXYXY:
        if self.x2 <= self.x1:
            raise ValueError(f"x2 ({self.x2}) must be > x1 ({self.x1}).")
        if self.y2 <= self.y1:
            raise ValueError(f"y2 ({self.y2}) must be > y1 ({self.y1}).")
        return self

    def validate_within_frame(self, width: int, height: int) -> None:
        if self.x2 > width or self.y2 > height:
            raise ValueError(
                f"Box ({self.x1}, {self.y1}, {self.x2}, {self.y2}) exceeds frame ({width}x{height})."
            )

    def to_xywh(self) -> tuple[float, float, float, float]:
        return (self.x1, self.y1, self.x2 - self.x1, self.y2 - self.y1)


class AnnotationObject(BaseModel):
    """Single annotated object instance."""

    annotation_id: str = Field(min_length=1)
    object_type: ObjectType
    role: RoleType = RoleType.UNKNOWN
    team: TeamSide = TeamSide.UNKNOWN
    bbox: BoundingBoxXYXY
    visibility: VisibilityState = VisibilityState.VISIBLE
    occluded: bool = False
    truncated: bool = False
    uncertain: bool = False
    review_status: ReviewStatus = ReviewStatus.UNREVIEWED
    # Temporal track ID only; never confuse with real player identity.
    track_id: int | None = Field(default=None, ge=1)


class FrameAnnotationRecord(BaseModel):
    """Canonical frame-level annotation record (source of truth)."""

    schema_version: str = "1.0.0"
    task_protocol: TaskProtocol
    match_id: str = Field(min_length=1)
    video_id: str = Field(min_length=1)
    camera_id: str = Field(min_length=1)
    frame_index: int = Field(ge=0)
    pts: float | None = Field(default=None, ge=0.0)
    timebase: str = Field(min_length=1)
    frame_width: int = Field(gt=0)
    frame_height: int = Field(gt=0)
    frame_status: FrameAnnotationStatus
    objects: list[AnnotationObject] = Field(default_factory=list)

    @model_validator(mode="after")
    def _validate_frame_consistency(self) -> FrameAnnotationRecord:
        if self.frame_status == FrameAnnotationStatus.REVIEWED_EMPTY and self.objects:
            raise ValueError("REVIEWED_EMPTY frame cannot contain objects.")
        if self.frame_status == FrameAnnotationStatus.UNANNOTATED and self.objects:
            raise ValueError("UNANNOTATED frame cannot contain objects.")
        for obj in self.objects:
            obj.bbox.validate_within_frame(self.frame_width, self.frame_height)
        return self


def export_annotation_json_schema() -> dict[str, Any]:
    """Return the JSON Schema for FrameAnnotationRecord."""
    return FrameAnnotationRecord.model_json_schema()
