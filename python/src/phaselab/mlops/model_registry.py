"""Phase 10.2 & 10.10: Controlled Model Registry, Approval Gate, and Rollback."""

from __future__ import annotations

from datetime import datetime, timezone
from enum import Enum

from pydantic import BaseModel, Field


class ModelStage(str, Enum):
    EXPERIMENTAL = "EXPERIMENTAL"
    STAGING = "STAGING"
    SHADOW = "SHADOW"
    PRODUCTION = "PRODUCTION"
    ARCHIVED = "ARCHIVED"


class ModelVersionEntry(BaseModel):
    model_name: str
    version: str
    weights_sha256: str
    dataset_version: str
    stage: ModelStage = ModelStage.EXPERIMENTAL
    approved_by: str | None = None
    promoted_at: datetime | None = None


class ControlledModelRegistry:
    """Enforces approval before production promotion and supports deterministic rollback."""

    def __init__(self) -> None:
        self._versions: dict[tuple[str, str], ModelVersionEntry] = {}
        self._prod_history: dict[str, list[str]] = {}

    def register_model(self, model_name: str, version: str, weights_sha256: str, dataset_version: str) -> ModelVersionEntry:
        entry = ModelVersionEntry(
            model_name=model_name,
            version=version,
            weights_sha256=weights_sha256,
            dataset_version=dataset_version,
        )
        self._versions[(model_name, version)] = entry
        return entry

    def approve_and_promote(self, model_name: str, version: str, approver_id: str, eval_passed: bool) -> ModelVersionEntry:
        if not eval_passed:
            raise ValueError("Cannot promote model without passing automated evaluation")
        if not approver_id:
            raise ValueError("Approver ID required for production promotion")
        entry = self._versions[(model_name, version)]

        # Archive current production version
        history = self._prod_history.setdefault(model_name, [])
        if history:
            prev_ver = history[-1]
            self._versions[(model_name, prev_ver)].stage = ModelStage.ARCHIVED

        entry.stage = ModelStage.PRODUCTION
        entry.approved_by = approver_id
        entry.promoted_at = datetime.now(timezone.utc)
        history.append(version)
        return entry

    def rollback_production(self, model_name: str) -> ModelVersionEntry:
        history = self._prod_history.get(model_name, [])
        if len(history) < 2:
            raise ValueError(f"No previous production version to roll back to for {model_name}")
        current_ver = history.pop()
        self._versions[(model_name, current_ver)].stage = ModelStage.ARCHIVED
        prev_ver = history[-1]
        prev_entry = self._versions[(model_name, prev_ver)]
        prev_entry.stage = ModelStage.PRODUCTION
        return prev_entry
