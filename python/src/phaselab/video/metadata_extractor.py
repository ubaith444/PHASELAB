"""FFprobe-based structured video metadata extraction (Phase 1.1.2)."""

from __future__ import annotations

import json
import stat
import subprocess
from enum import Enum
from fractions import Fraction
from pathlib import Path
from typing import Any, Literal

from pydantic import BaseModel, Field

from phaselab.video.probe import SUPPORTED_CONTAINERS


class ExtractionStatus(str, Enum):
    """Metadata extraction outcome."""

    SUCCESS = "SUCCESS"
    FAILED = "FAILED"


class MetadataExtractionError(Exception):
    """Base structured error for metadata extraction failures."""

    def __init__(self, code: str, message: str, details: dict[str, Any] | None = None) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.details = details or {}


class InvalidMediaPathError(MetadataExtractionError):
    def __init__(self, message: str, details: dict[str, Any] | None = None) -> None:
        super().__init__("INVALID_MEDIA_PATH", message, details)


class UnsupportedMediaError(MetadataExtractionError):
    def __init__(self, message: str, details: dict[str, Any] | None = None) -> None:
        super().__init__("UNSUPPORTED_MEDIA", message, details)


class FFprobeNotFoundError(MetadataExtractionError):
    def __init__(self, message: str, details: dict[str, Any] | None = None) -> None:
        super().__init__("FFPROBE_NOT_FOUND", message, details)


class FFprobeTimeoutError(MetadataExtractionError):
    def __init__(self, message: str, details: dict[str, Any] | None = None) -> None:
        super().__init__("FFPROBE_TIMEOUT", message, details)


class FFprobeExecutionError(MetadataExtractionError):
    def __init__(self, message: str, details: dict[str, Any] | None = None) -> None:
        super().__init__("FFPROBE_EXECUTION_ERROR", message, details)


class NoVideoStreamError(MetadataExtractionError):
    def __init__(self, message: str, details: dict[str, Any] | None = None) -> None:
        super().__init__("NO_VIDEO_STREAM", message, details)


class ContainerMetadata(BaseModel):
    """Container-level metadata from FFprobe format section."""

    format_name: str | None = None
    format_long_name: str | None = None
    duration_sec: float | None = None
    file_size_bytes: int | None = None
    bit_rate: int | None = None
    start_time_sec: float | None = None


class VideoStreamInfo(BaseModel):
    """Video stream metadata preserving VFR-aware timing fields."""

    stream_index: int
    codec_name: str | None = None
    width: int | None = None
    height: int | None = None
    pixel_format: str | None = None
    avg_frame_rate: str | None = None
    avg_fps: float | None = None
    r_frame_rate: str | None = None
    nominal_fps: float | None = None
    time_base: str | None = None
    start_time_sec: float | None = None
    nb_frames: int | None = None
    duration_sec: float | None = None
    bit_rate: int | None = None
    frame_rate_mode: Literal["CFR", "VFR", "UNKNOWN"] = "UNKNOWN"


class AudioStreamInfo(BaseModel):
    """Audio stream metadata."""

    stream_index: int
    codec_name: str | None = None
    sample_rate: int | None = None
    channels: int | None = None
    channel_layout: str | None = None
    bit_rate: int | None = None
    duration_sec: float | None = None


class ExtractedVideoMetadata(BaseModel):
    """Top-level Phase 1.1.2 metadata contract."""

    video_id: str = Field(min_length=1)
    extraction_status: ExtractionStatus
    container: ContainerMetadata | None = None
    video_streams: list[VideoStreamInfo] = Field(default_factory=list)
    audio_streams: list[AudioStreamInfo] = Field(default_factory=list)
    errors: list[str] = Field(default_factory=list)


def _opt_int(value: Any) -> int | None:
    if value is None or value == "" or value == "N/A":
        return None
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def _opt_float(value: Any) -> float | None:
    if value is None or value == "" or value == "N/A":
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _opt_str(value: Any) -> str | None:
    if value is None or value == "" or value == "N/A":
        return None
    return str(value)


def _parse_fps(rate: Any) -> float | None:
    raw = _opt_str(rate)
    if raw is None or raw == "0/0":
        return None
    try:
        val = float(Fraction(raw))
        return round(val, 6) if val > 0.0 else None
    except (ValueError, ZeroDivisionError):
        return None


def _validate_media_path(file_path: str | Path) -> Path:
    raw = str(file_path)
    if "\x00" in raw:
        raise InvalidMediaPathError("Media path contains null bytes.")
    path = Path(raw)
    if ".." in path.parts:
        raise InvalidMediaPathError("Media path contains traversal segments.", {"path": raw})
    if not path.exists():
        raise InvalidMediaPathError(f"Media file does not exist: {path}", {"path": raw})
    st = path.stat()
    if not stat.S_ISREG(st.st_mode):
        raise InvalidMediaPathError(f"Media path is not a regular file: {path}", {"path": raw})
    if path.suffix.lower() not in SUPPORTED_CONTAINERS:
        raise UnsupportedMediaError(
            f"Unsupported container extension '{path.suffix.lower()}'.",
            {"extension": path.suffix.lower(), "supported": sorted(SUPPORTED_CONTAINERS)},
        )
    return path


def parse_ffprobe_payload(video_id: str, payload: dict[str, Any]) -> ExtractedVideoMetadata:
    """Parse raw FFprobe JSON output into ExtractedVideoMetadata."""
    fmt = payload.get("format") or {}
    container = ContainerMetadata(
        format_name=_opt_str(fmt.get("format_name")),
        format_long_name=_opt_str(fmt.get("format_long_name")),
        duration_sec=_opt_float(fmt.get("duration")),
        file_size_bytes=_opt_int(fmt.get("size")),
        bit_rate=_opt_int(fmt.get("bit_rate")),
        start_time_sec=_opt_float(fmt.get("start_time")),
    )

    video_streams: list[VideoStreamInfo] = []
    audio_streams: list[AudioStreamInfo] = []

    for idx, stream in enumerate(payload.get("streams") or []):
        codec_type = stream.get("codec_type")
        stream_index = int(stream.get("index", idx))
        if codec_type == "video":
            avg_rate = _opt_str(stream.get("avg_frame_rate"))
            r_rate = _opt_str(stream.get("r_frame_rate"))
            avg_fps = _parse_fps(avg_rate)
            nominal_fps = _parse_fps(r_rate)
            if avg_fps is not None and nominal_fps is not None:
                mode: Literal["CFR", "VFR", "UNKNOWN"] = (
                    "CFR" if abs(avg_fps - nominal_fps) <= 0.05 else "VFR"
                )
            else:
                mode = "UNKNOWN"

            video_streams.append(
                VideoStreamInfo(
                    stream_index=stream_index,
                    codec_name=_opt_str(stream.get("codec_name")),
                    width=_opt_int(stream.get("width")),
                    height=_opt_int(stream.get("height")),
                    pixel_format=_opt_str(stream.get("pix_fmt")),
                    avg_frame_rate=avg_rate,
                    avg_fps=avg_fps,
                    r_frame_rate=r_rate,
                    nominal_fps=nominal_fps,
                    time_base=_opt_str(stream.get("time_base")),
                    start_time_sec=_opt_float(stream.get("start_time")),
                    nb_frames=_opt_int(stream.get("nb_frames")),
                    duration_sec=_opt_float(stream.get("duration")),
                    bit_rate=_opt_int(stream.get("bit_rate")),
                    frame_rate_mode=mode,
                )
            )
        elif codec_type == "audio":
            audio_streams.append(
                AudioStreamInfo(
                    stream_index=stream_index,
                    codec_name=_opt_str(stream.get("codec_name")),
                    sample_rate=_opt_int(stream.get("sample_rate")),
                    channels=_opt_int(stream.get("channels")),
                    channel_layout=_opt_str(stream.get("channel_layout")),
                    bit_rate=_opt_int(stream.get("bit_rate")),
                    duration_sec=_opt_float(stream.get("duration")),
                )
            )

    if not video_streams:
        raise NoVideoStreamError("No video stream found in media file.", {"video_id": video_id})

    return ExtractedVideoMetadata(
        video_id=video_id,
        extraction_status=ExtractionStatus.SUCCESS,
        container=container,
        video_streams=video_streams,
        audio_streams=audio_streams,
        errors=[],
    )


def extract_video_metadata(
    file_path: str | Path,
    video_id: str,
    ffprobe_bin: str = "ffprobe",
    timeout_sec: float = 30.0,
) -> ExtractedVideoMetadata:
    """Run FFprobe safely and return structured container, video, and audio metadata."""
    path = _validate_media_path(file_path)
    cmd = [
        ffprobe_bin,
        "-v",
        "error",
        "-show_format",
        "-show_streams",
        "-of",
        "json",
        str(path),
    ]
    try:
        proc = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            check=True,
            timeout=timeout_sec,
        )
    except FileNotFoundError as exc:
        raise FFprobeNotFoundError(f"FFprobe executable not found: {ffprobe_bin}") from exc
    except subprocess.TimeoutExpired as exc:
        raise FFprobeTimeoutError(
            f"FFprobe timed out after {timeout_sec}s for {path}.",
            {"timeout_sec": timeout_sec, "path": str(path)},
        ) from exc
    except subprocess.CalledProcessError as exc:
        raise FFprobeExecutionError(
            f"FFprobe failed for {path}: {exc.stderr.strip()}",
            {"returncode": exc.returncode, "stderr": exc.stderr.strip()},
        ) from exc

    try:
        payload = json.loads(proc.stdout or "{}")
    except json.JSONDecodeError as exc:
        raise FFprobeExecutionError(f"Invalid JSON from FFprobe: {exc}") from exc

    return parse_ffprobe_payload(video_id, payload)
