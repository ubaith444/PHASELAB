"""Match-level dataset split generator for football ball detection (Phase 1.3.1)."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

from pydantic import BaseModel, Field

from phaselab.datasets.ball_detection.schema import BallFrameAnnotation
from phaselab.datasets.evaluation import (
    SplitRatios,
    check_match_leakage,
    generate_match_splits,
)
from phaselab.datasets.manifest import SplitType


class BallDatasetSplitManifest(BaseModel):
    """Persisted match-separated split manifest."""

    dataset_version: str = "1.0.0"
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    ratios: dict[str, float]
    match_splits: dict[str, str]
    split_counts: dict[str, int]
    leakage_free: bool = True


def create_match_separated_splits(
    records: list[BallFrameAnnotation],
    ratios: SplitRatios | None = None,
    output_path: Path | None = None,
    dataset_version: str = "1.0.0",
) -> BallDatasetSplitManifest:
    """Split ball detection records strictly by match_id (default 70/15/15) and verify zero leakage."""
    split_ratios = ratios or SplitRatios(train=0.70, val=0.15, test=0.15)
    match_ids = sorted({rec.match_id for rec in records})
    if not match_ids:
        raise ValueError("Cannot generate splits from empty records.")

    from types import SimpleNamespace

    proxy_entries = [SimpleNamespace(match_id=mid, split=SplitType.UNASSIGNED) for mid in match_ids]
    assignments = generate_match_splits(entries=proxy_entries, ratios=split_ratios)

    # Verify zero match leakage across splits
    assigned_entries = [
        SimpleNamespace(match_id=rec.match_id, split=assignments[rec.match_id])
        for rec in records
    ]
    leakage_errors = check_match_leakage(entries=assigned_entries)
    if leakage_errors:
        raise ValueError(f"Match leakage detected: {leakage_errors}")

    counts = {"TRAIN": 0, "VAL": 0, "TEST": 0}
    for rec in records:
        counts[assignments[rec.match_id].value] += 1

    manifest = BallDatasetSplitManifest(
        dataset_version=dataset_version,
        ratios={
            "train": split_ratios.train,
            "val": split_ratios.val,
            "test": split_ratios.test,
        },
        match_splits={k: v.value for k, v in assignments.items()},
        split_counts=counts,
        leakage_free=True,
    )

    if output_path is not None:
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(manifest.model_dump_json(indent=2), encoding="utf-8")

    return manifest
