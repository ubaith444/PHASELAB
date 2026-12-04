"""Ball-size categorization based on ground-truth bounding-box dimensions."""

from __future__ import annotations

from enum import Enum

from phaselab.datasets.annotations import BoundingBoxXYXY


class BallSizeGroup(str, Enum):
    """Explicit ball-size buckets in original frame pixels."""

    SMALL = "small"    # max(width, height) < 16 px
    MEDIUM = "medium"  # 16 <= max(width, height) < 32 px
    LARGE = "large"    # max(width, height) >= 32 px


def classify_ball_size(bbox: BoundingBoxXYXY) -> BallSizeGroup:
    """Classify ground-truth ball size from max(width, height) in pixels."""
    max_dim = max(bbox.x2 - bbox.x1, bbox.y2 - bbox.y1)
    if max_dim < 16.0:
        return BallSizeGroup.SMALL
    if max_dim < 32.0:
        return BallSizeGroup.MEDIUM
    return BallSizeGroup.LARGE
