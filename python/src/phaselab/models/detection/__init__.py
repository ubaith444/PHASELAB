"""Phase 1.2 Player Detection package."""

from phaselab.models.detection.config import DetectionSettings
from phaselab.models.detection.inference import DetectionTiming, PlayerDetector
from phaselab.models.detection.loader import LoadedModel, ModelLoader
from phaselab.models.detection.taxonomy import (
    ACTIVE_CLASS_IDS,
    EXCLUDED_COCO_CLASSES,
    DetectionClassId,
    DetectionClassName,
    VisibilityState,
    is_active_class,
    validate_detection_class,
)
from phaselab.models.detection.schemas import (
    BoundingBox,
    DetectionError,
    DetectionValidationError,
    FrameDetections,
    InferenceError,
    ModelLoadError,
    ModelProvenance,
    PlayerDetection,
)

__all__ = [
    "ACTIVE_CLASS_IDS",
    "BoundingBox",
    "DetectionClassId",
    "DetectionClassName",
    "EXCLUDED_COCO_CLASSES",
    "is_active_class",
    "validate_detection_class",
    "VisibilityState",
    "DetectionError",
    "DetectionSettings",
    "DetectionTiming",
    "DetectionValidationError",
    "FrameDetections",
    "InferenceError",
    "LoadedModel",
    "ModelLoadError",
    "ModelLoader",
    "ModelProvenance",
    "PlayerDetection",
    "PlayerDetector",
]
