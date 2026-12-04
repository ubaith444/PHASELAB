"""Unit, integration, and coordinate round-trip tests for Phase 1.1.5."""

from __future__ import annotations

import numpy as np
import pytest
from pydantic import ValidationError

from phaselab.video.decoder import DecodedFrame
from phaselab.video.preprocessing import (
    ColorFormat,
    FramePreprocessor,
    InvalidFrameError,
    OutputDtype,
    PreprocessingSettings,
)


def _make_decoded(
    width: int,
    height: int,
    *,
    fill: tuple[int, int, int] = (10, 20, 30),
    dtype=np.uint8,
) -> DecodedFrame:
    arr = np.empty((height, width, 3), dtype=dtype)
    arr[..., 0] = fill[0]
    arr[..., 1] = fill[1]
    arr[..., 2] = fill[2]
    return DecodedFrame(
        video_id="vid_pre",
        frame_index=0,
        pts=0,
        time_base_num=1,
        time_base_den=1000,
        timestamp_seconds=0.0,
        width=width,
        height=height,
        pixel_format="rgb24",
        frame=arr,
    )


def test_landscape_and_portrait_aspect_ratio_preserved() -> None:
    proc = FramePreprocessor(PreprocessingSettings(max_width=640, max_height=360))

    land = proc.process(_make_decoded(1920, 1080))
    assert (land.transform.output_width, land.transform.output_height) == (640, 360)

    port = proc.process(_make_decoded(1080, 1920))
    assert (port.transform.output_width, port.transform.output_height) == (202, 360)


def test_upscale_prevented_by_default_and_allowed_when_enabled() -> None:
    small = _make_decoded(320, 240)
    no_up = FramePreprocessor(PreprocessingSettings(max_width=1280, max_height=720, allow_upscale=False))
    res1 = no_up.process(small)
    assert (res1.transform.output_width, res1.transform.output_height) == (320, 240)

    yes_up = FramePreprocessor(PreprocessingSettings(max_width=1280, max_height=720, allow_upscale=True))
    res2 = yes_up.process(small)
    assert (res2.transform.output_width, res2.transform.output_height) == (960, 720)


def test_letterboxing_and_coordinate_round_trip() -> None:
    # 1920x1080 -> letterboxed into 640x640 => resized 640x360, pad_top=140, pad_bottom=140
    cfg = PreprocessingSettings(
        letterbox_enabled=True,
        target_width=640,
        target_height=640,
    )
    out = FramePreprocessor(cfg).process(_make_decoded(1920, 1080))
    t = out.transform
    assert (t.output_width, t.output_height) == (640, 640)
    assert (t.resized_width, t.resized_height) == (640, 360)
    assert t.pad_top == 140
    assert t.pad_bottom == 140
    assert t.pad_left == 0

    orig_box = (100.0, 200.0, 500.0, 800.0)
    fwd = t.forward_box(*orig_box)
    inv = t.inverse_box(*fwd)
    assert inv == pytest.approx(orig_box, abs=1e-4)

    # Boundary clipping
    clipped = t.inverse_box(-50.0, -50.0, 700.0, 700.0)
    assert clipped == (0.0, 0.0, 1920.0, 1080.0)


def test_bgr_rgb_conversion_and_float32_and_no_source_mutation() -> None:
    src = _make_decoded(64, 48, fill=(10, 20, 30))
    src_copy = src.frame.copy()

    cfg = PreprocessingSettings(
        resize_enabled=False,
        input_color_format=ColorFormat.BGR,
        output_color_format=ColorFormat.RGB,
        output_dtype=OutputDtype.FLOAT32,
    )
    out = FramePreprocessor(cfg).process(src)

    assert np.array_equal(src.frame, src_copy)
    assert out.frame.dtype == np.float32
    assert out.frame[0, 0, 0] == pytest.approx(30.0 / 255.0)
    assert out.frame[0, 0, 2] == pytest.approx(10.0 / 255.0)


def test_invalid_frames_and_config_rejected() -> None:
    proc = FramePreprocessor()

    empty = DecodedFrame("v", 0, 0, 1, 1000, 0.0, 0, 0, "rgb24", np.empty((0, 0, 3), dtype=np.uint8))
    with pytest.raises(InvalidFrameError):
        proc.process(empty)

    bad_shape = DecodedFrame("v", 0, 0, 1, 1000, 0.0, 10, 10, "gray", np.zeros((10, 10), dtype=np.uint8))
    with pytest.raises(InvalidFrameError):
        proc.process(bad_shape)

    alpha_shape = DecodedFrame("v", 0, 0, 1, 1000, 0.0, 10, 10, "rgba", np.zeros((10, 10, 4), dtype=np.uint8))
    with pytest.raises(InvalidFrameError):
        proc.process(alpha_shape)

    with pytest.raises(ValidationError):
        PreprocessingSettings(letterbox_enabled=True, target_width=None, target_height=640)
