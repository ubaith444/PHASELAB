"""Unit, integration, and regression tests for Phase 1.1.4 configurable frame sampling."""

from __future__ import annotations

import subprocess
import tracemalloc
from pathlib import Path

import numpy as np
import pytest
from pydantic import ValidationError

from phaselab.video.decoder import DecodedFrame, DecoderStreamError, SequentialVideoDecoder
from phaselab.video.sampling import (
    FrameSampler,
    SamplingInputError,
    SamplingSettings,
    SamplingStrategy,
    SelectionPolicy,
    sample_video,
)


def _fake_frames(timestamps: list[float | None], *, width: int = 16, height: int = 16) -> list[DecodedFrame]:
    arr = np.zeros((height, width, 3), dtype=np.uint8)
    out = []
    for idx, ts in enumerate(timestamps):
        pts = int(round(ts * 1000)) if ts is not None else None
        out.append(
            DecodedFrame(
                video_id="vid_syn",
                frame_index=idx,
                pts=pts,
                time_base_num=1,
                time_base_den=1000,
                timestamp_seconds=ts,
                width=width,
                height=height,
                pixel_format="rgb24",
                frame=arr,
            )
        )
    return out


def _make_video(dest: Path, *, duration: float = 1.0, rate: int = 25, vfr: bool = False) -> None:
    cmd = [
        "ffmpeg",
        "-y",
        "-f",
        "lavfi",
        "-i",
        f"testsrc=duration={duration}:size=160x120:rate={rate}",
    ]
    if vfr:
        cmd.extend(["-vf", "setpts=PTS+0.02*sin(N)/TB", "-fps_mode", "vfr"])
    cmd.extend(["-c:v", "mpeg4", str(dest)])
    subprocess.run(cmd, capture_output=True, check=True)


def test_every_frame_sampling() -> None:
    frames = _fake_frames([0.0, 0.1, 0.2, 0.3])
    selected = list(FrameSampler(SamplingSettings(strategy=SamplingStrategy.EVERY_FRAME)).sample(frames))
    assert [f.frame_index for f in selected] == [0, 1, 2, 3]


def test_frame_interval_and_last_frame_preservation() -> None:
    frames = _fake_frames([0.0, 0.1, 0.2, 0.3, 0.4])
    cfg = SamplingSettings(
        strategy=SamplingStrategy.FRAME_INTERVAL,
        frame_interval=2,
        preserve_last_frame=True,
    )
    selected = list(FrameSampler(cfg).sample(frames))
    assert [f.frame_index for f in selected] == [0, 2, 4]

    cfg_no_dup = SamplingSettings(
        strategy=SamplingStrategy.FRAME_INTERVAL,
        frame_interval=2,
        preserve_last_frame=True,
    )
    frames_4 = _fake_frames([0.0, 0.1, 0.2, 0.3])
    selected_4 = list(FrameSampler(cfg_no_dup).sample(frames_4))
    assert [f.frame_index for f in selected_4] == [0, 2, 3]


def test_target_fps_and_time_interval_cfr() -> None:
    # 10 fps synthetic stream: 0.0, 0.1, ..., 0.9
    frames = _fake_frames([i * 0.1 for i in range(10)])
    cfg_fps = SamplingSettings(strategy=SamplingStrategy.TARGET_FPS, target_fps=5.0)
    sel_fps = list(FrameSampler(cfg_fps).sample(frames))
    assert [f.frame_index for f in sel_fps] == [0, 2, 4, 6, 8]

    cfg_time = SamplingSettings(
        strategy=SamplingStrategy.TIME_INTERVAL,
        time_interval_seconds=0.3,
        preserve_first_frame=False,
    )
    sel_time = list(FrameSampler(cfg_time).sample(frames))
    assert [f.frame_index for f in sel_time] == [3, 6, 9]


def test_explicit_timestamps_policies_tolerance_and_out_of_range() -> None:
    frames = _fake_frames([0.0, 0.2, 0.5, 0.9])
    cfg = SamplingSettings(
        strategy=SamplingStrategy.EXPLICIT_TIMESTAMPS,
        explicit_timestamps=[0.18, 0.52, 2.5],  # 2.5 is out of range
        selection_policy=SelectionPolicy.NEAREST,
        tolerance_seconds=0.05,
    )
    selected = list(FrameSampler(cfg).sample(frames))
    assert [f.frame_index for f in selected] == [1, 2]

    cfg_after = SamplingSettings(
        strategy=SamplingStrategy.EXPLICIT_TIMESTAMPS,
        explicit_timestamps=[0.18],
        selection_policy=SelectionPolicy.FIRST_AFTER,
        tolerance_seconds=0.05,
    )
    assert [f.frame_index for f in FrameSampler(cfg_after).sample(frames)] == [1]

    cfg_before = SamplingSettings(
        strategy=SamplingStrategy.EXPLICIT_TIMESTAMPS,
        explicit_timestamps=[0.18],
        selection_policy=SelectionPolicy.LAST_BEFORE,
        tolerance_seconds=0.2,
    )
    assert [f.frame_index for f in FrameSampler(cfg_before).sample(frames)] == [0]


def test_missing_duplicate_and_non_monotonic_pts() -> None:
    frames = _fake_frames([0.0, None, 0.2, 0.2, 0.1, 0.4])
    cfg = SamplingSettings(strategy=SamplingStrategy.TIME_INTERVAL, time_interval_seconds=0.2)
    sampler = FrameSampler(cfg)
    selected = list(sampler.sample(frames))
    assert [f.frame_index for f in selected] == [0, 2, 5]
    # No duplicate frame_index
    assert len({f.frame_index for f in selected}) == len(selected)
    assert sampler.skipped_non_monotonic == 1
    assert [s["reason"] for s in sampler.skipped_frames] == ["missing_pts", "non_monotonic_pts"]


def test_invalid_configurations() -> None:
    with pytest.raises(ValidationError):
        SamplingSettings(strategy=SamplingStrategy.FRAME_INTERVAL, frame_interval=None)
    with pytest.raises(ValidationError):
        SamplingSettings(strategy=SamplingStrategy.TARGET_FPS, target_fps=-1.0)
    with pytest.raises(ValidationError):
        SamplingSettings(strategy=SamplingStrategy.EXPLICIT_TIMESTAMPS, explicit_timestamps=[])
    with pytest.raises(ValidationError):
        SamplingSettings(strategy=SamplingStrategy.EXPLICIT_TIMESTAMPS, explicit_timestamps=[-0.5])


def test_empty_stream_raises_input_error() -> None:
    with pytest.raises(SamplingInputError):
        list(FrameSampler(SamplingSettings()).sample([]))


def test_real_cfr_and_vfr_integration_and_determinism(tmp_path: Path) -> None:
    cfr_clip = tmp_path / "cfr.mp4"
    vfr_clip = tmp_path / "vfr.mkv"
    _make_video(cfr_clip, duration=0.8, rate=25, vfr=False)
    _make_video(vfr_clip, duration=0.8, rate=25, vfr=True)

    cfg = SamplingSettings(strategy=SamplingStrategy.TARGET_FPS, target_fps=5.0)
    run1 = [f.frame_index for f in sample_video(SequentialVideoDecoder(cfr_clip, "v_cfr"), cfg)]
    run2 = [f.frame_index for f in sample_video(SequentialVideoDecoder(cfr_clip, "v_cfr"), cfg)]
    assert run1 == run2
    assert len(run1) >= 3

    vfr_frames = list(sample_video(SequentialVideoDecoder(vfr_clip, "v_vfr"), cfg))
    assert len(vfr_frames) >= 3
    assert all(f.pts is not None and f.time_base_den > 0 for f in vfr_frames)


def test_corrupt_video_raises_decoder_stream_error(tmp_path: Path) -> None:
    corrupt = tmp_path / "corrupt.mp4"
    corrupt.write_bytes(b"\x00\x00\x00\x18ftypisom" + b"\xff" * 64)
    with pytest.raises(DecoderStreamError):
        list(sample_video(SequentialVideoDecoder(corrupt, "v_bad"), SamplingSettings()))


def test_memory_bounded_streaming() -> None:
    def _gen():
        arr = np.zeros((240, 320, 3), dtype=np.uint8)
        for i in range(500):
            yield DecodedFrame(
                video_id="vid_mem",
                frame_index=i,
                pts=i * 40,
                time_base_num=1,
                time_base_den=1000,
                timestamp_seconds=i * 0.04,
                width=320,
                height=240,
                pixel_format="rgb24",
                frame=arr,
            )

    tracemalloc.start()
    cfg = SamplingSettings(strategy=SamplingStrategy.TARGET_FPS, target_fps=5.0)
    count = sum(1 for _ in FrameSampler(cfg).sample(_gen()))
    _, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()

    assert count > 0
    assert peak < 5 * 1024 * 1024  # < 5 MiB for 500-frame stream
