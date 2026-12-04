"""FFprobe video inspection utility for supported containers."""

from __future__ import annotations

import json
import subprocess
from fractions import Fraction
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, Field

SUPPORTED_CONTAINERS: frozenset[str] = frozenset({".mp4", ".mov", ".mkv", ".avi"})


class VideoProbeError(RuntimeError):
    """Raised when FFprobe fails or a video file cannot be inspected."""


class VideoStreamMetadata(BaseModel):
    """Validated technical metadata extracted from a video's primary video stream."""

    container: str
    codec_name: str
    width: int = Field(gt=0)
    height: int = Field(gt=0)
    avg_fps: float = Field(gt=0.0)
    r_fps: float = Field(gt=0.0)
    duration_sec: float = Field(ge=0.0)
    timebase: str
    pixel_format: str
    rotation: int = 0
    frame_rate_mode: Literal["CFR", "VFR", "UNKNOWN"] = "UNKNOWN"


def _parse_fraction(value: str | None) -> float:
    if not value or value in {"0/0", "N/A"}:
        return 0.0
    try:
        return float(Fraction(value))
    except (ValueError, ZeroDivisionError):
        return 0.0


def _extract_rotation(stream: dict) -> int:
    tags = stream.get("tags") or {}
    if "rotate" in tags:
        try:
            return int(tags["rotate"])
        except (TypeError, ValueError):
            pass
    for side_data in stream.get("side_data_list") or []:
        if "rotation" in side_data:
            try:
                return int(side_data["rotation"])
            except (TypeError, ValueError):
                pass
    return 0


def validate_container(file_path: str | Path) -> str:
    """Validate that the file extension is one of the supported video containers."""
    ext = Path(file_path).suffix.lower()
    if ext not in SUPPORTED_CONTAINERS:
        supported = ", ".join(sorted(SUPPORTED_CONTAINERS))
        raise ValueError(f"Unsupported video container '{ext}'. Supported: {supported}")
    return ext.lstrip(".")


def probe_video(file_path: str | Path, ffprobe_bin: str = "ffprobe") -> VideoStreamMetadata:
    """Inspect a video file using FFprobe and return validated stream metadata."""
    path = Path(file_path)
    if not path.is_file():
        raise FileNotFoundError(f"Video file not found: {path}")

    container = validate_container(path)
    cmd = [
        ffprobe_bin,
        "-v",
        "error",
        "-select_streams",
        "v:0",
        "-show_entries",
        "stream=codec_name,width,height,r_frame_rate,avg_frame_rate,time_base,pix_fmt,duration:stream_tags=rotate:stream_side_data=rotation",
        "-show_entries",
        "format=duration",
        "-of",
        "json",
        str(path),
    ]
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, check=True)
    except FileNotFoundError as exc:
        raise VideoProbeError(f"FFprobe executable not found: {ffprobe_bin}") from exc
    except subprocess.CalledProcessError as exc:
        raise VideoProbeError(f"FFprobe failed for {path}: {exc.stderr.strip()}") from exc

    payload = json.loads(proc.stdout or "{}")
    streams = payload.get("streams") or []
    if not streams:
        raise VideoProbeError(f"No video stream found in {path}")

    stream = streams[0]
    fmt = payload.get("format") or {}
    avg_fps = _parse_fraction(stream.get("avg_frame_rate"))
    r_fps = _parse_fraction(stream.get("r_frame_rate"))
    duration_raw = stream.get("duration") or fmt.get("duration") or 0.0

    if avg_fps > 0.0 and r_fps > 0.0:
        frame_rate_mode: Literal["CFR", "VFR", "UNKNOWN"] = (
            "CFR" if abs(avg_fps - r_fps) <= 0.05 else "VFR"
        )
    else:
        frame_rate_mode = "UNKNOWN"

    return VideoStreamMetadata(
        container=container,
        codec_name=str(stream.get("codec_name") or "unknown"),
        width=int(stream["width"]),
        height=int(stream["height"]),
        avg_fps=round(avg_fps, 4),
        r_fps=round(r_fps, 4),
        duration_sec=round(float(duration_raw), 4),
        timebase=str(stream.get("time_base") or "unknown"),
        pixel_format=str(stream.get("pix_fmt") or "unknown"),
        rotation=_extract_rotation(stream),
        frame_rate_mode=frame_rate_mode,
    )
