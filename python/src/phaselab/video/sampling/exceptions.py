"""Structured exceptions for Phase 1.1.4 configurable frame sampling."""

from __future__ import annotations

from typing import Any


class FrameSamplingError(Exception):
    """Base structured error for frame sampling."""

    def __init__(self, code: str, message: str, details: dict[str, Any] | None = None) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.details = details or {}


class SamplingConfigError(FrameSamplingError):
    """Raised when sampling configuration is invalid."""

    def __init__(self, message: str, details: dict[str, Any] | None = None) -> None:
        super().__init__("SAMPLING_CONFIG_ERROR", message, details)


class SamplingInputError(FrameSamplingError):
    """Raised when input stream is empty or invalid."""

    def __init__(self, message: str, details: dict[str, Any] | None = None) -> None:
        super().__init__("SAMPLING_INPUT_ERROR", message, details)
