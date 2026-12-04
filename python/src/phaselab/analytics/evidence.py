"""Phase 3.0: Standardized analytical evidence contracts."""

from __future__ import annotations

from datetime import datetime, timezone
from enum import Enum
from typing import Any

from pydantic import BaseModel, Field


class MeasurementStatus(str, Enum):
    OBSERVED = "OBSERVED"
    CALIBRATED = "CALIBRATED"
    DERIVED = "DERIVED"
    ESTIMATED = "ESTIMATED"
    UNAVAILABLE = "UNAVAILABLE"


class MeasurementQuality(BaseModel):
    status: MeasurementStatus
    is_valid: bool
    quality_score: float = Field(ge=0.0, le=1.0)
    rejection_reasons: list[str] = Field(default_factory=list)


class CoverageReport(BaseModel):
    total_expected_frames: int = Field(ge=0)
    observed_frames: int = Field(ge=0)
    coverage_ratio: float = Field(ge=0.0, le=1.0)
    missing_gaps: int = Field(ge=0)


class UncertaintyReport(BaseModel):
    confidence: float = Field(ge=0.0, le=1.0)
    is_sufficient_evidence: bool
    uncertainty_reasons: list[str] = Field(default_factory=list)


class EvidenceReference(BaseModel):
    match_id: str | None = None
    video_id: str
    job_id: str
    calibration_id: str | None = None
    coordinate_system: str = "pitch_meters_105x68"
    algorithm_version: str
    config_hash: str


class AnalyticalResult(BaseModel):
    metric_name: str
    value: Any | None = None
    unit: str | None = None
    quality: MeasurementQuality
    coverage: CoverageReport
    uncertainty: UncertaintyReport
    evidence: EvidenceReference
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
