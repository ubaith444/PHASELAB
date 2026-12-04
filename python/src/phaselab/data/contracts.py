"""1.7.2 Versioned Pydantic v2 data contracts."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field, model_validator

SCHEMA_VERSION_1_7 = "1.7.0"


class VideoMetadataContract(BaseModel):
    schema_version: str = SCHEMA_VERSION_1_7
    video_id: str = Field(min_length=1)
    match_id: str | None = None
    sha256: str = Field(min_length=64, max_length=64)
    fps: float = Field(gt=0.0)
    width: int = Field(gt=0)
    height: int = Field(gt=0)
    frame_count: int = Field(ge=0)


class FrameRecordContract(BaseModel):
    schema_version: str = SCHEMA_VERSION_1_7
    job_id: str = Field(min_length=1)
    video_id: str = Field(min_length=1)
    match_id: str | None = None
    frame_index: int = Field(ge=0)
    pts: float = Field(ge=0.0)
    timestamp_ms: float = Field(ge=0.0)


class PlayerDetectionContract(BaseModel):
    schema_version: str = SCHEMA_VERSION_1_7
    detection_id: str = Field(min_length=1)
    job_id: str = Field(min_length=1)
    video_id: str = Field(min_length=1)
    match_id: str | None = None
    frame_index: int = Field(ge=0)
    timestamp_ms: float = Field(ge=0.0)
    coordinate_system: str = "pixel_xyxy"
    x1: float = Field(ge=0.0)
    y1: float = Field(ge=0.0)
    x2: float = Field(gt=0.0)
    y2: float = Field(gt=0.0)
    confidence: float = Field(ge=0.0, le=1.0)

    @model_validator(mode="after")
    def _check_box(self) -> PlayerDetectionContract:
        if self.x2 <= self.x1 or self.y2 <= self.y1:
            raise ValueError("Invalid bbox: x2 > x1 and y2 > y1 required")
        return self


class BallDetectionContract(BaseModel):
    schema_version: str = SCHEMA_VERSION_1_7
    detection_id: str | None = None
    job_id: str = Field(min_length=1)
    video_id: str = Field(min_length=1)
    match_id: str | None = None
    frame_index: int = Field(ge=0)
    timestamp_ms: float = Field(ge=0.0)
    status: str = Field(min_length=1)  # DETECTED / MISSING
    coordinate_system: str = "pixel_xyxy"
    x1: float | None = Field(default=None, ge=0.0)
    y1: float | None = Field(default=None, ge=0.0)
    x2: float | None = Field(default=None, gt=0.0)
    y2: float | None = Field(default=None, gt=0.0)
    confidence: float | None = Field(default=None, ge=0.0, le=1.0)


class TrackingObservationContract(BaseModel):
    schema_version: str = SCHEMA_VERSION_1_7
    observation_id: str = Field(min_length=1)
    job_id: str = Field(min_length=1)
    video_id: str = Field(min_length=1)
    match_id: str | None = None
    frame_index: int = Field(ge=0)
    timestamp_ms: float = Field(ge=0.0)
    detection_id: str = Field(min_length=1)
    track_id: str = Field(min_length=1)
    verified_player_id: str | None = None
    x1: float = Field(ge=0.0)
    y1: float = Field(ge=0.0)
    x2: float = Field(gt=0.0)
    y2: float = Field(gt=0.0)
    confidence: float = Field(ge=0.0, le=1.0)


class TeamClassificationContract(BaseModel):
    schema_version: str = SCHEMA_VERSION_1_7
    job_id: str = Field(min_length=1)
    match_id: str | None = None
    track_id: str = Field(min_length=1)
    verified_player_id: str | None = None
    predicted_affiliation: str = "UNKNOWN"
    predicted_role: str = "UNKNOWN"
    final_affiliation: str = "UNKNOWN"
    final_role: str = "UNKNOWN"
    is_verified: bool = False
    confidence: float = Field(ge=0.0, le=1.0)


class ProcessingJobContract(BaseModel):
    schema_version: str = SCHEMA_VERSION_1_7
    job_id: str = Field(min_length=1)
    video_id: str = Field(min_length=1)
    match_id: str | None = None
    status: str = Field(min_length=1)
    started_at: datetime
    ended_at: datetime | None = None


class ArtifactMetadataContract(BaseModel):
    schema_version: str = SCHEMA_VERSION_1_7
    artifact_id: str = Field(min_length=1)
    job_id: str = Field(min_length=1)
    artifact_type: str = Field(min_length=1)
    format: str = Field(min_length=1)
    storage_uri: str = Field(min_length=1)
    file_size_bytes: int = Field(ge=0)
    sha256: str = Field(min_length=64, max_length=64)
    row_count: int | None = Field(default=None, ge=0)
    created_at: datetime


class ProvenanceMetadataContract(BaseModel):
    schema_version: str = SCHEMA_VERSION_1_7
    job_id: str = Field(min_length=1)
    video_id: str = Field(min_length=1)
    video_sha256: str = Field(min_length=64, max_length=64)
    match_id: str | None = None
    dataset_version: str | None = None
    annotation_version: str | None = None
    model_name: str = Field(min_length=1)
    model_version: str = Field(min_length=1)
    model_weights_sha256: str = Field(min_length=1)
    tracker_config: dict[str, Any] = Field(default_factory=dict)
    classifier_config: dict[str, Any] = Field(default_factory=dict)
    git_commit: str = Field(min_length=1)
    python_version: str = Field(min_length=1)
    dependency_versions: dict[str, str] = Field(default_factory=dict)
    parameters: dict[str, Any] = Field(default_factory=dict)
    seed: int | None = None
    device: str = "cpu"
    started_at: datetime
    ended_at: datetime | None = None
    status: str = Field(min_length=1)
    errors: list[str] = Field(default_factory=list)
    artifact_ids: list[str] = Field(default_factory=list)


class EvaluationResultContract(BaseModel):
    schema_version: str = SCHEMA_VERSION_1_7
    job_id: str = Field(min_length=1)
    dataset_version: str = Field(min_length=1)
    metrics: dict[str, float] = Field(default_factory=dict)
    created_at: datetime
