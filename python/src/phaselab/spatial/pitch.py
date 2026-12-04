"""2.1 Standard football pitch keypoints (105m x 68m) and annotation schema."""

from __future__ import annotations

from pydantic import BaseModel, Field


# Standard FIFA pitch dimensions in meters (origin at top-left corner: X in [0, 105], Y in [0, 68])
PITCH_LENGTH_M = 105.0
PITCH_WIDTH_M = 68.0

STANDARD_PITCH_KEYPOINTS_M: dict[str, tuple[float, float]] = {
    "tl_corner": (0.0, 0.0),
    "tr_corner": (105.0, 0.0),
    "bl_corner": (0.0, 68.0),
    "br_corner": (105.0, 68.0),
    "halfway_top": (52.5, 0.0),
    "halfway_center": (52.5, 34.0),
    "halfway_bottom": (52.5, 68.0),
    "left_pen_top": (0.0, 13.84),
    "left_pen_top_corner": (16.5, 13.84),
    "left_pen_bottom_corner": (16.5, 54.16),
    "left_pen_bottom": (0.0, 54.16),
    "left_pen_spot": (11.0, 34.0),
    "right_pen_top": (105.0, 13.84),
    "right_pen_top_corner": (88.5, 13.84),
    "right_pen_bottom_corner": (88.5, 54.16),
    "right_pen_bottom": (105.0, 54.16),
    "right_pen_spot": (94.0, 34.0),
}


class PitchKeypointAnnotation(BaseModel):
    """Annotated 2D image keypoint mapped to a standard pitch keypoint."""

    keypoint_name: str = Field(min_length=1)
    image_x: float = Field(ge=0.0)
    image_y: float = Field(ge=0.0)
    confidence: float = Field(default=1.0, ge=0.0, le=1.0)
    is_visible: bool = True
