"""1.5.9 Analyst Verification workflow: confirm, reject, correct, unknown."""

from __future__ import annotations

import uuid
from datetime import datetime, timezone

from phaselab.core.team_classification.contracts import (
    AnalystVerification,
    PlayerRole,
    TeamAffiliation,
    TrackClassificationRecord,
    VerificationDecision,
)


def apply_analyst_verification(
    record: TrackClassificationRecord,
    decision: VerificationDecision,
    analyst_id: str,
    verified_affiliation: TeamAffiliation | None = None,
    verified_role: PlayerRole | None = None,
    notes: str | None = None,
) -> TrackClassificationRecord:
    """Apply analyst decision while preserving immutable model_prediction."""
    if decision == VerificationDecision.CONFIRM:
        final_aff = record.model_prediction.predicted_affiliation
        final_role = record.model_prediction.predicted_role
        overrides = False
    elif decision == VerificationDecision.CORRECT:
        final_aff = verified_affiliation or record.model_prediction.predicted_affiliation
        final_role = verified_role or record.model_prediction.predicted_role
        overrides = (
            final_aff != record.model_prediction.predicted_affiliation
            or final_role != record.model_prediction.predicted_role
        )
    elif decision in (VerificationDecision.REJECT, VerificationDecision.UNKNOWN):
        final_aff = TeamAffiliation.UNKNOWN
        final_role = PlayerRole.UNKNOWN
        overrides = True
    else:
        raise ValueError(f"Unsupported verification decision: {decision}")

    verification = AnalystVerification(
        verification_id=f"ver_{uuid.uuid4().hex[:12]}",
        track_id=record.track_id,
        match_id=record.match_id,
        verified_affiliation=final_aff,
        verified_role=final_role,
        analyst_id=analyst_id,
        verified_at=datetime.now(timezone.utc),
        decision=decision,
        notes=notes,
        overrides_model=overrides,
    )

    return TrackClassificationRecord(
        run_id=record.run_id,
        match_id=record.match_id,
        track_id=record.track_id,
        model_prediction=record.model_prediction,
        analyst_verification=verification,
        final_affiliation=final_aff,
        final_role=final_role,
        is_verified=True,
    )
