"""Deterministic, memory-efficient frame preprocessing (Phase 1.1.5)."""

from __future__ import annotations

from collections.abc import Iterable, Iterator

import cv2
import numpy as np

from phaselab.video.decoder import DecodedFrame
from phaselab.video.preprocessing.config import (
    ColorFormat,
    InterpolationMethod,
    OutputDtype,
    PreprocessingSettings,
)
from phaselab.video.preprocessing.contracts import (
    InvalidFrameError,
    PreprocessedFrame,
    SpatialTransform,
)

_INTERPOLATION_MAP = {
    InterpolationMethod.NEAREST: cv2.INTER_NEAREST,
    InterpolationMethod.LINEAR: cv2.INTER_LINEAR,
    InterpolationMethod.AREA: cv2.INTER_AREA,
    InterpolationMethod.CUBIC: cv2.INTER_CUBIC,
}


class FramePreprocessor:
    """Stateless, deterministic preprocessor for DecodedFrame objects."""

    def __init__(self, settings: PreprocessingSettings | None = None) -> None:
        self._settings = settings or PreprocessingSettings()

    @property
    def settings(self) -> PreprocessingSettings:
        return self._settings

    def _validate_frame(self, decoded: DecodedFrame) -> np.ndarray:
        arr = decoded.frame
        if arr is None or not isinstance(arr, np.ndarray) or arr.size == 0:
            raise InvalidFrameError(
                "Decoded frame array is empty or missing.",
                {"frame_index": decoded.frame_index},
            )
        if arr.ndim != 3 or arr.shape[2] != 3:
            raise InvalidFrameError(
                f"Expected HxWx3 image array, got shape {arr.shape}.",
                {"shape": arr.shape, "frame_index": decoded.frame_index},
            )
        if arr.dtype not in (np.uint8, np.float32):
            raise InvalidFrameError(
                f"Unsupported frame dtype {arr.dtype}; expected uint8 or float32.",
                {"dtype": str(arr.dtype)},
            )
        h, w = arr.shape[:2]
        if w != decoded.width or h != decoded.height:
            raise InvalidFrameError(
                f"Array dimensions ({w}x{h}) do not match metadata ({decoded.width}x{decoded.height}).",
            )
        return arr

    def _compute_resize_dims(self, orig_w: int, orig_h: int) -> tuple[int, int]:
        s = self._settings
        if not s.resize_enabled:
            return orig_w, orig_h

        bound_w = s.target_width if (s.letterbox_enabled and s.target_width is not None) else s.max_width
        bound_h = s.target_height if (s.letterbox_enabled and s.target_height is not None) else s.max_height

        if not s.preserve_aspect_ratio:
            new_w = bound_w if s.allow_upscale else min(orig_w, bound_w)
            new_h = bound_h if s.allow_upscale else min(orig_h, bound_h)
            return max(1, new_w), max(1, new_h)

        scale = min(bound_w / orig_w, bound_h / orig_h)
        if not s.allow_upscale:
            scale = min(1.0, scale)

        new_w = max(1, int(round(orig_w * scale)))
        new_h = max(1, int(round(orig_h * scale)))
        return new_w, new_h

    def process(self, decoded: DecodedFrame) -> PreprocessedFrame:
        """Preprocess a single DecodedFrame without mutating the source array."""
        arr = self._validate_frame(decoded)
        orig_h, orig_w = arr.shape[:2]
        s = self._settings

        work = arr if arr.flags.c_contiguous else np.ascontiguousarray(arr)

        if s.input_color_format != s.output_color_format:
            code = (
                cv2.COLOR_BGR2RGB
                if s.input_color_format == ColorFormat.BGR
                else cv2.COLOR_RGB2BGR
            )
            work = cv2.cvtColor(work, code)

        res_w, res_h = self._compute_resize_dims(orig_w, orig_h)
        if (res_w, res_h) != (orig_w, orig_h):
            interp = _INTERPOLATION_MAP[s.interpolation]
            work = cv2.resize(work, (res_w, res_h), interpolation=interp)

        scale_x = res_w / orig_w
        scale_y = res_h / orig_h

        pad_left = pad_top = pad_right = pad_bottom = 0
        out_w, out_h = res_w, res_h

        if s.letterbox_enabled:
            assert s.target_width is not None and s.target_height is not None
            out_w = s.target_width
            out_h = s.target_height
            dw = max(0, out_w - res_w)
            dh = max(0, out_h - res_h)
            pad_left = dw // 2
            pad_right = dw - pad_left
            pad_top = dh // 2
            pad_bottom = dh - pad_top
            if dw > 0 or dh > 0:
                fill = (s.letterbox_fill_value,) * 3
                work = cv2.copyMakeBorder(
                    work,
                    pad_top,
                    pad_bottom,
                    pad_left,
                    pad_right,
                    cv2.BORDER_CONSTANT,
                    value=fill,
                )

        if s.output_dtype == OutputDtype.FLOAT32 and work.dtype != np.float32:
            work = work.astype(np.float32) / 255.0
        elif s.output_dtype == OutputDtype.UINT8 and work.dtype != np.uint8:
            work = np.clip(work * 255.0, 0, 255).astype(np.uint8)
        elif work is arr:
            # Ensure caller receives an independent buffer
            work = work.copy()

        transform = SpatialTransform(
            orig_width=orig_w,
            orig_height=orig_h,
            resized_width=res_w,
            resized_height=res_h,
            output_width=out_w,
            output_height=out_h,
            scale_x=scale_x,
            scale_y=scale_y,
            pad_left=pad_left,
            pad_top=pad_top,
            pad_right=pad_right,
            pad_bottom=pad_bottom,
        )

        return PreprocessedFrame(
            video_id=decoded.video_id,
            frame_index=decoded.frame_index,
            pts=decoded.pts,
            time_base_num=decoded.time_base_num,
            time_base_den=decoded.time_base_den,
            timestamp_seconds=decoded.timestamp_seconds,
            color_format=s.output_color_format,
            dtype=str(work.dtype),
            transform=transform,
            frame=work,
        )

    def process_stream(self, frames: Iterable[DecodedFrame]) -> Iterator[PreprocessedFrame]:
        """Stream-preprocess an iterable of DecodedFrame objects."""
        for frame in frames:
            yield self.process(frame)
