"""Unit tests for Phase 1.5 team and role classification contracts."""

from datetime import datetime, timezone

import pytest
from pydantic import ValidationError

from phaselab.core.team_classification.contracts import (
    AnalystVerification,
    BoundingBox,
    CropAnnotation,
    CropProvenance,
    CropQualityMetrics,
    DatasetSplit,
    MatchKitMetadata,
    ModelPrediction,
    ObservationEvidence,
    PlayerRole,
    TeamAffiliation,
    TrackClassificationRecord,
    UncertaintyReason,
)


def test_bounding_box_validation() -> None:
    bbox = BoundingBox(x1=10.0, y1=20.0, x2=50.0, y2=100.0)
    assert bbox.width == 40.0
    assert bbox.height == 80.0
    assert bbox.area == 3200.0

    with pytest.raises(ValidationError):
        BoundingBox(x1=50.0, y1=20.0, x2=10.0, y2=100.0)

    with pytest.raises(ValidationError):
        BoundingBox(x1=10.0, y1=100.0, x2=50.0, y2=20.0)


def test_independent_affiliation_and_role_enums() -> None:
    assert TeamAffiliation.HOME.value == "HOME"
    assert TeamAffiliation.AWAY.value == "AWAY"
    assert TeamAffiliation.OFFICIAL.value == "OFFICIAL"
    assert TeamAffiliation.UNKNOWN.value == "UNKNOWN"

    assert PlayerRole.OUTFIELD_PLAYER.value == "OUTFIELD_PLAYER"
    assert PlayerRole.GOALKEEPER.value == "GOALKEEPER"
    assert PlayerRole.REFEREE.value == "REFEREE"
    assert PlayerRole.UNKNOWN.value == "UNKNOWN"


def test_crop_provenance_and_annotation() -> None:
    prov = CropProvenance(
        crop_id="crop_001",
        match_id="match_01",
        video_id="vid_01",
        frame_index=120,
        timestamp_ms=4800.0,
        track_id="trk_7",
        source_bbox=BoundingBox(x1=100, y1=100, x2=160, y2=260),
        torso_bbox=BoundingBox(x1=106, y1=132, x2=154, y2=196),
    )
    assert prov.track_id == "trk_7"

    ann = CropAnnotation(
        crop_id="crop_001",
        match_id="match_01",
        video_id="vid_01",
        frame_index=120,
        track_id="trk_7",
        split=DatasetSplit.EVAL,
        affiliation=TeamAffiliation.HOME,
        role=PlayerRole.OUTFIELD_PLAYER,
        annotator_id="analyst_1",
        annotated_at=datetime.now(timezone.utc),
    )
    assert ann.split == DatasetSplit.EVAL


def test_track_classification_record_preserves_model_vs_human() -> None:
    pred = ModelPrediction(
        predicted_affiliation=TeamAffiliation.UNKNOWN,
        predicted_role=PlayerRole.OUTFIELD_PLAYER,
        affiliation_evidence_scores={"cluster_0": 0.51, "cluster_1": 0.49},
        affiliation_probabilities={"HOME": 0.50, "AWAY": 0.50},
        role_evidence_scores={"OUTFIELD_PLAYER": 0.90},
        role_probabilities={"OUTFIELD_PLAYER": 0.92},
        uncertainty_reasons=[UncertaintyReason.CONFLICTING_EVIDENCE],
        observation_count=5,
        usable_observation_count=4,
        model_version="hsv_gmm_v1",
        config_hash="abc123",
    )
    verif = AnalystVerification(
        verification_id="ver_001",
        track_id="trk_7",
        match_id="match_01",
        verified_affiliation=TeamAffiliation.HOME,
        verified_role=PlayerRole.OUTFIELD_PLAYER,
        analyst_id="analyst_1",
        verified_at=datetime.now(timezone.utc),
        overrides_model=True,
    )
    record = TrackClassificationRecord(
        run_id="run_001",
        match_id="match_01",
        track_id="trk_7",
        model_prediction=pred,
        analyst_verification=verif,
        final_affiliation=verif.verified_affiliation,
        final_role=verif.verified_role,
        is_verified=True,
    )
    assert record.model_prediction.predicted_affiliation == TeamAffiliation.UNKNOWN
    assert record.final_affiliation == TeamAffiliation.HOME
    assert record.analyst_verification is not None
    assert record.analyst_verification.overrides_model is True
