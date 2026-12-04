"""Reproducible frame extraction utility for football ball detection (Phase 1.3.1)."""

from __future__ import annotations

import json
from enum import Enum
from pathlib import Path

import cv2
from pydantic import BaseModel, Field


class SamplingMode(str, Enum):
    """Frame extraction sampling strategy."""

    TEMPORAL = "temporal"
    EVENT = "event"
    DIFFICULT = "difficult"


class ExtractedFrameRecord(BaseModel):
    """Metadata for a single extracted frame."""

    frame_id: str = Field(min_length=1)
    match_id: str = Field(min_length=1)
    video_id: str = Field(min_length=1)
    frame_index: int = Field(ge=0)
    timestamp_sec: float = Field(ge=0.0)
    sampling_mode: SamplingMode
    image_path: str = Field(min_length=1)
    width: int = Field(gt=0)
    height: int = Field(gt=0)


class FrameExtractionConfig(BaseModel):
    """Configuration for reproducible frame extraction."""

    temporal_interval_sec: float = Field(default=2.0, gt=0.0)
    event_timestamps_sec: list[float] = Field(default_factory=list)
    event_window_sec: float = Field(default=0.5, ge=0.0)
    difficult_frame_indices: list[int] = Field(default_factory=list)
    image_ext: str = Field(default="jpg", pattern="^(jpg|jpeg|png)$")
    max_frames: int | None = Field(default=None, ge=1)


def _compute_target_indices(
    total_frames: int,
    fps: float,
    config: FrameExtractionConfig,
) -> dict[int, SamplingMode]:
    """Deterministically compute target frame indices and their sampling modes."""
    targets: dict[int, SamplingMode] = {}

    if fps > 0.0:
        step = max(1, int(round(config.temporal_interval_sec * fps)))
        for idx in range(0, total_frames, step):
            targets[idx] = SamplingMode.TEMPORAL

        for ts in config.event_timestamps_sec:
            if ts < 0.0:
                continue
            center = int(round(ts * fps))
            half_win = int(round(config.event_window_sec * fps))
            for idx in range(max(0, center - half_win), min(total_frames, center + half_win + 1)):
                targets[idx] = SamplingMode.EVENT

    for idx in config.difficult_frame_indices:
        if 0 <= idx < total_frames:
            targets[idx] = SamplingMode.DIFFICULT

    sorted_indices = sorted(targets.keys())
    if config.max_frames is not None:
        sorted_indices = sorted_indices[: config.max_frames]

    return {idx: targets[idx] for idx in sorted_indices}


def extract_frames_from_video(
    video_path: Path,
    output_dir: Path,
    match_id: str,
    video_id: str,
    config: FrameExtractionConfig | None = None,
    manifest_path: Path | None = None,
) -> list[ExtractedFrameRecord]:
    """Extract frames reproducibly from a video file without modifying the original footage."""
    if not video_path.exists():
        raise FileNotFoundError(f"Video file not found: {video_path}")

    cfg = config or FrameExtractionConfig()
    output_dir.mkdir(parents=True, exist_ok=True)

    cap = cv2.VideoCapture(str(video_path))
    if not cap.isOpened():
        raise RuntimeError(f"Failed to open video: {video_path}")

    try:
        fps = float(cap.get(cv2.CAP_PROP_FPS) or 0.0)
        total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
        if total_frames <= 0:
            raise ValueError(f"Video has no readable frames: {video_path}")

        target_map = _compute_target_indices(total_frames=total_frames, fps=fps, config=cfg)
        records: list[ExtractedFrameRecord] = []

        frame_idx = 0
        while True:
            ret, frame = cap.read()
            if not ret:
                break
            if frame_idx in target_map:
                mode = target_map[frame_idx]
                ts_sec = (frame_idx / fps) if fps > 0.0 else 0.0
                frame_id = f"{match_id}_{video_id}_f{frame_idx:06d}"
                img_path = output_dir / f"{frame_id}.{cfg.image_ext}"
                ok = cv2.imwrite(str(img_path), frame)
                if not ok:
                    raise RuntimeError(f"Failed to write extracted frame: {img_path}")
                h, w = frame.shape[:2]
                records.append(
                    ExtractedFrameRecord(
                        frame_id=frame_id,
                        match_id=match_id,
                        video_id=video_id,
                        frame_index=frame_idx,
                        timestamp_sec=round(ts_sec, 6),
                        sampling_mode=mode,
                        image_path=str(img_path),
                        width=int(w),
                        height=int(h),
                    )
                )
            frame_idx += 1
    finally:
        cap.release()

    if manifest_path is not None:
        manifest_path.parent.mkdir(parents=True, exist_ok=True)
        lines = [rec.model_dump_json() for rec in records]
        manifest_path.write_text("\n".join(lines) + ("\n" if lines else ""), encoding="utf-8")

    return records
