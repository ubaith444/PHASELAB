"""1.5.1 Dataset & Annotation Foundation: match-level splits and manifests."""

from __future__ import annotations

import json
from collections import defaultdict
from pathlib import Path

from pydantic import BaseModel, Field

from phaselab.core.team_classification.contracts import CropAnnotation, DatasetSplit


class DatasetManifest(BaseModel):
    """Reproducible manifest for team/role classification crop datasets."""

    dataset_id: str
    version: str
    total_crops: int = Field(ge=0)
    match_splits: dict[str, DatasetSplit] = Field(default_factory=dict)
    split_counts: dict[str, int] = Field(default_factory=dict)


def assign_match_splits(
    match_ids: list[str],
    train_ratio: float = 0.6,
    dev_ratio: float = 0.2,
) -> dict[str, DatasetSplit]:
    """Assign entire matches to train/dev/eval splits to prevent frame leakage."""
    unique_matches = sorted(set(match_ids))
    n = len(unique_matches)
    if n == 0:
        return {}
    if n == 1:
        return {unique_matches[0]: DatasetSplit.EVAL}
    if n == 2:
        return {
            unique_matches[0]: DatasetSplit.TRAIN,
            unique_matches[1]: DatasetSplit.EVAL,
        }

    n_train = max(1, int(round(n * train_ratio)))
    n_dev = max(1, int(round(n * dev_ratio)))
    if n_train + n_dev >= n:
        n_train = max(1, n - 2)
        n_dev = 1

    splits: dict[str, DatasetSplit] = {}
    for idx, mid in enumerate(unique_matches):
        if idx < n_train:
            splits[mid] = DatasetSplit.TRAIN
        elif idx < n_train + n_dev:
            splits[mid] = DatasetSplit.DEV
        else:
            splits[mid] = DatasetSplit.EVAL
    return splits


def validate_no_match_leakage(annotations: list[CropAnnotation]) -> None:
    """Raise ValueError if any match_id appears in more than one split."""
    match_to_splits: dict[str, set[DatasetSplit]] = defaultdict(set)
    for ann in annotations:
        match_to_splits[ann.match_id].add(ann.split)
    leaked = {m: s for m, s in match_to_splits.items() if len(s) > 1}
    if leaked:
        raise ValueError(f"Match-level split leakage detected: {leaked}")


def save_annotations_jsonl(annotations: list[CropAnnotation], path: Path) -> None:
    """Persist annotations to JSONL."""
    validate_no_match_leakage(annotations)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as f:
        for ann in annotations:
            f.write(ann.model_dump_json() + "\n")


def load_annotations_jsonl(path: Path) -> list[CropAnnotation]:
    """Load annotations from JSONL and validate match-level split integrity."""
    annotations: list[CropAnnotation] = []
    with path.open("r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                annotations.append(CropAnnotation.model_validate_json(line))
    validate_no_match_leakage(annotations)
    return annotations


def build_manifest(
    dataset_id: str,
    version: str,
    annotations: list[CropAnnotation],
) -> DatasetManifest:
    """Build a reproducible dataset manifest from validated annotations."""
    validate_no_match_leakage(annotations)
    match_splits = {ann.match_id: ann.split for ann in annotations}
    split_counts: dict[str, int] = defaultdict(int)
    for ann in annotations:
        split_counts[ann.split.value] += 1
    return DatasetManifest(
        dataset_id=dataset_id,
        version=version,
        total_crops=len(annotations),
        match_splits=match_splits,
        split_counts=dict(split_counts),
    )


def save_manifest(manifest: DatasetManifest, path: Path) -> None:
    """Save dataset manifest to JSON."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(manifest.model_dump(mode="json"), indent=2), encoding="utf-8")
