"""Raw model candidate contracts for independent ball detection."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field, model_validator


class BallBoundingBox(BaseModel):
    """Absolute-pixel XYXY bounding box with consistent centre coordinates."""

    model_config = ConfigDict(frozen=True)

    x1: float = Field(ge=0.0)
    y1: float = Field(ge=0.0)
    x2: float = Field(gt=0.0)
    y2: float = Field(gt=0.0)
    centre_x: float = Field(ge=0.0)
    centre_y: float = Field(ge=0.0)

    @model_validator(mode="after")
    def _validate_geometry(self) -> BallBoundingBox:
        if self.x2 <= self.x1:
            raise ValueError("x2 must be strictly greater than x1.")
        if self.y2 <= self.y1:
            raise ValueError("y2 must be strictly greater than y1.")
        if not (self.x1 <= self.centre_x <= self.x2):
            raise ValueError("centre_x must lie within [x1, x2].")
        if not (self.y1 <= self.centre_y <= self.y2):
            raise ValueError("centre_y must lie within [y1, y2].")
        return self


class BallCandidate(BaseModel):
    """Single raw model candidate before frame-level acceptance."""

    model_config = ConfigDict(frozen=True)

    candidate_id: str = Field(min_length=1)
    bbox: BallBoundingBox
    confidence: float = Field(ge=0.0, le=1.0)
    class_label: str = Field(default="football", min_length=1)
