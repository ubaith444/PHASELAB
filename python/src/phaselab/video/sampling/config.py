"""Validated Pydantic configuration for Phase 1.1.4 configurable frame sampling."""

from __future__ import annotations

from enum import Enum

from pydantic import BaseModel, Field, model_validator


class SamplingStrategy(str, Enum):
    EVERY_FRAME = "every_frame"
    FRAME_INTERVAL = "frame_interval"
    TARGET_FPS = "target_fps"
    TIME_INTERVAL = "time_interval"
    EXPLICIT_TIMESTAMPS = "explicit_timestamps"


class SelectionPolicy(str, Enum):
    NEAREST = "nearest"
    FIRST_AFTER = "first_after"
    LAST_BEFORE = "last_before"


class TimestampSource(str, Enum):
    PTS = "pts"


class SamplingSettings(BaseModel):
    """Configuration for deterministic, timestamp-aware frame sampling."""

    strategy: SamplingStrategy = SamplingStrategy.EVERY_FRAME
    target_fps: float | None = Field(default=None, gt=0.0)
    frame_interval: int | None = Field(default=None, ge=1)
    time_interval_seconds: float | None = Field(default=None, gt=0.0)
    explicit_timestamps: list[float] = Field(default_factory=list)
    preserve_first_frame: bool = True
    preserve_last_frame: bool = False
    timestamp_source: TimestampSource = TimestampSource.PTS
    selection_policy: SelectionPolicy = SelectionPolicy.NEAREST
    tolerance_seconds: float = Field(default=0.1, ge=0.0)

    @model_validator(mode="after")
    def _validate_strategy_fields(self) -> SamplingSettings:
        if self.strategy == SamplingStrategy.FRAME_INTERVAL and self.frame_interval is None:
            raise ValueError("frame_interval is required when strategy='frame_interval'.")
        if self.strategy == SamplingStrategy.TARGET_FPS and self.target_fps is None:
            raise ValueError("target_fps is required when strategy='target_fps'.")
        if self.strategy == SamplingStrategy.TIME_INTERVAL and self.time_interval_seconds is None:
            raise ValueError("time_interval_seconds is required when strategy='time_interval'.")
        if self.strategy == SamplingStrategy.EXPLICIT_TIMESTAMPS:
            if not self.explicit_timestamps:
                raise ValueError("explicit_timestamps must be non-empty when strategy='explicit_timestamps'.")
            if any(t < 0.0 for t in self.explicit_timestamps):
                raise ValueError("explicit_timestamps must be non-negative.")
        return self
