"""Unit tests for 1.5.9 Analyst Verification and Immutable Persistence."""

import pytest

from phaselab.core.team_classification.contracts import (
    ModelPrediction,
    PlayerRole,
    TeamAffiliation,
    TrackClassificationRecord,
    UncertaintyReason,
    VerificationDecision,
)
from phaselab.core.team_classification.persistence import TeamClassificationRepository
from phaselab.core.team_classification.verification import apply_analyst_verification


def _sample_record() -> TrackClassificationRecord:
    mp = ModelPrediction(
        predicted_affiliation=TeamAffiliation.UNKNOWN,
        predicted_role=PlayerRole.OUTFIELD_PLAYER,
        uncertainty_reasons=[UncertaintyReason.CONFLICTING_EVIDENCE],
        observation_count=4,
        usable_observation_count=3,
        model_version="hsv_gmm_v1",
        config_hash="cfg_001",
    )
    return TrackClassificationRecord(
        run_id="run_100",
        match_id="m1",
        track_id="trk_5",
        model_prediction=mp,
        final_affiliation=mp.predicted_affiliation,
        final_role=mp.predicted_role,
        is_verified=False,
    )


def test_analyst_verification_and_immutable_persistence() -> None:
    rec = _sample_record()
    verified = apply_analyst_verification(
        rec,
        decision=VerificationDecision.CORRECT,
        analyst_id="analyst_1",
        verified_affiliation=TeamAffiliation.AWAY,
        verified_role=PlayerRole.OUTFIELD_PLAYER,
        notes="Confirmed away kit in shadow",
    )
    assert verified.is_verified is True
    assert verified.final_affiliation == TeamAffiliation.AWAY
    assert verified.model_prediction.predicted_affiliation == TeamAffiliation.UNKNOWN
    assert verified.analyst_verification is not None
    assert verified.analyst_verification.overrides_model is True

    repo = TeamClassificationRepository("sqlite:///:memory:")
    repo.save_run_and_predictions("run_100", "m1", "hsv_gmm_v1", "cfg_001", [verified])

    # Immutable run: cannot overwrite
    with pytest.raises(ValueError, match="immutable"):
        repo.save_run_and_predictions("run_100", "m1", "hsv_gmm_v1", "cfg_001", [verified])

    loaded = repo.get_run_records("run_100")
    assert len(loaded) == 1
    assert loaded[0].final_affiliation == TeamAffiliation.AWAY
    assert loaded[0].model_prediction.predicted_affiliation == TeamAffiliation.UNKNOWN
