"""Chennaiyin FC ISL dataset metadata, licensing guards, and ingestion (Phase 1.3.V.1)."""

from __future__ import annotations

from datetime import datetime, timezone
from enum import Enum
from pathlib import Path

import cv2
from pydantic import BaseModel, Field

from phaselab.datasets.ball_detection.ingestor import (
    IngestedVideoRecord,
    compute_sha256,
    ingest_football_video,
)


class PermissionStatus(str, Enum):
    AUTHORIZED = "authorized"
    PENDING_AUTHORIZATION = "pending_authorization"
    DENIED = "denied"
    UNVERIFIED = "unverified"


class HomeAway(str, Enum):
    HOME = "home"
    AWAY = "away"


class CameraType(str, Enum):
    BROADCAST = "broadcast"
    TACTICAL = "tactical"
    OTHER = "other"


class ChennaiyinMatchRecord(BaseModel):
    """Provenance and licensing metadata for a Chennaiyin FC ISL match video."""

    match_id: str = Field(min_length=1)
    season: str = Field(min_length=4)  # e.g. "2023-24"
    match_date: str = Field(min_length=8)  # YYYY-MM-DD
    opponent: str = Field(min_length=1)
    home_away: HomeAway
    camera_type: CameraType = CameraType.BROADCAST
    source_url: str = Field(min_length=1)
    copyright_owner: str = Field(min_length=1)
    license_name: str = Field(min_length=1)
    permission_status: PermissionStatus = PermissionStatus.UNVERIFIED
    ml_training_permitted: bool = False


class ChennaiyinIngestedVideo(BaseModel):
    """Full immutable ingestion record for an authorized Chennaiyin FC match video."""

    match: ChennaiyinMatchRecord
    video: IngestedVideoRecord
    codec: str = "unknown"
    recorded_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


def _read_codec(video_path: Path) -> str:
    cap = cv2.VideoCapture(str(video_path))
    if not cap.isOpened():
        return "unknown"
    try:
        fourcc = int(cap.get(cv2.CAP_PROP_FOURCC) or 0)
        chars = [chr((fourcc >> (8 * i)) & 0xFF) for i in range(4)]
        codec = "".join(c for c in chars if c.isprintable()).strip()
        return codec or "unknown"
    finally:
        cap.release()


def _load_existing_sha256s(manifest_path: Path) -> set[str]:
    if not manifest_path.exists():
        return set()
    hashes: set[str] = set()
    for line in manifest_path.read_text(encoding="utf-8").splitlines():
        if line.strip():
            rec = ChennaiyinIngestedVideo.model_validate_json(line)
            hashes.add(rec.video.sha256)
    return hashes


def ingest_chennaiyin_video(
    video_path: Path,
    match_meta: ChennaiyinMatchRecord,
    manifest_path: Path,
) -> ChennaiyinIngestedVideo:
    """Ingest an authorized Chennaiyin FC ISL video with license & duplicate guards."""
    if match_meta.permission_status != PermissionStatus.AUTHORIZED or not match_meta.ml_training_permitted:
        raise PermissionError(
            f"Rejected unauthorized/unverified footage for match '{match_meta.match_id}': "
            f"permission_status={match_meta.permission_status.value}, "
            f"ml_training_permitted={match_meta.ml_training_permitted}."
        )

    if not video_path.exists():
        raise FileNotFoundError(f"Video file not found: {video_path}")

    file_hash = compute_sha256(video_path)
    existing_hashes = _load_existing_sha256s(manifest_path)
    if file_hash in existing_hashes:
        raise ValueError(f"Duplicate video detected (sha256={file_hash}): {video_path}")

    video_rec = ingest_football_video(
        video_path=video_path,
        match_id=match_meta.match_id,
        video_id=f"{match_meta.match_id}_{match_meta.camera_type.value}",
        source=match_meta.source_url,
        license_name=match_meta.license_name,
        manifest_path=None,
    )
    codec = _read_codec(video_path)

    record = ChennaiyinIngestedVideo(
        match=match_meta,
        video=video_rec,
        codec=codec,
    )

    manifest_path.parent.mkdir(parents=True, exist_ok=True)
    with manifest_path.open("a", encoding="utf-8") as f:
        f.write(record.model_dump_json() + "\n")

    return record
