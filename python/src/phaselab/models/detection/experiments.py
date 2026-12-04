"""Structured experiment tracking and JSON/CSV serialization for Phase 1.2.6."""

from __future__ import annotations

import csv
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Literal

from pydantic import BaseModel, Field

from phaselab.models.detection.evaluation import DetectionMetrics


class ExperimentConfig(BaseModel):
    """Controlled experiment configuration."""

    experiment_id: str = Field(min_length=1)
    model_name: str = Field(min_length=1)
    imgsz: int = Field(ge=64, le=4096)
    conf_threshold: float = Field(ge=0.0, le=1.0)
    iou_threshold: float = Field(ge=0.0, le=1.0)
    dataset_id: str = Field(min_length=1)
    split: Literal["train", "val", "test"] = "val"
    match_ids: list[str] = Field(default_factory=list)


class ExperimentRecord(BaseModel):
    """Reproducible experiment record with provenance, metrics, and benchmarks."""

    experiment_id: str
    model_name: str
    weight_sha256: str | None = None
    imgsz: int = Field(ge=64)
    conf_threshold: float = Field(ge=0.0, le=1.0)
    iou_threshold: float = Field(ge=0.0, le=1.0)
    dataset_id: str
    split: Literal["train", "val", "test"]
    software_versions: dict[str, str] = Field(default_factory=dict)
    hardware: dict[str, Any] = Field(default_factory=dict)
    git_commit: str | None = None
    metrics: DetectionMetrics | None = None
    metrics_by_condition: dict[str, DetectionMetrics] = Field(default_factory=dict)
    benchmark: dict[str, Any] = Field(default_factory=dict)
    status: Literal["NOT_RUN", "COMPLETED", "FAILED"] = "NOT_RUN"
    notes: str | None = None
    timestamp_utc: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


def save_experiment_record_json(record: ExperimentRecord, path: Path) -> None:
    """Persist an ExperimentRecord as formatted JSON."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(record.model_dump_json(indent=2), encoding="utf-8")


def append_experiment_csv(record: ExperimentRecord, path: Path) -> None:
    """Append a summary row for an ExperimentRecord to a CSV ledger."""
    path.parent.mkdir(parents=True, exist_ok=True)
    file_exists = path.is_file()
    fieldnames = [
        "experiment_id",
        "status",
        "model_name",
        "imgsz",
        "conf_threshold",
        "iou_threshold",
        "dataset_id",
        "split",
        "precision",
        "recall",
        "f1_score",
        "map50",
        "map50_95",
        "ap_small",
        "timestamp_utc",
    ]
    row = {
        "experiment_id": record.experiment_id,
        "status": record.status,
        "model_name": record.model_name,
        "imgsz": record.imgsz,
        "conf_threshold": record.conf_threshold,
        "iou_threshold": record.iou_threshold,
        "dataset_id": record.dataset_id,
        "split": record.split,
        "precision": record.metrics.precision if record.metrics else "",
        "recall": record.metrics.recall if record.metrics else "",
        "f1_score": record.metrics.f1_score if record.metrics else "",
        "map50": record.metrics.map50 if record.metrics else "",
        "map50_95": record.metrics.map50_95 if record.metrics else "",
        "ap_small": record.metrics.ap_small if record.metrics else "",
        "timestamp_utc": record.timestamp_utc.isoformat(),
    }
    with path.open("a", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=fieldnames)
        if not file_exists:
            writer.writeheader()
        writer.writerow(row)
