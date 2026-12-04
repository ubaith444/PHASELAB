"""Validated Pydantic configuration for Phase 1.1.5 frame preprocessing."""

from __future__ import annotations

from enum import Enum

from pydantic import BaseModel, Field, model_validator


class ColorFormat(str, Enum):
    BGR = "bgr"
    RGB = "rgb"


class InterpolationMethod(str, Enum):
    NEAREST = "nearest"
    LINEAR = "linear"
    AREA = "area"
    CUBIC = "cubic"


class OutputDtype(str, Enum):
    UINT8 = "uint8"
    FLOAT32 = "float32"


class PreprocessingSettings(BaseModel):
    """Configuration for deterministic frame resizing, letterboxing, and color handling."""

    resize_enabled: bool = True
    max_width: int = Field(default=1280, ge=1)
    max_height: int = Field(default=720, ge=1)
    preserve_aspect_ratio: bool = True
    allow_upscale: bool = False
    letterbox_enabled: bool = False
    target_width: int | None = Field(default=None, ge=1)
    target_height: int | None = Field(default=None, ge=1)
    letterbox_fill_value: int = Field(default=114, ge=0, le=255)
    interpolation: InterpolationMethod = InterpolationMethod.LINEAR
    input_color_format: ColorFormat = ColorFormat.RGB
    output_color_format: ColorFormat = ColorFormat.RGB
    output_dtype: OutputDtype = OutputDtype.UINT8

    @model_validator(mode="after")
    def _validate_letterbox(self) -> PreprocessingSettings:
        if self.letterbox_enabled and (self.target_width is None or self.target_height is None):
            raise ValueError("target_width and target_height are required when letterbox_enabled=True.")
        return self
