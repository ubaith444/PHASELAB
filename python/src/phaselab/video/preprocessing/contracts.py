"""Data contracts and spatial coordinate transformations for Phase 1.1.5."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import numpy as np

from phaselab.video.preprocessing.config import ColorFormat


class PreprocessingError(Exception):
    """Base structured error for frame preprocessing."""

    def __init__(self, code: str, message: str, details: dict[str, Any] | None = None) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.details = details or {}


class InvalidFrameError(PreprocessingError):
    """Raised when an input frame is empty, malformed, or has invalid shape/dtype."""

    def __init__(self, message: str, details: dict[str, Any] | None = None) -> None:
        super().__init__("INVALID_FRAME", message, details)


@dataclass(frozen=True, slots=True)
class SpatialTransform:
    """Bijective spatial mapping between original, resized, and letterboxed coordinates."""

    orig_width: int
    orig_height: int
    resized_width: int
    resized_height: int
    output_width: int
    output_height: int
    scale_x: float
    scale_y: float
    pad_left: int = 0
    pad_top: int = 0
    pad_right: int = 0
    pad_bottom: int = 0

    def forward_box(
        self, x1: float, y1: float, x2: float, y2: float
    ) -> tuple[float, float, float, float]:
        """Map bounding box from original frame coordinates to preprocessed output coordinates."""
        ox1 = max(0.0, min(float(self.output_width), x1 * self.scale_x + self.pad_left))
        oy1 = max(0.0, min(float(self.output_height), y1 * self.scale_y + self.pad_top))
        ox2 = max(0.0, min(float(self.output_width), x2 * self.scale_x + self.pad_left))
        oy2 = max(0.0, min(float(self.output_height), y2 * self.scale_y + self.pad_top))
        return (ox1, oy1, ox2, oy2)

    def inverse_box(
        self, x1: float, y1: float, x2: float, y2: float
    ) -> tuple[float, float, float, float]:
        """Map bounding box from preprocessed output coordinates back to original coordinates."""
        ix1 = max(0.0, min(float(self.orig_width), (x1 - self.pad_left) / self.scale_x))
        iy1 = max(0.0, min(float(self.orig_height), (y1 - self.pad_top) / self.scale_y))
        ix2 = max(0.0, min(float(self.orig_width), (x2 - self.pad_left) / self.scale_x))
        iy2 = max(0.0, min(float(self.orig_height), (y2 - self.pad_top) / self.scale_y))
        return (ix1, iy1, ix2, iy2)


@dataclass(frozen=True, slots=True)
class PreprocessedFrame:
    """Traceable preprocessed frame ready for downstream detection."""

    video_id: str
    frame_index: int
    pts: int | None
    time_base_num: int
    time_base_den: int
    timestamp_seconds: float | None
    color_format: ColorFormat
    dtype: str
    transform: SpatialTransform
    frame: np.ndarray
