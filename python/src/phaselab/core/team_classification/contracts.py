"""Pydantic contracts for Phase 1.5 team and role classification."""

from __future__ import annotations

from datetime import datetime
from enum import Enum

from pydantic import BaseModel, Field, model_validator


class TeamAffiliation(str, Enum):
    """Independent team affiliation output."""

    HOME = "HOME"
    AWAY = "AWAY"
    OFFICIAL = "OFFICIAL"
    UNKNOWN = "UNKNOWN"


class PlayerRole(str, Enum):
    """Independent player role output."""

    OUTFIELD_PLAYER = "OUTFIELD_PLAYER"
    GOALKEEPER = "GOALKEEPER"
    REFEREE = "REFEREE"
    UNKNOWN = "UNKNOWN"


class UncertaintyReason(str, Enum):
    """Explicit reasons for preserving uncertainty instead of forcing a label."""

    INSUFFICIENT_OBSERVATIONS = "INSUFFICIENT_OBSERVATIONS"
    LOW_CROP_QUALITY = "LOW_CROP_QUALITY"
    CONFLICTING_EVIDENCE = "CONFLICTING_EVIDENCE"
    SIMILAR_KITS = "SIMILAR_KITS"
    MISSING_MATCH_METADATA = "MISSING_MATCH_METADATA"
    UNVERIFIED_CLUSTER_MAPPING = "UNVERIFIED_CLUSTER_MAPPING"


class DatasetSplit(str, Enum):
    """Match-level dataset split."""

    TRAIN = "train"
    DEV = "dev"
    EVAL = "eval"


class CropQualityTier(str, Enum):
    """Discrete crop quality state."""

    HIGH = "HIGH"
    MEDIUM = "MEDIUM"
    LOW = "LOW"
    REJECTED = "REJECTED"


class VerificationDecision(str, Enum):
    """Analyst verification decision."""

    CONFIRM = "CONFIRM"
    REJECT = "REJECT"
    CORRECT = "CORRECT"
    UNKNOWN = "UNKNOWN"


class BoundingBox(BaseModel):
    """2D pixel bounding box (x1, y1, x2, y2)."""

    x1: float = Field(ge=0.0)
    y1: float = Field(ge=0.0)
    x2: float = Field(gt=0.0)
    y2: float = Field(gt=0.0)

    @model_validator(mode="after")
    def _validate_order(self) -> BoundingBox:
        if self.x2 <= self.x1:
            raise ValueError("x2 must be greater than x1")
        if self.y2 <= self.y1:
            raise ValueError("y2 must be greater than y1")
        return self

    @property
    def width(self) -> float:
        return self.x2 - self.x1

    @property
    def height(self) -> float:
        return self.y2 - self.y1

    @property
    def area(self) -> float:
        return self.width * self.height


class CropProvenance(BaseModel):
    """Full provenance for an extracted player torso/jersey crop."""

    crop_id: str = Field(min_length=1)
    match_id: str = Field(min_length=1)
    video_id: str = Field(min_length=1)
    frame_index: int = Field(ge=0)
    timestamp_ms: float = Field(ge=0.0)
    track_id: str = Field(min_length=1)
    source_bbox: BoundingBox
    torso_bbox: BoundingBox


class CropQualityMetrics(BaseModel):
    """Quality assessment scores for a single crop observation (0.0 to 1.0)."""

    blur_score: float = Field(ge=0.0, le=1.0)
    resolution_score: float = Field(ge=0.0, le=1.0)
    occlusion_score: float = Field(ge=0.0, le=1.0)
    exposure_score: float = Field(ge=0.0, le=1.0)
    background_contamination_score: float = Field(ge=0.0, le=1.0)
    overall_quality: float = Field(ge=0.0, le=1.0)
    quality_tier: CropQualityTier = CropQualityTier.MEDIUM
    is_usable: bool
    rejection_reasons: list[str] = Field(default_factory=list)


class CropAnnotation(BaseModel):
    """Manual ground-truth annotation for a crop observation."""

    crop_id: str = Field(min_length=1)
    match_id: str = Field(min_length=1)
    video_id: str = Field(min_length=1)
    frame_index: int = Field(ge=0)
    track_id: str = Field(min_length=1)
    split: DatasetSplit
    affiliation: TeamAffiliation
    role: PlayerRole
    annotator_id: str = Field(min_length=1)
    annotated_at: datetime
    lighting_condition: str = Field(default="normal")
    occlusion_level: str = Field(default="none")
    notes: str | None = None


class ObservationEvidence(BaseModel):
    """Per-observation evidence separating similarity, evidence, and probabilities."""

    crop_id: str = Field(min_length=1)
    track_id: str = Field(min_length=1)
    quality_weight: float = Field(ge=0.0, le=1.0)
    observation_reliability: float = Field(ge=0.0, le=1.0)
    feature_type: str = Field(min_length=1)
    cluster_id: int | None = None
    similarity_scores: dict[str, float] = Field(default_factory=dict)
    evidence_scores: dict[str, float] = Field(default_factory=dict)
    calibrated_probabilities: dict[str, float] = Field(default_factory=dict)


class MatchKitMetadata(BaseModel):
    """Match-level kit metadata required before verified Home/Away mapping."""

    match_id: str = Field(min_length=1)
    home_team_name: str = Field(min_length=1)
    away_team_name: str = Field(min_length=1)
    home_primary_color: str = Field(min_length=1)
    away_primary_color: str = Field(min_length=1)
    home_gk_color: str | None = None
    away_gk_color: str | None = None
    referee_color: str | None = None


class ModelPrediction(BaseModel):
    """Immutable model prediction for a track."""

    predicted_affiliation: TeamAffiliation
    predicted_role: PlayerRole
    affiliation_evidence_scores: dict[str, float] = Field(default_factory=dict)
    affiliation_probabilities: dict[str, float] = Field(default_factory=dict)
    role_evidence_scores: dict[str, float] = Field(default_factory=dict)
    role_probabilities: dict[str, float] = Field(default_factory=dict)
    uncertainty_reasons: list[UncertaintyReason] = Field(default_factory=list)
    observation_count: int = Field(ge=0)
    usable_observation_count: int = Field(ge=0)
    model_version: str = Field(min_length=1)
    config_hash: str = Field(min_length=1)


class AnalystVerification(BaseModel):
    """Human analyst verification/correction stored separately from model prediction."""

    verification_id: str = Field(min_length=1)
    track_id: str = Field(min_length=1)
    match_id: str = Field(min_length=1)
    verified_affiliation: TeamAffiliation
    verified_role: PlayerRole
    analyst_id: str = Field(min_length=1)
    verified_at: datetime
    decision: VerificationDecision = VerificationDecision.CONFIRM
    notes: str | None = None
    overrides_model: bool = False


class TrackClassificationRecord(BaseModel):
    """Complete track-level classification record with provenance and audit trail."""

    run_id: str = Field(min_length=1)
    match_id: str = Field(min_length=1)
    track_id: str = Field(min_length=1)
    model_prediction: ModelPrediction
    analyst_verification: AnalystVerification | None = None
    final_affiliation: TeamAffiliation
    final_role: PlayerRole
    is_verified: bool = False
