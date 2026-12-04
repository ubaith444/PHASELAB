"""Worker-scoped model loader with SHA-256 verification and load-time tracking."""

from __future__ import annotations

import hashlib
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from phaselab.models.detection.config import DetectionSettings
from phaselab.models.detection.schemas import ModelLoadError


@dataclass(frozen=True, slots=True)
class LoadedModel:
    """Container for an initialized detection model and its load metadata."""

    model: Any
    model_name: str
    weights_path: Path
    weight_sha256: str
    device: str
    load_time_ms: float


def compute_file_sha256(path: Path, chunk_size: int = 1024 * 1024) -> str:
    """Compute SHA-256 hex digest of a file."""
    digest = hashlib.sha256()
    with path.open("rb") as fh:
        while True:
            chunk = fh.read(chunk_size)
            if not chunk:
                break
            digest.update(chunk)
    return digest.hexdigest()


class ModelLoader:
    """Worker-scoped singleton cache for YOLO11 detection models."""

    _cache: dict[tuple[str, str, str], LoadedModel] = {}

    @classmethod
    def clear_cache(cls) -> None:
        """Clear cached models (primarily for unit tests)."""
        cls._cache.clear()

    @classmethod
    def get_model(cls, settings: DetectionSettings) -> LoadedModel:
        """Return a cached LoadedModel for this worker, initializing it once if needed."""
        weights_path = Path(settings.weights_path)
        cache_key = (settings.model_name, str(weights_path.resolve()), settings.device)

        if cache_key in cls._cache:
            return cls._cache[cache_key]

        if not weights_path.is_file():
            raise ModelLoadError(
                f"Model weights not found at '{weights_path}'.",
                details={"weights_path": str(weights_path), "model_name": settings.model_name},
            )

        actual_sha256 = compute_file_sha256(weights_path)
        if settings.expected_weight_sha256 and actual_sha256 != settings.expected_weight_sha256:
            raise ModelLoadError(
                "Model weights SHA-256 mismatch.",
                details={
                    "expected": settings.expected_weight_sha256,
                    "actual": actual_sha256,
                    "weights_path": str(weights_path),
                },
            )

        t0 = time.perf_counter()
        try:
            from ultralytics import YOLO

            model = YOLO(str(weights_path))
            model.to(settings.device)
        except Exception as exc:
            raise ModelLoadError(
                f"Failed to initialize {settings.model_name} on device '{settings.device}': {exc}",
                details={"model_name": settings.model_name, "device": settings.device},
            ) from exc
        load_time_ms = (time.perf_counter() - t0) * 1000.0

        loaded = LoadedModel(
            model=model,
            model_name=settings.model_name,
            weights_path=weights_path,
            weight_sha256=actual_sha256,
            device=settings.device,
            load_time_ms=load_time_ms,
        )
        cls._cache[cache_key] = loaded
        return loaded
