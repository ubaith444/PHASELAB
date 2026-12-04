"""Reproducible fine-tuning pipeline for single-class football ball detection (Phase 1.3.4)."""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from pydantic import BaseModel, Field


class BallTrainingConfig(BaseModel):
    """Configuration for fine-tuning a YOLO ball detector."""

    experiment_name: str = "ball_detector_ft_v1"
    base_weights: str = "yolo11n.pt"
    data_yaml_path: str
    epochs: int = Field(default=50, ge=1)
    imgsz: int = Field(default=640, gt=0)
    batch_size: int = Field(default=16, ge=1)
    device: str = "cpu"
    seed: int = 42
    project_dir: str = "models/ball_detection"


class BallTrainingResult(BaseModel):
    """Provenance and artifact summary for a completed training run."""

    experiment_name: str
    base_weights: str
    data_yaml_path: str
    best_weights_path: str
    epochs: int
    imgsz: int
    seed: int
    trained_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


def train_ball_detector(
    config: BallTrainingConfig,
    model_backend: Any | None = None,
) -> BallTrainingResult:
    """Fine-tune a YOLO model on the verified single-class football dataset."""
    data_yaml = Path(config.data_yaml_path)
    if not data_yaml.exists():
        raise FileNotFoundError(f"Dataset data.yaml not found: {data_yaml}")

    if model_backend is not None:
        model = model_backend
    else:
        from ultralytics import YOLO

        weights = Path(config.base_weights)
        if not weights.exists():
            raise FileNotFoundError(f"Base weights not found: {weights}")
        model = YOLO(str(weights))

    model.train(
        data=str(data_yaml),
        epochs=config.epochs,
        imgsz=config.imgsz,
        batch=config.batch_size,
        device=config.device,
        seed=config.seed,
        project=config.project_dir,
        name=config.experiment_name,
        exist_ok=True,
    )

    best_weights = Path(config.project_dir) / config.experiment_name / "weights" / "best.pt"
    return BallTrainingResult(
        experiment_name=config.experiment_name,
        base_weights=config.base_weights,
        data_yaml_path=str(data_yaml),
        best_weights_path=str(best_weights),
        epochs=config.epochs,
        imgsz=config.imgsz,
        seed=config.seed,
    )
