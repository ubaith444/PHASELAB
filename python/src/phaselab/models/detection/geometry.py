"""Coordinate restoration from letterboxed space to original-frame pixel space."""

from __future__ import annotations

from phaselab.video.preprocessing.contracts import SpatialTransform


def restore_box_coordinates(
    x1: float,
    y1: float,
    x2: float,
    y2: float,
    transform: SpatialTransform,
) -> tuple[float, float, float, float]:
    """Map a bounding box from preprocessed/letterboxed space back to original pixels."""
    return transform.inverse_box(x1, y1, x2, y2)
