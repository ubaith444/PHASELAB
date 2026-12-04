"""Observation status enums for independent ball-detection contracts."""

from __future__ import annotations

from enum import Enum


class BallObservationStatus(str, Enum):
    """Canonical frame-level ball observation states."""

    DETECTED = "DETECTED"
    UNCERTAIN = "UNCERTAIN"
    NOT_DETECTED = "NOT_DETECTED"
    INVALID_FRAME = "INVALID_FRAME"
