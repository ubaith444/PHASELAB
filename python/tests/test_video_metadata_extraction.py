"""Unit and real FFprobe integration tests for Phase 1.1.2 metadata extraction."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

import pytest

from phaselab.video.metadata_extractor import (
    ExtractionStatus,
    FFprobeExecutionError,
    FFprobeNotFoundError,
    FFprobeTimeoutError,
    InvalidMediaPathError,
    NoVideoStreamError,
    UnsupportedMediaError,
    extract_video_metadata,
    parse_ffprobe_payload,
)


def _generate_fixture(dest: Path, *, audio: bool = False, vfr: bool = False) -> None:
    cmd = [
        "ffmpeg",
        "-y",
        "-f",
        "lavfi",
        "-i",
        "testsrc=duration=0.4:size=320x240:rate=25",
    ]
    if audio:
        cmd.extend(["-f", "lavfi", "-i", "sine=frequency=440:duration=0.4"])
    if vfr:
        cmd.extend(["-vf", "setpts=PTS+0.02*sin(N)/TB", "-fps_mode", "vfr"])
    cmd.extend(["-c:v", "mpeg4"])
    if audio:
        cmd.extend(["-c:a", "aac"])
    cmd.append(str(dest))
    subprocess.run(cmd, capture_output=True, check=True)


def test_parse_ffprobe_payload_missing_fields_are_none() -> None:
    payload = {
        "format": {"format_name": "mp4"},
        "streams": [
            {
                "index": 0,
                "codec_type": "video",
                "codec_name": "h264",
                "avg_frame_rate": "0/0",
                "r_frame_rate": "N/A",
            }
        ],
    }
    meta = parse_ffprobe_payload("vid_001", payload)
    assert meta.video_id == "vid_001"
    assert meta.extraction_status == ExtractionStatus.SUCCESS
    assert meta.container is not None
    assert meta.container.duration_sec is None
    assert meta.container.bit_rate is None
    vs = meta.video_streams[0]
    assert vs.avg_fps is None
    assert vs.nominal_fps is None
    assert vs.nb_frames is None
    assert vs.frame_rate_mode == "UNKNOWN"
    # JSON serialization check
    roundtrip = json.loads(meta.model_dump_json())
    assert roundtrip["video_id"] == "vid_001"


def test_parse_ffprobe_payload_no_video_stream() -> None:
    payload = {
        "format": {"format_name": "mp4"},
        "streams": [{"index": 0, "codec_type": "audio", "codec_name": "aac"}],
    }
    with pytest.raises(NoVideoStreamError):
        parse_ffprobe_payload("vid_audio_only", payload)


@pytest.mark.parametrize("ext", ["mp4", "mov", "mkv", "avi"])
def test_real_ffprobe_supported_containers_and_audio(tmp_path: Path, ext: str) -> None:
    clip = tmp_path / f"sample.{ext}"
    _generate_fixture(clip, audio=True)

    meta = extract_video_metadata(clip, video_id=f"vid_{ext}")
    assert meta.extraction_status == ExtractionStatus.SUCCESS
    assert meta.container is not None
    assert meta.container.file_size_bytes == clip.stat().st_size
    assert len(meta.video_streams) == 1
    assert len(meta.audio_streams) == 1

    vs = meta.video_streams[0]
    assert vs.width == 320
    assert vs.height == 240
    assert vs.time_base is not None

    # Cross-check against direct ffprobe JSON
    direct = json.loads(
        subprocess.run(
            ["ffprobe", "-v", "error", "-show_format", "-show_streams", "-of", "json", str(clip)],
            capture_output=True,
            text=True,
            check=True,
        ).stdout
    )
    assert vs.codec_name == direct["streams"][0]["codec_name"]


def test_real_ffprobe_vfr_distinction(tmp_path: Path) -> None:
    clip = tmp_path / "vfr_sample.mkv"
    _generate_fixture(clip, vfr=True)
    meta = extract_video_metadata(clip, video_id="vid_vfr")
    vs = meta.video_streams[0]
    assert vs.avg_frame_rate is not None
    assert vs.r_frame_rate is not None
    assert vs.time_base is not None


def test_extract_corrupt_file_raises_execution_error(tmp_path: Path) -> None:
    corrupt = tmp_path / "corrupt.mp4"
    corrupt.write_bytes(b"\x00\x00\x00\x18ftypisom" + b"\xff" * 64)
    with pytest.raises(FFprobeExecutionError):
        extract_video_metadata(corrupt, video_id="vid_corrupt")


def test_extract_unsupported_extension(tmp_path: Path) -> None:
    bad = tmp_path / "notes.txt"
    bad.write_text("hello")
    with pytest.raises(UnsupportedMediaError):
        extract_video_metadata(bad, video_id="vid_txt")


def test_extract_path_traversal_rejected(tmp_path: Path) -> None:
    with pytest.raises(InvalidMediaPathError):
        extract_video_metadata(tmp_path / ".." / "evil.mp4", video_id="vid_evil")


def test_extract_missing_ffprobe_binary(tmp_path: Path) -> None:
    clip = tmp_path / "dummy.mp4"
    clip.write_bytes(b"0" * 16)
    with pytest.raises(FFprobeNotFoundError):
        extract_video_metadata(clip, video_id="vid_nobin", ffprobe_bin="nonexistent_ffprobe_bin")


def test_extract_ffprobe_timeout(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    clip = tmp_path / "dummy.mp4"
    clip.write_bytes(b"0" * 16)

    def _timeout(*args, **kwargs):
        raise subprocess.TimeoutExpired(cmd="ffprobe", timeout=0.01)

    monkeypatch.setattr(subprocess, "run", _timeout)
    with pytest.raises(FFprobeTimeoutError):
        extract_video_metadata(clip, video_id="vid_timeout", timeout_sec=0.01)
