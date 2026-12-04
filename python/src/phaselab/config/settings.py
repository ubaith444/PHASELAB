"""Typed Pydantic configuration models for PHASELAB."""

from __future__ import annotations

from pydantic import BaseModel, Field, SecretStr, field_validator

from phaselab.config.validators import (
    SUPPORTED_DEVICES,
    SUPPORTED_ENVIRONMENTS,
    SUPPORTED_LOG_FORMATS,
    SUPPORTED_LOG_LEVELS,
    SUPPORTED_PRECISIONS,
    validate_choice,
)
from phaselab.models.detection.config import DetectionSettings
from phaselab.video.preprocessing.config import PreprocessingSettings
from phaselab.video.sampling.config import SamplingSettings


class HardwareSettings(BaseModel):
    """Compute hardware configuration."""

    device: str = "cpu"
    workers: int = Field(default=4, ge=1)
    precision: str = "float32"
    max_memory_usage_percent: int = Field(default=80, ge=1, le=100)
    batch_size: int = Field(default=4, ge=1)

    @field_validator("device")
    @classmethod
    def _check_device(cls, value: str) -> str:
        return validate_choice(value.lower(), SUPPORTED_DEVICES, "hardware.device")

    @field_validator("precision")
    @classmethod
    def _check_precision(cls, value: str) -> str:
        return validate_choice(value.lower(), SUPPORTED_PRECISIONS, "hardware.precision")


class VideoSettings(BaseModel):
    """Video stream dimensions and decoding parameters."""

    target_fps: int = Field(ge=1)
    frame_width: int = Field(ge=1)
    frame_height: int = Field(ge=1)
    batch_size: int = Field(ge=1)


class IngestionSettings(BaseModel):
    """Video ingestion, validation, and immutable storage configuration."""

    allowed_formats: tuple[str, ...] = ("mp4", "mov", "mkv", "avi")
    max_file_size_bytes: int = Field(default=10 * 1024 * 1024 * 1024, gt=0)
    storage_dir: str = Field(default="datasets/raw/ingested", min_length=1)

    @field_validator("allowed_formats")
    @classmethod
    def _normalize_formats(cls, value: tuple[str, ...]) -> tuple[str, ...]:
        normalized = tuple(fmt.strip().lower().lstrip(".") for fmt in value if fmt.strip())
        if not normalized:
            raise ValueError("ingestion.allowed_formats must contain at least one format.")
        return normalized


class ProcessingSettings(BaseModel):
    """Frame processing pipeline parameters."""

    frame_skip: int = Field(default=1, ge=1)
    enable_parallel_processing: bool = False


class DatabaseSettings(BaseModel):
    """PostgreSQL connection configuration (secrets via environment only)."""

    host: str = Field(min_length=1)
    port: int = Field(default=5432, ge=1, le=65535)
    database: str = Field(min_length=1)
    user: str | None = None
    password: SecretStr | None = None


class LoggingSettings(BaseModel):
    """Structured logging configuration."""

    level: str = "INFO"
    format: str = "json"

    @field_validator("level")
    @classmethod
    def _check_level(cls, value: str) -> str:
        return validate_choice(value.upper(), SUPPORTED_LOG_LEVELS, "logging.level")

    @field_validator("format")
    @classmethod
    def _check_format(cls, value: str) -> str:
        return validate_choice(value.lower(), SUPPORTED_LOG_FORMATS, "logging.format")


class PhaselabConfig(BaseModel):
    """Root validated configuration for PHASELAB."""

    environment: str = "development"
    hardware: HardwareSettings
    video: VideoSettings
    ingestion: IngestionSettings = Field(default_factory=IngestionSettings)
    sampling: SamplingSettings = Field(default_factory=SamplingSettings)
    preprocessing: PreprocessingSettings = Field(default_factory=PreprocessingSettings)
    detection: DetectionSettings = Field(default_factory=DetectionSettings)
    processing: ProcessingSettings
    database: DatabaseSettings
    logging: LoggingSettings

    @field_validator("environment")
    @classmethod
    def _check_environment(cls, value: str) -> str:
        return validate_choice(value.lower(), SUPPORTED_ENVIRONMENTS, "environment")
