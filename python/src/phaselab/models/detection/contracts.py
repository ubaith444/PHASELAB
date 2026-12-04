"""Strict, versioned Pydantic v2 data contracts for Phase 1.2.5 detection observations."""

from __future__ import annotations

import math
import re
from typing import Any, Literal

from pydantic import BaseModel, Field, field_validator, model_validator

from phaselab.models.detection.schemas import BoundingBox
from phaselab.models.detection.taxonomy import (
    DetectionClassId,
    DetectionClassName,
    validate_detection_class,
)

DETECTION_SCHEMA_VERSION = "1.0.0"
_SEMVER_RE = re.compile(r"^\d+\.\d+\.\d+$")
_SHA256_RE = re.compile(r"^[0-9a-fA-F]{64}$")


class DetectionModelProvenance(BaseModel):
    """Reproducibility metadata for a detection observation."""

    model_name: str = Field(min_length=1)
    model_version: str = Field(min_length=1)
    weights_sha256: str = Field(min_length=64, max_length=64)
    framework: str = Field(min_length=1)
    framework_version: str = Field(min_length=1)
    inference_device: str = Field(min_length=1)
    inference_resolution: tuple[int, int]
    conf_threshold: float = Field(ge=0.0, le=1.0)
    iou_threshold: float = Field(ge=0.0, le=1.0)
    preprocessing_config: dict[str, Any] = Field(default_factory=dict)

    @field_validator("weights_sha256")
    @classmethod
    def _validate_sha256(cls, value: str) -> str:
        if not _SHA256_RE.match(value):
            raise ValueError("weights_sha256 must be a 64-character hex SHA-256 digest")
        return value.lower()

    @field_validator("inference_resolution")
    @classmethod
    def _validate_resolution(cls, value: tuple[int, int]) -> tuple[int, int]:
        w, h = value
        if w <= 0 or h <= 0:
            raise ValueError("inference_resolution dimensions must be positive")
        return value


class DetectionObservation(BaseModel):
    """Versioned contract for a single person/player-candidate detection observation.

    Explicitly distinct from tracking IDs (`track_id`) and real-world player
    identities (`player_id`), which are not produced by Phase 1.2 detection.
    """

    schema_version: str = DETECTION_SCHEMA_VERSION
    detection_id: str = Field(min_length=1)
    video_id: str = Field(min_length=1)
    processing_job_id: str = Field(min_length=1)
    frame_index: int = Field(ge=0)
    timestamp_ms: float = Field(ge=0.0)
    class_id: int = Field(default=DetectionClassId.PERSON.value, ge=0)
    class_name: str = DetectionClassName.PERSON.value
    confidence: float = Field(ge=0.0, le=1.0)
    bbox: BoundingBox
    coordinate_space: Literal["original_frame_pixels"] = "original_frame_pixels"
    frame_width: int = Field(gt=0)
    frame_height: int = Field(gt=0)
    model_provenance: DetectionModelProvenance
    track_id: None = None
    player_id: None = None

    @field_validator("schema_version")
    @classmethod
    def _validate_schema_version(cls, value: str) -> str:
        if not _SEMVER_RE.match(value):
            raise ValueError(f"Invalid schema_version '{value}'; expected semver X.Y.Z")
        return value

    @field_validator("detection_id", "video_id", "processing_job_id")
    @classmethod
    def _validate_non_empty_id(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("Identifier must not be empty or whitespace")
        return value

    @model_validator(mode="after")
    def _validate_observation_invariants(self) -> "DetectionObservation":
        if not math.isfinite(self.timestamp_ms):
            raise ValueError("timestamp_ms must be finite")
        if not math.isfinite(self.confidence):
            raise ValueError("confidence must be finite")
        validate_detection_class(self.class_id, self.class_name)
        if self.bbox.x2 > float(self.frame_width) or self.bbox.y2 > float(self.frame_height):
            raise ValueError(
                f"BoundingBox ({self.bbox.x1}, {self.bbox.y1}, {self.bbox.x2}, {self.bbox.y2}) "
                f"exceeds frame dimensions ({self.frame_width}x{self.frame_height})"
            )
        return self
