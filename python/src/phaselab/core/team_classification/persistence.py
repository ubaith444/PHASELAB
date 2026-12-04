"""1.5.9 Persistence: immutable runs, model predictions, and separate analyst verifications."""

from __future__ import annotations

import json
from datetime import datetime, timezone

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, String, Text, create_engine
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column

from phaselab.core.team_classification.contracts import (
    AnalystVerification,
    ModelPrediction,
    PlayerRole,
    TeamAffiliation,
    TrackClassificationRecord,
    VerificationDecision,
)


class TeamClassificationBase(DeclarativeBase):
    """Base for Phase 1.5 SQLAlchemy ORM models."""


class TeamClassificationRunORM(TeamClassificationBase):
    __tablename__ = "team_classification_runs"

    run_id: Mapped[str] = mapped_column(String(128), primary_key=True)
    match_id: Mapped[str] = mapped_column(String(128), nullable=False, index=True)
    model_version: Mapped[str] = mapped_column(String(128), nullable=False)
    config_hash: Mapped[str] = mapped_column(String(128), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class TrackPredictionORM(TeamClassificationBase):
    __tablename__ = "track_predictions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    run_id: Mapped[str] = mapped_column(
        String(128), ForeignKey("team_classification_runs.run_id", ondelete="RESTRICT"), nullable=False, index=True
    )
    match_id: Mapped[str] = mapped_column(String(128), nullable=False, index=True)
    track_id: Mapped[str] = mapped_column(String(128), nullable=False, index=True)
    predicted_affiliation: Mapped[str] = mapped_column(String(32), nullable=False)
    predicted_role: Mapped[str] = mapped_column(String(32), nullable=False)
    payload_json: Mapped[str] = mapped_column(Text, nullable=False)


class AnalystVerificationORM(TeamClassificationBase):
    __tablename__ = "analyst_verifications"

    verification_id: Mapped[str] = mapped_column(String(128), primary_key=True)
    run_id: Mapped[str] = mapped_column(
        String(128), ForeignKey("team_classification_runs.run_id", ondelete="RESTRICT"), nullable=False, index=True
    )
    match_id: Mapped[str] = mapped_column(String(128), nullable=False, index=True)
    track_id: Mapped[str] = mapped_column(String(128), nullable=False, index=True)
    verified_affiliation: Mapped[str] = mapped_column(String(32), nullable=False)
    verified_role: Mapped[str] = mapped_column(String(32), nullable=False)
    decision: Mapped[str] = mapped_column(String(32), nullable=False)
    analyst_id: Mapped[str] = mapped_column(String(128), nullable=False)
    verified_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    overrides_model: Mapped[bool] = mapped_column(Boolean, nullable=False)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)


class TeamClassificationRepository:
    """Repository for immutable Phase 1.5 runs, predictions, and verifications."""

    def __init__(self, dsn: str = "sqlite:///:memory:") -> None:
        self.engine = create_engine(dsn)
        TeamClassificationBase.metadata.create_all(self.engine)

    def save_run_and_predictions(
        self,
        run_id: str,
        match_id: str,
        model_version: str,
        config_hash: str,
        records: list[TrackClassificationRecord],
    ) -> None:
        with Session(self.engine) as session:
            existing = session.get(TeamClassificationRunORM, run_id)
            if existing is not None:
                raise ValueError(f"Run {run_id} already exists; processing runs are immutable.")
            session.add(
                TeamClassificationRunORM(
                    run_id=run_id,
                    match_id=match_id,
                    model_version=model_version,
                    config_hash=config_hash,
                    created_at=datetime.now(timezone.utc),
                )
            )
            for rec in records:
                session.add(
                    TrackPredictionORM(
                        run_id=run_id,
                        match_id=rec.match_id,
                        track_id=rec.track_id,
                        predicted_affiliation=rec.model_prediction.predicted_affiliation.value,
                        predicted_role=rec.model_prediction.predicted_role.value,
                        payload_json=rec.model_prediction.model_dump_json(),
                    )
                )
                if rec.analyst_verification is not None:
                    v = rec.analyst_verification
                    session.add(
                        AnalystVerificationORM(
                            verification_id=v.verification_id,
                            run_id=run_id,
                            match_id=v.match_id,
                            track_id=v.track_id,
                            verified_affiliation=v.verified_affiliation.value,
                            verified_role=v.verified_role.value,
                            decision=v.decision.value,
                            analyst_id=v.analyst_id,
                            verified_at=v.verified_at,
                            overrides_model=v.overrides_model,
                            notes=v.notes,
                        )
                    )
            session.commit()

    def get_run_records(self, run_id: str) -> list[TrackClassificationRecord]:
        with Session(self.engine) as session:
            preds = session.query(TrackPredictionORM).filter_by(run_id=run_id).all()
            verifs = {
                v.track_id: v
                for v in session.query(AnalystVerificationORM).filter_by(run_id=run_id).all()
            }
            results: list[TrackClassificationRecord] = []
            for p in preds:
                mp = ModelPrediction.model_validate_json(p.payload_json)
                v_orm = verifs.get(p.track_id)
                if v_orm is not None:
                    av = AnalystVerification(
                        verification_id=v_orm.verification_id,
                        track_id=v_orm.track_id,
                        match_id=v_orm.match_id,
                        verified_affiliation=TeamAffiliation(v_orm.verified_affiliation),
                        verified_role=PlayerRole(v_orm.verified_role),
                        analyst_id=v_orm.analyst_id,
                        verified_at=v_orm.verified_at,
                        decision=VerificationDecision(v_orm.decision),
                        notes=v_orm.notes,
                        overrides_model=v_orm.overrides_model,
                    )
                    results.append(
                        TrackClassificationRecord(
                            run_id=run_id,
                            match_id=p.match_id,
                            track_id=p.track_id,
                            model_prediction=mp,
                            analyst_verification=av,
                            final_affiliation=av.verified_affiliation,
                            final_role=av.verified_role,
                            is_verified=True,
                        )
                    )
                else:
                    results.append(
                        TrackClassificationRecord(
                            run_id=run_id,
                            match_id=p.match_id,
                            track_id=p.track_id,
                            model_prediction=mp,
                            analyst_verification=None,
                            final_affiliation=mp.predicted_affiliation,
                            final_role=mp.predicted_role,
                            is_verified=False,
                        )
                    )
            return results
