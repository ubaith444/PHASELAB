"""Public exports for independent ball-detection contracts (Phase 1.3.3)."""

from phaselab.core.detection.ball.contracts.candidate import BallBoundingBox, BallCandidate
from phaselab.core.detection.ball.contracts.metadata import BallInferenceMetadata
from phaselab.core.detection.ball.contracts.observation import BallFrameObservation
from phaselab.core.detection.ball.contracts.status import BallObservationStatus

__all__ = [
    "BallBoundingBox",
    "BallCandidate",
    "BallFrameObservation",
    "BallInferenceMetadata",
    "BallObservationStatus",
]
