"""Unit and integration tests for Phase 1.1.3 sequential video decoding."""

from __future__ import annotations

import subprocess
from fractions import Fraction
from pathlib import Path

import numpy as np
import pytest

from phaselab.video.decoder import (
    DecodedFrame,
    DecoderInputError,
    DecoderStreamError,
    SequentialVideoDecoder,
)


def _make_video(
    dest: Path,
    *,
    duration: float = 0.4,
    rate: int = 25,
    vfr: bool = False,
    start_offset: float = 0.0,
) -> None:
    cmd = [
        "ffmpeg",
        "-y",
        "-f",
        "lavfi",
        "-i",
        f"testsrc=duration={duration}:size=160x120:rate={rate}",
    ]
    vf_parts = []
    if vfr:
        vf_parts.append("setpts=PTS+0.02*sin(N)/TB")
    if start_offset > 0:
        vf_parts.append(f"setpts=PTS+{start_offset}/TB")
    if vf_parts:
        cmd.extend(["-vf", ",".join(vf_parts)])
    if vfr:
        cmd.extend(["-fps_mode", "vfr"])
    cmd.extend(["-c:v", "mpeg4", str(dest)])
    subprocess.run(cmd, capture_output=True, check=True)


@pytest.mark.parametrize("ext", ["mp4", "mov", "mkv", "avi"])
def test_sequential_decode_supported_containers(tmp_path: Path, ext: str) -> None:
    clip = tmp_path / f"sample.{ext}"
    _make_video(clip)

    with SequentialVideoDecoder(clip, video_id=f"vid_{ext}") as decoder:
        frames = list(decoder.iter_frames())

    assert decoder.is_closed
    assert len(frames) == 10
    for idx, frame in enumerate(frames):
        assert isinstance(frame, DecodedFrame)
        assert frame.video_id == f"vid_{ext}"
        assert frame.frame_index == idx
        assert frame.width == 160
        assert frame.height == 120
        assert frame.time_base_den > 0
        assert isinstance(frame.frame, np.ndarray)
        if frame.pts is not None:
            expected = float(Fraction(frame.pts * frame.time_base_num, frame.time_base_den))
            assert frame.timestamp_seconds == pytest.approx(expected)


def test_vfr_and_nonzero_start_time_preserved(tmp_path: Path) -> None:
    clip = tmp_path / "vfr_offset.mkv"
    _make_video(clip, vfr=True, start_offset=1.5)

    with SequentialVideoDecoder(clip, video_id="vid_vfr") as decoder:
        frames = list(decoder.iter_frames())

    assert len(frames) > 0
    assert frames[0].timestamp_seconds is not None
    assert frames[0].timestamp_seconds >= 1.4


def test_repeated_decoding_is_consistent(tmp_path: Path) -> None:
    clip = tmp_path / "repeat.mp4"
    _make_video(clip)

    with SequentialVideoDecoder(clip, video_id="vid_rep") as d1:
        f1 = [(f.frame_index, f.pts, f.timestamp_seconds) for f in d1.iter_frames()]
    with SequentialVideoDecoder(clip, video_id="vid_rep") as d2:
        f2 = [(f.frame_index, f.pts, f.timestamp_seconds) for f in d2.iter_frames()]

    assert f1 == f2


def test_resource_cleanup_on_early_exit(tmp_path: Path) -> None:
    clip = tmp_path / "early.mp4"
    _make_video(clip)

    decoder = SequentialVideoDecoder(clip, video_id="vid_early")
    gen = decoder.iter_frames()
    first = next(gen)
    assert first.frame_index == 0
    gen.close()
    assert decoder.is_closed


def test_missing_and_duplicate_pts_handling(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    clip = tmp_path / "pts_edge.mp4"
    _make_video(clip, duration=0.16, rate=25)

    import av

    orig_open = av.open

    class _FakeFrame:
        def __init__(self, pts, real_frame):
            self.pts = pts
            self.width = real_frame.width
            self.height = real_frame.height
            self.format = real_frame.format
            self._real = real_frame

        def to_ndarray(self):
            return self._real.to_ndarray()

    class _FakeContainer:
        def __init__(self, real):
            self._real = real
            self.streams = real.streams

        def decode(self, video=0):
            pts_seq = [None, 100, 100]
            for i, f in enumerate(self._real.decode(video=video)):
                yield _FakeFrame(pts_seq[i] if i < len(pts_seq) else f.pts, f)

        def close(self):
            self._real.close()

    monkeypatch.setattr(av, "open", lambda *a, **kw: _FakeContainer(orig_open(*a, **kw)))

    with SequentialVideoDecoder(clip, video_id="vid_pts") as decoder:
        frames = list(decoder.iter_frames())

    assert frames[0].pts is None
    assert frames[0].timestamp_seconds is None
    assert frames[1].pts == 100
    assert frames[1].is_duplicate_pts is False
    assert frames[2].pts == 100
    assert frames[2].is_duplicate_pts is True


def test_invalid_inputs_and_corrupt_file(tmp_path: Path) -> None:
    with pytest.raises(DecoderInputError):
        SequentialVideoDecoder(tmp_path / "missing.mp4", video_id="vid_missing")

    empty = tmp_path / "empty.mp4"
    empty.write_bytes(b"")
    with pytest.raises(DecoderInputError):
        SequentialVideoDecoder(empty, video_id="vid_empty")

    unsupported = tmp_path / "bad.txt"
    unsupported.write_text("hello")
    with pytest.raises(DecoderInputError):
        SequentialVideoDecoder(unsupported, video_id="vid_txt")

    corrupt = tmp_path / "corrupt.mp4"
    corrupt.write_bytes(b"\x00\x00\x00\x18ftypisom" + b"\xff" * 64)
    with SequentialVideoDecoder(corrupt, video_id="vid_corrupt") as decoder:
        with pytest.raises(DecoderStreamError):
            list(decoder.iter_frames())
    assert decoder.is_closed
