"""Contracts, settings, and metrics for Phase 1.1.6 bounded producer-consumer pipeline."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field


class PipelineSettings(BaseModel):
    """Configuration for bounded producer-consumer video processing."""

    queue_capacity: int = Field(default=16, ge=1)
    put_timeout_sec: float = Field(default=5.0, gt=0.0)
    get_timeout_sec: float = Field(default=5.0, gt=0.0)


class PipelineMetrics(BaseModel):
    """Observability metrics for a bounded pipeline execution."""

    frames_decoded: int = 0
    frames_processed: int = 0
    processing_failures: int = 0
    queue_capacity: int
    current_queue_depth: int = 0
    peak_queue_depth: int = 0
    producer_fps: float = 0.0
    consumer_fps: float = 0.0
    duration_sec: float = 0.0
    peak_memory_bytes: int = 0


class PipelineError(Exception):
    """Base structured error for bounded pipeline failures."""

    def __init__(self, code: str, message: str, details: dict[str, Any] | None = None) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.details = details or {}


class PipelineCancelledError(PipelineError):
    """Raised when the pipeline is cancelled before completion."""

    def __init__(self, message: str = "Pipeline execution was cancelled.") -> None:
        super().__init__("PIPELINE_CANCELLED", message)
