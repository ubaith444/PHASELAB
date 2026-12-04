"""SQLAlchemy ORM models for PHASELAB match, camera, and video metadata (M2)."""

from __future__ import annotations

from datetime import date, datetime

from sqlalchemy import Date, DateTime, Float, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    """Base class for PHASELAB SQLAlchemy models."""


class MatchORM(Base):
    __tablename__ = "matches"

    match_id: Mapped[str] = mapped_column(String(128), primary_key=True)
    competition: Mapped[str] = mapped_column(String(256), nullable=False)
    season: Mapped[str] = mapped_column(String(64), nullable=False)
    home_team: Mapped[str] = mapped_column(String(128), nullable=False)
    away_team: Mapped[str] = mapped_column(String(128), nullable=False)
    match_date: Mapped[date] = mapped_column(Date, nullable=False)
    venue: Mapped[str | None] = mapped_column(String(256), nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)

    videos: Mapped[list[VideoORM]] = relationship(back_populates="match")


class CameraORM(Base):
    __tablename__ = "cameras"

    camera_id: Mapped[str] = mapped_column(String(128), primary_key=True)
    camera_type: Mapped[str] = mapped_column(String(64), nullable=False, default="UNKNOWN")
    view_type: Mapped[str] = mapped_column(String(64), nullable=False, default="UNKNOWN")
    nominal_width: Mapped[int | None] = mapped_column(Integer, nullable=True)
    nominal_height: Mapped[int | None] = mapped_column(Integer, nullable=True)
    nominal_fps: Mapped[float | None] = mapped_column(Float, nullable=True)
    movement: Mapped[str] = mapped_column(String(64), nullable=False, default="UNKNOWN")
    view_continuity: Mapped[str] = mapped_column(String(64), nullable=False, default="UNKNOWN")
    calibration_ref: Mapped[str | None] = mapped_column(String(256), nullable=True)

    videos: Mapped[list[VideoORM]] = relationship(back_populates="camera")


class VideoORM(Base):
    __tablename__ = "videos"

    video_id: Mapped[str] = mapped_column(String(128), primary_key=True)
    match_id: Mapped[str] = mapped_column(
        String(128), ForeignKey("matches.match_id", ondelete="RESTRICT"), nullable=False
    )
    camera_id: Mapped[str] = mapped_column(
        String(128), ForeignKey("cameras.camera_id", ondelete="RESTRICT"), nullable=False
    )
    source_id: Mapped[str] = mapped_column(String(128), nullable=False)
    footage_id: Mapped[str | None] = mapped_column(String(128), nullable=True)
    dataset_version: Mapped[str] = mapped_column(String(64), nullable=False)
    recorded_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    nominal_vs_actual_fps_note: Mapped[str | None] = mapped_column(Text, nullable=True)

    match: Mapped[MatchORM] = relationship(back_populates="videos")
    camera: Mapped[CameraORM] = relationship(back_populates="videos")


class IngestedVideoORM(Base):
    """Persisted metadata for validated, immutably stored video assets."""

    __tablename__ = "ingested_videos"

    video_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    original_filename: Mapped[str] = mapped_column(String(512), nullable=False)
    container: Mapped[str] = mapped_column(String(16), nullable=False)
    file_size_bytes: Mapped[int] = mapped_column(Integer, nullable=False)
    sha256: Mapped[str] = mapped_column(String(64), nullable=False, unique=True, index=True)
    ingested_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    validation_status: Mapped[str] = mapped_column(String(32), nullable=False)
    storage_path: Mapped[str] = mapped_column(String(1024), nullable=False, unique=True)


class ProcessingJobORM(Base):
    """Durable PostgreSQL-backed processing job record (R3.4)."""

    __tablename__ = "processing_jobs"
    __table_args__ = (UniqueConstraint("org_id", "idempotency_key", name="uq_job_org_idempotency"),)

    job_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    org_id: Mapped[str] = mapped_column(String(64), nullable=False, default="org_default", server_default="org_default", index=True)
    video_id: Mapped[str] = mapped_column(String(128), nullable=False)
    idempotency_key: Mapped[str | None] = mapped_column(String(128), nullable=True)
    state: Mapped[str] = mapped_column(String(32), nullable=False, default="QUEUED")
    progress_pct: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    attempts: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    max_attempts: Mapped[int] = mapped_column(Integer, nullable=False, default=3)
    cancel_requested: Mapped[bool] = mapped_column(default=False, nullable=False)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class OutboxEventORM(Base):
    """Transactional outbox event for durable Redis queue dispatch (R3.4)."""

    __tablename__ = "outbox_events"

    event_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    job_id: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="PENDING", index=True)
    attempts: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    published_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class PlayerORM(Base):
    """Persisted player profile record (R3.14)."""

    __tablename__ = "players"

    player_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    org_id: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(128), nullable=False)
    team_name: Mapped[str | None] = mapped_column(String(128), nullable=True)
    position: Mapped[str | None] = mapped_column(String(64), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class ReportORM(Base):
    """Persisted analytical report record (R3.16)."""

    __tablename__ = "reports"

    report_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    org_id: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    match_id: Mapped[str] = mapped_column(String(128), nullable=False)
    report_type: Mapped[str] = mapped_column(String(64), nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="QUEUED")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class PlayerMatchParticipationORM(Base):
    """Player participation in a specific match (F14.3)."""

    __tablename__ = "player_match_participations"
    __table_args__ = (UniqueConstraint("player_id", "match_id", name="uq_player_match"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    org_id: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    player_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("players.player_id", ondelete="CASCADE"), nullable=False, index=True
    )
    match_id: Mapped[str] = mapped_column(
        String(128), ForeignKey("matches.match_id", ondelete="CASCADE"), nullable=False, index=True
    )
    team_name: Mapped[str] = mapped_column(String(128), nullable=False)
    started: Mapped[bool] = mapped_column(default=False, nullable=False)
    minutes_played: Mapped[int | None] = mapped_column(Integer, nullable=True)
    position: Mapped[str | None] = mapped_column(String(64), nullable=True)
    shirt_number: Mapped[int | None] = mapped_column(Integer, nullable=True)


class MatchEventORM(Base):
    """Extensible match event record with provenance (F14.3)."""

    __tablename__ = "match_events"

    event_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    org_id: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    match_id: Mapped[str] = mapped_column(
        String(128), ForeignKey("matches.match_id", ondelete="CASCADE"), nullable=False, index=True
    )
    player_id: Mapped[str | None] = mapped_column(
        String(64), ForeignKey("players.player_id", ondelete="SET NULL"), nullable=True, index=True
    )
    team_name: Mapped[str] = mapped_column(String(128), nullable=False)
    event_type: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    timestamp_sec: Mapped[float] = mapped_column(Float, nullable=False)
    provenance: Mapped[str] = mapped_column(String(32), nullable=False, default="MEASURED")
    source: Mapped[str | None] = mapped_column(String(128), nullable=True)
