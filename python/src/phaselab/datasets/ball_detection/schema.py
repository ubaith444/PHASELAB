"""Canonical schema for Phase 1.3.1 Football Ball Detection Dataset."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from enum import Enum
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, Field, model_validator


BALL_CLASS_NAME = "football"
BALL_CLASS_ID = 0


class FrameCategory(str, Enum):
    """Frame-level category for ball detection."""

    POSITIVE = "positive"
    NEGATIVE = "negative"
    IGNORE = "ignore"


class BallVisibility(str, Enum):
    """Visibility state of the football."""

    VISIBLE = "visible"
    PARTIAL = "partial"
    INVISIBLE = "invisible"
    UNCERTAIN = "uncertain"


class OcclusionLevel(str, Enum):
    """Occlusion level of the football."""

    NONE = "none"
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


class MotionBlurLevel(str, Enum):
    """Motion blur level of the football."""

    NONE = "none"
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


class BallScale(str, Enum):
    """Relative scale of the football in the frame."""

    TINY = "tiny"        # < 16x16 px
    SMALL = "small"      # 16x16 to 32x32 px
    MEDIUM = "medium"    # 32x32 to 64x64 px
    LARGE = "large"      # > 64x64 px


class AnnotationQuality(str, Enum):
    """Quality rating of the manual annotation."""

    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"
    DISPUTED = "disputed"


class NormalizedYOLOBBox(BaseModel):
    """Tight bounding box in normalized YOLO format: class_id x_center y_center width height."""

    class_id: int = Field(default=BALL_CLASS_ID, ge=0)
    x_center: float = Field(ge=0.0, le=1.0)
    y_center: float = Field(ge=0.0, le=1.0)
    width: float = Field(gt=0.0, le=1.0)
    height: float = Field(gt=0.0, le=1.0)

    @model_validator(mode="after")
    def _validate_bounds(self) -> NormalizedYOLOBBox:
        if self.class_id != BALL_CLASS_ID:
            raise ValueError(
                f"Only class_id={BALL_CLASS_ID} ('{BALL_CLASS_NAME}') is allowed, got {self.class_id}."
            )
        half_w = self.width / 2.0
        half_h = self.height / 2.0
        if self.x_center - half_w < -1e-6 or self.x_center + half_w > 1.0 + 1e-6:
            raise ValueError("Normalized bounding box exceeds horizontal [0, 1] image bounds.")
        if self.y_center - half_h < -1e-6 or self.y_center + half_h > 1.0 + 1e-6:
            raise ValueError("Normalized bounding box exceeds vertical [0, 1] image bounds.")
        return self

    def to_yolo_line(self) -> str:
        """Format as a single YOLO label line."""
        return f"{self.class_id} {self.x_center:.6f} {self.y_center:.6f} {self.width:.6f} {self.height:.6f}"

    @classmethod
    def from_yolo_line(cls, line: str) -> NormalizedYOLOBBox:
        """Parse a YOLO label line."""
        parts = line.strip().split()
        if len(parts) != 5:
            raise ValueError(f"Expected 5 fields in YOLO line, got {len(parts)}: '{line}'")
        return cls(
            class_id=int(parts[0]),
            x_center=float(parts[1]),
            y_center=float(parts[2]),
            width=float(parts[3]),
            height=float(parts[4]),
        )

    @classmethod
    def from_xyxy(cls, x1: float, y1: float, x2: float, y2: float, img_w: int, img_h: int) -> NormalizedYOLOBBox:
        """Convert absolute XYXY pixel coordinates to normalized YOLO format."""
        if img_w <= 0 or img_h <= 0:
            raise ValueError("Image width and height must be positive.")
        if x2 <= x1 or y2 <= y1:
            raise ValueError("Invalid XYXY box: x2 must be > x1 and y2 must be > y1.")
        xc = ((x1 + x2) / 2.0) / img_w
        yc = ((y1 + y2) / 2.0) / img_h
        w = (x2 - x1) / img_w
        h = (y2 - y1) / img_h
        return cls(class_id=BALL_CLASS_ID, x_center=xc, y_center=yc, width=w, height=h)

    def iou(self, other: NormalizedYOLOBBox) -> float:
        """Compute Intersection over Union (IoU) with another normalized YOLO box."""
        ax1, ay1 = self.x_center - self.width / 2.0, self.y_center - self.height / 2.0
        ax2, ay2 = self.x_center + self.width / 2.0, self.y_center + self.height / 2.0
        bx1, by1 = other.x_center - other.width / 2.0, other.y_center - other.height / 2.0
        bx2, by2 = other.x_center + other.width / 2.0, other.y_center + other.height / 2.0

        ix1, iy1 = max(ax1, bx1), max(ay1, by1)
        ix2, iy2 = min(ax2, bx2), min(ay2, by2)
        inter = max(0.0, ix2 - ix1) * max(0.0, iy2 - iy1)
        if inter <= 0.0:
            return 0.0
        area_a = self.width * self.height
        area_b = other.width * other.height
        union = area_a + area_b - inter
        return inter / union if union > 0.0 else 0.0


class BallBoxAnnotation(BaseModel):
    """Single manually annotated football instance with quality metadata."""

    bbox: NormalizedYOLOBBox
    visibility: BallVisibility = BallVisibility.VISIBLE
    occlusion: OcclusionLevel = OcclusionLevel.NONE
    motion_blur: MotionBlurLevel = MotionBlurLevel.NONE
    ball_scale: BallScale = BallScale.SMALL
    annotation_quality: AnnotationQuality = AnnotationQuality.HIGH

    @model_validator(mode="after")
    def _forbid_invisible_or_uncertain_labels(self) -> BallBoxAnnotation:
        if self.visibility in (BallVisibility.INVISIBLE, BallVisibility.UNCERTAIN):
            raise ValueError(
                f"Cannot invent a bounding box for visibility='{self.visibility.value}'. "
                "Use FrameCategory.IGNORE or FrameCategory.NEGATIVE without boxes."
            )
        return self


class BallFrameAnnotation(BaseModel):
    """Frame-level annotation record for the football ball detection dataset."""

    frame_id: str = Field(min_length=1)
    match_id: str = Field(min_length=1)
    video_id: str = Field(min_length=1)
    frame_index: int = Field(ge=0)
    timestamp_sec: float = Field(ge=0.0)
    image_path: str = Field(min_length=1)
    label_path: str = Field(min_length=1)
    width: int = Field(gt=0)
    height: int = Field(gt=0)
    category: FrameCategory
    annotator_id: str = Field(min_length=1)
    reviewer_id: str | None = None
    review_status: Literal["unreviewed", "approved", "disputed", "resolved"] = "unreviewed"
    annotations: list[BallBoxAnnotation] = Field(default_factory=list)
    notes: str = ""
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    @model_validator(mode="after")
    def _validate_category_consistency(self) -> BallFrameAnnotation:
        if self.category == FrameCategory.POSITIVE and len(self.annotations) == 0:
            raise ValueError("Positive frames must contain at least one BallBoxAnnotation.")
        if self.category in (FrameCategory.NEGATIVE, FrameCategory.IGNORE) and len(self.annotations) > 0:
            raise ValueError(
                f"Frames with category='{self.category.value}' must have 0 bounding boxes."
            )
        return self


def export_ball_annotation_schema(output_path: Path) -> Path:
    """Export JSON schema for BallFrameAnnotation."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    schema = BallFrameAnnotation.model_json_schema()
    output_path.write_text(json.dumps(schema, indent=2), encoding="utf-8")
    return output_path
