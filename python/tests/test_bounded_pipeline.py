"""Unit, integration, backpressure, and stress tests for Phase 1.1.6."""

from __future__ import annotations

import subprocess
import time
from pathlib import Path

import numpy as np
import pytest

from phaselab.video.decoder import DecodedFrame, DecoderStreamError, SequentialVideoDecoder
from phaselab.video.pipeline import (
    BoundedVideoPipeline,
    PipelineCancelledError,
    PipelineSettings,
)
from phaselab.video.preprocessing import FramePreprocessor, PreprocessingSettings


def _fake_stream(n: int, *, width: int = 32, height: int = 32):
    arr = np.zeros((height, width, 3), dtype=np.uint8)
    for i in range(n):
        yield DecodedFrame(
            video_id="vid_pipe",
            frame_index=i,
            pts=i * 40,
            time_base_num=1,
            time_base_den=1000,
            timestamp_seconds=i * 0.04,
            width=width,
            height=height,
            pixel_format="rgb24",
            frame=arr,
        )


def test_normal_processing_preserves_order_and_metadata() -> None:
    pipeline = BoundedVideoPipeline(PipelineSettings(queue_capacity=4))
    seen: list[tuple[int, int | None]] = []

    metrics = pipeline.run(
        _fake_stream(12),
        lambda f: (f.frame_index, f.pts),
        on_output=seen.append,
    )

    assert metrics.frames_decoded == 12
    assert metrics.frames_processed == 12
    assert metrics.processing_failures == 0
    assert metrics.peak_queue_depth <= 4
    assert seen == [(i, i * 40) for i in range(12)]


def test_queue_saturation_and_slow_consumer_backpressure() -> None:
    pipeline = BoundedVideoPipeline(PipelineSettings(queue_capacity=2))
    produced = 0

    def _counting_stream():
        nonlocal produced
        for f in _fake_stream(10):
            produced += 1
            yield f

    def _slow_consumer(f: DecodedFrame) -> int:
        time.sleep(0.01)
        return f.frame_index

    metrics = pipeline.run(_counting_stream(), _slow_consumer)
    assert metrics.frames_processed == 10
    assert metrics.peak_queue_depth <= 2


def test_producer_failure_propagates_cleanly() -> None:
    def _failing_stream():
        yield from _fake_stream(2)
        raise RuntimeError("Decoder boom")

    pipeline = BoundedVideoPipeline(PipelineSettings(queue_capacity=2))
    with pytest.raises(RuntimeError, match="Decoder boom"):
        pipeline.run(_failing_stream(), lambda f: f.frame_index)


def test_consumer_failure_propagates_without_deadlock() -> None:
    def _bad_consumer(f: DecodedFrame) -> int:
        if f.frame_index == 3:
            raise ValueError("Consumer boom")
        return f.frame_index

    pipeline = BoundedVideoPipeline(PipelineSettings(queue_capacity=2))
    with pytest.raises(ValueError, match="Consumer boom"):
        pipeline.run(_fake_stream(100), _bad_consumer)


def test_cancellation_during_processing() -> None:
    pipeline = BoundedVideoPipeline(PipelineSettings(queue_capacity=2))

    def _cancelling_consumer(f: DecodedFrame) -> int:
        if f.frame_index == 2:
            pipeline.cancel()
        return f.frame_index

    with pytest.raises(PipelineCancelledError):
        pipeline.run(_fake_stream(50), _cancelling_consumer)


def test_empty_input_completes_cleanly() -> None:
    pipeline = BoundedVideoPipeline(PipelineSettings(queue_capacity=4))
    metrics = pipeline.run([], lambda f: f.frame_index)
    assert metrics.frames_decoded == 0
    assert metrics.frames_processed == 0


def test_end_to_end_real_video_with_decoder_and_preprocessor(tmp_path: Path) -> None:
    clip = tmp_path / "e2e.mp4"
    subprocess.run(
        ["ffmpeg", "-y", "-f", "lavfi", "-i", "testsrc=duration=0.4:size=160x120:rate=25", "-c:v", "mpeg4", str(clip)],
        capture_output=True,
        check=True,
    )

    import cv2

    pre = FramePreprocessor(PreprocessingSettings(max_width=80, max_height=60))
    pipeline = BoundedVideoPipeline(PipelineSettings(queue_capacity=4))
    indices: list[int] = []

    def _consume(f: DecodedFrame):
        rgb = cv2.cvtColor(f.frame, cv2.COLOR_YUV2RGB_I420) if f.pixel_format == "yuv420p" else f.frame
        f_rgb = DecodedFrame(
            video_id=f.video_id,
            frame_index=f.frame_index,
            pts=f.pts,
            time_base_num=f.time_base_num,
            time_base_den=f.time_base_den,
            timestamp_seconds=f.timestamp_seconds,
            width=f.width,
            height=f.height,
            pixel_format="rgb24",
            frame=rgb,
        )
        return pre.process(f_rgb)

    with SequentialVideoDecoder(clip, video_id="vid_e2e") as dec:
        metrics = pipeline.run(dec.iter_frames(), _consume, on_output=lambda pf: indices.append(pf.frame_index))

    assert metrics.frames_decoded == 10
    assert metrics.frames_processed == 10
    assert indices == list(range(10))


def test_corrupt_video_propagates_decoder_stream_error(tmp_path: Path) -> None:
    corrupt = tmp_path / "corrupt.mp4"
    corrupt.write_bytes(b"\x00\x00\x00\x18ftypisom" + b"\xff" * 64)
    pipeline = BoundedVideoPipeline(PipelineSettings(queue_capacity=2))

    with SequentialVideoDecoder(corrupt, video_id="vid_bad") as dec:
        with pytest.raises(DecoderStreamError):
            pipeline.run(dec.iter_frames(), lambda f: f.frame_index)


def test_long_stream_memory_stability() -> None:
    pipeline = BoundedVideoPipeline(PipelineSettings(queue_capacity=4))
    metrics = pipeline.run(_fake_stream(400, width=160, height=120), lambda f: f.frame_index)
    assert metrics.frames_processed == 400
    assert metrics.peak_queue_depth <= 4
    assert metrics.peak_memory_bytes < 5 * 1024 * 1024  # < 5 MiB
