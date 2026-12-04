"""Phase 1.3.9: SQLAlchemy persistence for independent ball-detection observations."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Sequence

from sqlalchemy import (
    DateTime,
    Float,
    Index,
    Integer,
    String,
    UniqueConstraint,
    select,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column

from phaselab.core.detection.ball.contracts import BallFrameObservation


class BallPersistenceBase(DeclarativeBase):
    """Declarative base for ball-detection persistence tables."""


class BallObservationRow(BallPersistenceBase):
    """Persisted frame-level ball observation (one per run_id + frame_index)."""

    __tablename__ = "ball_observations"
    __table_args__ = (
        UniqueConstraint("run_id", "frame_index", name="uq_ball_obs_run_frame"),
        Index("ix_ball_obs_match_video", "match_id", "video_id"),
        Index("ix_ball_obs_job", "job_id"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    run_id: Mapped[str] = mapped_column(String(64), nullable=False)
    match_id: Mapped[str] = mapped_column(String(64), nullable=False)
    video_id: Mapped[str] = mapped_column(String(64), nullable=False)
    job_id: Mapped[str] = mapped_column(String(64), nullable=False)
    frame_index: Mapped[int] = mapped_column(Integer, nullable=False)
    pts: Mapped[float] = mapped_column(Float, nullable=False)
    timestamp_ms: Mapped[float] = mapped_column(Float, nullable=False)
    image_width: Mapped[int] = mapped_column(Integer, nullable=False)
    image_height: Mapped[int] = mapped_column(Integer, nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False)
    bbox_x1: Mapped[float | None] = mapped_column(Float, nullable=True)
    bbox_y1: Mapped[float | None] = mapped_column(Float, nullable=True)
    bbox_x2: Mapped[float | None] = mapped_column(Float, nullable=True)
    bbox_y2: Mapped[float | None] = mapped_column(Float, nullable=True)
    center_x: Mapped[float | None] = mapped_column(Float, nullable=True)
    center_y: Mapped[float | None] = mapped_column(Float, nullable=True)
    confidence: Mapped[float | None] = mapped_column(Float, nullable=True)
    model_name: Mapped[str] = mapped_column(String(64), nullable=False)
    model_version: Mapped[str] = mapped_column(String(64), nullable=False)
    inference_config_id: Mapped[str] = mapped_column(String(64), nullable=False)
    schema_version: Mapped[str] = mapped_column(String(32), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )


class BallObservationRepository:
    """Repository for persisting and retrieving ball observations."""

    @staticmethod
    def persist_observations(
        session: Session,
        run_id: str,
        match_id: str,
        job_id: str,
        observations: Sequence[BallFrameObservation],
    ) -> int:
        """Persist validated observations in a transaction."""
        rows: list[BallObservationRow] = []
        for obs in observations:
            bbox = obs.selected_bbox
            rows.append(
                BallObservationRow(
                    run_id=run_id,
                    match_id=match_id,
                    video_id=obs.video_id,
                    job_id=job_id,
                    frame_index=obs.frame_index,
                    pts=obs.pts,
                    timestamp_ms=round(obs.pts * 1000.0, 3),
                    image_width=obs.image_width,
                    image_height=obs.image_height,
                    status=obs.status.value,
                    bbox_x1=bbox.x1 if bbox else None,
                    bbox_y1=bbox.y1 if bbox else None,
                    bbox_x2=bbox.x2 if bbox else None,
                    bbox_y2=bbox.y2 if bbox else None,
                    center_x=bbox.centre_x if bbox else None,
                    center_y=bbox.centre_y if bbox else None,
                    confidence=obs.confidence,
                    model_name=obs.metadata.model_name,
                    model_version=obs.metadata.model_version,
                    inference_config_id=obs.metadata.configuration_id,
                    schema_version=obs.metadata.schema_version,
                )
            )
        session.add_all(rows)
        session.flush()
        return len(rows)

    @staticmethod
    def get_run_observations(session: Session, run_id: str) -> list[BallObservationRow]:
        """Retrieve all observations for a run ordered deterministically by frame_index."""
        stmt = (
            select(BallObservationRow)
            .where(BallObservationRow.run_id == run_id)
            .order_by(BallObservationRow.frame_index.asc())
        )
        return list(session.scalars(stmt).all())
