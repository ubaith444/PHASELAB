"""Phase 10.6 & 10.9: Research Experiment Registry & Partnership Tracking."""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from enum import Enum

from pydantic import BaseModel, Field


class ExperimentStatus(str, Enum):
    PROPOSED = "PROPOSED"
    RUNNING = "RUNNING"
    ACCEPTED = "ACCEPTED"
    REJECTED = "REJECTED"
    INCONCLUSIVE = "INCONCLUSIVE"


class ExperimentRecord(BaseModel):
    experiment_id: str
    hypothesis: str = Field(min_length=1)
    model_name: str
    model_version: str
    dataset_version: str
    config_hash: str
    metrics: dict[str, float] = Field(default_factory=dict)
    status: ExperimentStatus = ExperimentStatus.PROPOSED
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class ExperimentRegistry:
    def __init__(self) -> None:
        self._experiments: dict[str, ExperimentRecord] = {}

    def register(
        self,
        hypothesis: str,
        model_name: str,
        model_version: str,
        dataset_version: str,
        config_hash: str,
    ) -> ExperimentRecord:
        eid = f"exp_{uuid.uuid4().hex[:10]}"
        rec = ExperimentRecord(
            experiment_id=eid,
            hypothesis=hypothesis,
            model_name=model_name,
            model_version=model_version,
            dataset_version=dataset_version,
            config_hash=config_hash,
        )
        self._experiments[eid] = rec
        return rec

    def conclude(self, experiment_id: str, metrics: dict[str, float], status: ExperimentStatus) -> ExperimentRecord:
        rec = self._experiments[experiment_id]
        rec.metrics = metrics
        rec.status = status
        return rec
