"""1.7.1 Normalized PostgreSQL/SQLAlchemy 2.x relational metadata models."""

from __future__ import annotations

from datetime import date, datetime

from sqlalchemy import (
    Boolean,
    Date,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Phase17Base(DeclarativeBase):
    """Declarative base for Phase 1.7 relational metadata."""


class TeamORM(Phase17Base):
    __tablename__ = "teams"

    team_id: Mapped[str] = mapped_column(String(128), primary_key=True)
    name: Mapped[str] = mapped_column(String(256), nullable=False)
    short_name: Mapped[str | None] = mapped_column(String(64), nullable=True)


class MatchORM(Phase17Base):
    __tablename__ = "matches"

    match_id: Mapped[str] = mapped_column(String(128), primary_key=True)
    competition: Mapped[str] = mapped_column(String(256), nullable=False)
    season: Mapped[str] = mapped_column(String(64), nullable=False)
    match_date: Mapped[date] = mapped_column(Date, nullable=False)
    venue: Mapped[str | None] = mapped_column(String(256), nullable=True)


class MatchTeamORM(Phase17Base):
    __tablename__ = "match_teams"
    __table_args__ = (UniqueConstraint("match_id", "side", name="uq_match_side"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    match_id: Mapped[str] = mapped_column(ForeignKey("matches.match_id", ondelete="RESTRICT"), nullable=False, index=True)
    team_id: Mapped[str] = mapped_column(ForeignKey("teams.team_id", ondelete="RESTRICT"), nullable=False, index=True)
    side: Mapped[str] = mapped_column(String(16), nullable=False)  # HOME / AWAY
    primary_kit_color: Mapped[str | None] = mapped_column(String(64), nullable=True)


class PlayerORM(Phase17Base):
    __tablename__ = "players"

    player_id: Mapped[str] = mapped_column(String(128), primary_key=True)
    display_name: Mapped[str | None] = mapped_column(String(256), nullable=True)


class MatchPlayerORM(Phase17Base):
    __tablename__ = "match_players"
    __table_args__ = (UniqueConstraint("match_id", "player_id", name="uq_match_player"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    match_id: Mapped[str] = mapped_column(ForeignKey("matches.match_id", ondelete="RESTRICT"), nullable=False, index=True)
    team_id: Mapped[str | None] = mapped_column(ForeignKey("teams.team_id", ondelete="RESTRICT"), nullable=True)
    player_id: Mapped[str] = mapped_column(ForeignKey("players.player_id", ondelete="RESTRICT"), nullable=False)
    role: Mapped[str] = mapped_column(String(32), nullable=False, default="UNKNOWN")


class VideoORM(Phase17Base):
    __tablename__ = "videos"

    video_id: Mapped[str] = mapped_column(String(128), primary_key=True)
    match_id: Mapped[str | None] = mapped_column(ForeignKey("matches.match_id", ondelete="RESTRICT"), nullable=True, index=True)
    sha256: Mapped[str] = mapped_column(String(64), nullable=False, unique=True, index=True)
    storage_uri: Mapped[str] = mapped_column(String(1024), nullable=False)
    fps: Mapped[float] = mapped_column(Float, nullable=False)
    width: Mapped[int] = mapped_column(Integer, nullable=False)
    height: Mapped[int] = mapped_column(Integer, nullable=False)
    frame_count: Mapped[int] = mapped_column(Integer, nullable=False)


class DatasetORM(Phase17Base):
    __tablename__ = "datasets"

    dataset_id: Mapped[str] = mapped_column(String(128), primary_key=True)
    name: Mapped[str] = mapped_column(String(256), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)


class DatasetVersionORM(Phase17Base):
    __tablename__ = "dataset_versions"
    __table_args__ = (UniqueConstraint("dataset_id", "version", name="uq_dataset_version"),)

    dataset_version_id: Mapped[str] = mapped_column(String(128), primary_key=True)
    dataset_id: Mapped[str] = mapped_column(ForeignKey("datasets.dataset_id", ondelete="RESTRICT"), nullable=False)
    version: Mapped[str] = mapped_column(String(64), nullable=False)
    manifest_sha256: Mapped[str] = mapped_column(String(64), nullable=False)


class AnnotationSetORM(Phase17Base):
    __tablename__ = "annotation_sets"

    annotation_set_id: Mapped[str] = mapped_column(String(128), primary_key=True)
    dataset_version_id: Mapped[str] = mapped_column(
        ForeignKey("dataset_versions.dataset_version_id", ondelete="RESTRICT"), nullable=False
    )
    annotator_id: Mapped[str] = mapped_column(String(128), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class ModelVersionORM(Phase17Base):
    __tablename__ = "model_versions"
    __table_args__ = (UniqueConstraint("model_name", "version", name="uq_model_name_version"),)

    model_version_id: Mapped[str] = mapped_column(String(128), primary_key=True)
    model_name: Mapped[str] = mapped_column(String(128), nullable=False)
    version: Mapped[str] = mapped_column(String(64), nullable=False)
    weights_sha256: Mapped[str] = mapped_column(String(64), nullable=False)


class ProcessingJobORM(Phase17Base):
    __tablename__ = "processing_jobs"
    __table_args__ = (Index("ix_processing_jobs_video_status", "video_id", "status"),)

    job_id: Mapped[str] = mapped_column(String(128), primary_key=True)
    video_id: Mapped[str] = mapped_column(ForeignKey("videos.video_id", ondelete="RESTRICT"), nullable=False, index=True)
    match_id: Mapped[str | None] = mapped_column(ForeignKey("matches.match_id", ondelete="RESTRICT"), nullable=True, index=True)
    dataset_version_id: Mapped[str | None] = mapped_column(
        ForeignKey("dataset_versions.dataset_version_id", ondelete="RESTRICT"), nullable=True
    )
    status: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    config_json: Mapped[str] = mapped_column(Text, nullable=False)
    provenance_json: Mapped[str] = mapped_column(Text, nullable=False)
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    ended_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class JobModelVersionORM(Phase17Base):
    __tablename__ = "job_model_versions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    job_id: Mapped[str] = mapped_column(ForeignKey("processing_jobs.job_id", ondelete="RESTRICT"), nullable=False, index=True)
    model_version_id: Mapped[str] = mapped_column(
        ForeignKey("model_versions.model_version_id", ondelete="RESTRICT"), nullable=False
    )
    role: Mapped[str] = mapped_column(String(64), nullable=False)


class ProcessingArtifactORM(Phase17Base):
    __tablename__ = "processing_artifacts"

    artifact_id: Mapped[str] = mapped_column(String(128), primary_key=True)
    job_id: Mapped[str] = mapped_column(ForeignKey("processing_jobs.job_id", ondelete="RESTRICT"), nullable=False, index=True)
    artifact_type: Mapped[str] = mapped_column(String(64), nullable=False)
    format: Mapped[str] = mapped_column(String(32), nullable=False)
    schema_version: Mapped[str | None] = mapped_column(String(32), nullable=True)
    storage_uri: Mapped[str] = mapped_column(String(1024), nullable=False, unique=True)
    file_size_bytes: Mapped[int] = mapped_column(Integer, nullable=False)
    sha256: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    row_count: Mapped[int | None] = mapped_column(Integer, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class JobEventORM(Phase17Base):
    __tablename__ = "job_events"

    event_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    job_id: Mapped[str] = mapped_column(ForeignKey("processing_jobs.job_id", ondelete="RESTRICT"), nullable=False, index=True)
    event_type: Mapped[str] = mapped_column(String(64), nullable=False)
    message: Mapped[str] = mapped_column(Text, nullable=False)
    is_error: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
