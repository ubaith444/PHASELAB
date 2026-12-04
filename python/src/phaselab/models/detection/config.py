"""Configuration settings for Phase 1.2 player detection."""

from __future__ import annotations

from pydantic import BaseModel, Field, field_validator

SUPPORTED_DETECTION_MODELS = ("yolo11n", "yolo11s", "yolo11m")


class DetectionSettings(BaseModel):
    """Typed configuration for YOLO11n-based person/player-candidate detection."""

    model_name: str = "yolo11n"
    weights_path: str = Field(default="models/pretrained/yolo11n.pt", min_length=1)
    expected_weight_sha256: str | None = None
    device: str = "cpu"
    imgsz: int = Field(default=640, ge=64, le=4096)
    conf_threshold: float = Field(default=0.25, ge=0.0, le=1.0)
    iou_threshold: float = Field(default=0.45, ge=0.0, le=1.0)
    batch_size: int = Field(default=1, ge=1)
    max_detections: int = Field(default=100, ge=1, le=1000)
    target_classes: tuple[int, ...] = (0,)  # COCO class 0 = person

    @field_validator("model_name")
    @classmethod
    def _validate_model_name(cls, value: str) -> str:
        normalized = value.strip().lower()
        if normalized not in SUPPORTED_DETECTION_MODELS:
            raise ValueError(
                f"Unsupported model_name '{value}'. Supported: {SUPPORTED_DETECTION_MODELS}"
            )
        return normalized

    @field_validator("device")
    @classmethod
    def _validate_device(cls, value: str) -> str:
        normalized = value.strip().lower()
        if not normalized:
            raise ValueError("detection.device must not be empty")
        return normalized

    @field_validator("target_classes")
    @classmethod
    def _validate_target_classes(cls, value: tuple[int, ...]) -> tuple[int, ...]:
        if not value:
            raise ValueError("detection.target_classes must contain at least one class ID")
        if any(cid < 0 for cid in value):
            raise ValueError("detection.target_classes must contain non-negative class IDs")
        return value
