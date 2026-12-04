"""Model, inference, and provenance metadata for ball-detection contracts."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field


class BallInferenceMetadata(BaseModel):
    """Required model, configuration, and schema provenance metadata."""

    model_config = ConfigDict(frozen=True)

    model_name: str = Field(min_length=1)
    model_version: str = Field(min_length=1)
    configuration_id: str = Field(min_length=1)
    schema_version: str = Field(default="1.3.3", min_length=1)
    coordinate_convention: str = Field(default="xyxy_abs_px", min_length=1)
