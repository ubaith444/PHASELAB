"""Football video ingestion and immutable metadata manifest (Phase 1.3.3)."""

from __future__ import annotations

import hashlib
from datetime import datetime, timezone
from pathlib import Path

import cv2
from pydantic import BaseModel, Field


class IngestedVideoRecord(BaseModel):
    """Immutable metadata record for an ingested licensed football video."""

    match_id: str = Field(min_length=1)
    video_id: str = Field(min_length=1)
    source: str = Field(min_length=1)
    license: str = Field(min_length=1)
    file_path: str = Field(min_length=1)
    sha256: str = Field(min_length=64, max_length=64)
    width: int = Field(gt=0)
    height: int = Field(gt=0)
    fps: float = Field(gt=0.0)
    frame_count: int = Field(gt=0)
    duration_sec: float = Field(ge=0.0)
    ingested_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


def compute_sha256(file_path: Path, chunk_size: int = 1024 * 1024) -> str:
    """Compute SHA-256 hex digest of a file."""
    h = hashlib.sha256()
    with file_path.open("rb") as f:
        while True:
            chunk = f.read(chunk_size)
            if not chunk:
                break
            h.update(chunk)
    return h.hexdigest()


def ingest_football_video(
    video_path: Path,
    match_id: str,
    video_id: str,
    source: str,
    license_name: str,
    manifest_path: Path | None = None,
) -> IngestedVideoRecord:
    """Inspect a licensed football video without modifying it and record metadata."""
    if not video_path.exists():
        raise FileNotFoundError(f"Video file not found: {video_path}")

    cap = cv2.VideoCapture(str(video_path))
    if not cap.isOpened():
        raise RuntimeError(f"Failed to open video: {video_path}")

    try:
        width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH) or 0)
        height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT) or 0)
        fps = float(cap.get(cv2.CAP_PROP_FPS) or 0.0)
        frame_count = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
    finally:
        cap.release()

    if width <= 0 or height <= 0 or fps <= 0.0 or frame_count <= 0:
        raise ValueError(
            f"Invalid video metadata for {video_path}: "
            f"{width}x{height}, fps={fps}, frames={frame_count}"
        )

    duration_sec = round(frame_count / fps, 6)
    sha256 = compute_sha256(video_path)

    record = IngestedVideoRecord(
        match_id=match_id,
        video_id=video_id,
        source=source,
        license=license_name,
        file_path=str(video_path),
        sha256=sha256,
        width=width,
        height=height,
        fps=round(fps, 6),
        frame_count=frame_count,
        duration_sec=duration_sec,
    )

    if manifest_path is not None:
        manifest_path.parent.mkdir(parents=True, exist_ok=True)
        with manifest_path.open("a", encoding="utf-8") as f:
            f.write(record.model_dump_json() + "\n")

    return record
