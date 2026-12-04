"""Final frame-level ball observation contract."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field, model_validator

from phaselab.core.detection.ball.contracts.candidate import BallBoundingBox, BallCandidate
from phaselab.core.detection.ball.contracts.metadata import BallInferenceMetadata
from phaselab.core.detection.ball.contracts.status import BallObservationStatus


class BallFrameObservation(BaseModel):
    """One final ball observation per evaluated frame per inference run."""

    model_config = ConfigDict(frozen=True)

    video_id: str = Field(min_length=1)
    frame_index: int = Field(ge=0)
    pts: float = Field(ge=0.0)
    image_width: int = Field(gt=0)
    image_height: int = Field(gt=0)
    status: BallObservationStatus
    selected_bbox: BallBoundingBox | None = None
    confidence: float | None = Field(default=None, ge=0.0, le=1.0)
    candidates: tuple[BallCandidate, ...] = Field(default_factory=tuple)
    reason: str | None = None
    metadata: BallInferenceMetadata

    @model_validator(mode="after")
    def _validate_observation_rules(self) -> BallFrameObservation:
        for cand in self.candidates:
            if cand.bbox.x2 > self.image_width or cand.bbox.y2 > self.image_height:
                raise ValueError("Candidate bbox exceeds image_width/image_height bounds.")

        if self.selected_bbox is not None:
            if (
                self.selected_bbox.x2 > self.image_width
                or self.selected_bbox.y2 > self.image_height
            ):
                raise ValueError("selected_bbox exceeds image_width/image_height bounds.")

        if self.status == BallObservationStatus.DETECTED:
            if self.selected_bbox is None or self.confidence is None:
                raise ValueError("DETECTED requires both selected_bbox and confidence.")
        elif self.status == BallObservationStatus.UNCERTAIN:
            if len(self.candidates) == 0:
                raise ValueError("UNCERTAIN requires at least one raw candidate.")
            if self.selected_bbox is not None:
                raise ValueError("UNCERTAIN must not set selected_bbox.")
            if not self.reason:
                raise ValueError("UNCERTAIN requires a traceable reason.")
        elif self.status == BallObservationStatus.NOT_DETECTED:
            if self.selected_bbox is not None or self.confidence is not None:
                raise ValueError("NOT_DETECTED must have null selected_bbox and confidence.")
        elif self.status == BallObservationStatus.INVALID_FRAME:
            if self.selected_bbox is not None or self.confidence is not None:
                raise ValueError("INVALID_FRAME must have null selected_bbox and confidence.")
            if len(self.candidates) > 0:
                raise ValueError("INVALID_FRAME must have no raw candidates.")
            if not self.reason:
                raise ValueError("INVALID_FRAME requires a processing-failure reason.")

        return self
