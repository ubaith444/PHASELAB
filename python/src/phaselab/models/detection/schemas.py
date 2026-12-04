"""Data contracts and structured exceptions for Phase 1.2 player detection."""

from __future__ import annotations

import math
from datetime import datetime, timezone
from typing import Any, Literal

from pydantic import BaseModel, Field, model_validator

from phaselab.models.detection.taxonomy import (
    DetectionClassId,
    DetectionClassName,
    VisibilityState,
    validate_detection_class,
)


class DetectionError(Exception):
    """Base structured error for player detection."""

    def __init__(self, code: str, message: str, details: dict[str, Any] | None = None) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.details = details or {}


class ModelLoadError(DetectionError):
    """Raised when model weights are missing, corrupted, or fail to initialize."""

    def __init__(self, message: str, details: dict[str, Any] | None = None) -> None:
        super().__init__("MODEL_LOAD_ERROR", message, details)


class InferenceError(DetectionError):
    """Raised when model inference fails at runtime."""

    def __init__(self, message: str, details: dict[str, Any] | None = None) -> None:
        super().__init__("INFERENCE_ERROR", message, details)


class DetectionValidationError(DetectionError):
    """Raised when detection outputs violate geometric or schema invariants."""

    def __init__(self, message: str, details: dict[str, Any] | None = None) -> None:
        super().__init__("DETECTION_VALIDATION_ERROR", message, details)


class BoundingBox(BaseModel):
    """Axis-aligned bounding box in original-frame pixel coordinates."""

    x1: float = Field(ge=0.0)
    y1: float = Field(ge=0.0)
    x2: float = Field(gt=0.0)
    y2: float = Field(gt=0.0)

    @model_validator(mode="after")
    def _check_finite_and_ordering(self) -> "BoundingBox":
        coords = (self.x1, self.y1, self.x2, self.y2)
        if not all(math.isfinite(c) for c in coords):
            raise ValueError("BoundingBox coordinates must be finite")
        if self.x2 <= self.x1 or self.y2 <= self.y1:
            raise ValueError("BoundingBox requires x2 > x1 and y2 > y1")
        return self


class ModelProvenance(BaseModel):
    """Reproducibility and audit metadata for a detection run."""

    model_name: str
    model_version: str
    weight_sha256: str
    framework_versions: dict[str, str]
    inference_config: dict[str, Any]
    preprocessing_config: dict[str, Any] = Field(default_factory=dict)
    source_video_id: str
    frame_index: int = Field(ge=0)
    original_width: int = Field(gt=0)
    original_height: int = Field(gt=0)
    inference_width: int = Field(default=640, gt=0)
    inference_height: int = Field(default=640, gt=0)
    run_id: str
    git_commit: str | None = None
    created_at_utc: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class PlayerDetection(BaseModel):
    """Single person/player-candidate detection in a single frame.

    Note: detection_id is ephemeral and per-frame. track_id and player_id
    remain None until downstream tracking and Re-ID phases.
    """

    detection_id: str
    frame_index: int = Field(ge=0)
    timestamp_sec: float | None = Field(default=None, ge=0.0)
    class_id: int = Field(default=DetectionClassId.PERSON.value, ge=0)
    class_name: str = DetectionClassName.PERSON.value
    confidence: float = Field(ge=0.0, le=1.0)
    bbox: BoundingBox
    video_id: str
    job_id: str
    visibility: VisibilityState = VisibilityState.UNKNOWN
    track_id: str | None = None
    player_id: str | None = None

    @model_validator(mode="after")
    def _validate_detection_invariants(self) -> "PlayerDetection":
        if not math.isfinite(self.confidence):
            raise ValueError("confidence must be finite")
        validate_detection_class(self.class_id, self.class_name)
        return self


class FrameDetections(BaseModel):
    """All validated detections for a single frame with full provenance."""

    video_id: str
    job_id: str
    frame_index: int = Field(ge=0)
    timestamp_sec: float | None = Field(default=None, ge=0.0)
    frame_width: int = Field(gt=0)
    frame_height: int = Field(gt=0)
    detections: list[PlayerDetection]
    provenance: ModelProvenance
