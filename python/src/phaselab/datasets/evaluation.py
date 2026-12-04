"""Task-specific evaluation datasets, match-level splitting, and QC (M5)."""

from __future__ import annotations

import hashlib
from datetime import datetime, timezone
from pathlib import Path

from pydantic import BaseModel, Field, model_validator

from phaselab.datasets.annotations import TaskProtocol
from phaselab.datasets.manifest import DatasetEntryRecord, SplitType

TASK_DATASET_IDS: dict[TaskProtocol, str] = {
    TaskProtocol.PLAYER_DETECTION: "phaselab_eval_player_detection",
    TaskProtocol.BALL_DETECTION: "phaselab_eval_ball_detection",
    TaskProtocol.PLAYER_TRACKING: "phaselab_eval_player_tracking",
    TaskProtocol.TEAM_CLASSIFICATION: "phaselab_eval_team_classification",
}


class SplitRatios(BaseModel):
    """Train/validation/test split ratios."""

    train: float = Field(gt=0.0, lt=1.0)
    val: float = Field(ge=0.0, lt=1.0)
    test: float = Field(gt=0.0, lt=1.0)

    @model_validator(mode="after")
    def _validate_sum(self) -> SplitRatios:
        total = round(self.train + self.val + self.test, 6)
        if abs(total - 1.0) > 1e-4:
            raise ValueError(f"Split ratios must sum to 1.0, got {total}.")
        return self


def generate_match_splits(
    entries: list[DatasetEntryRecord],
    ratios: SplitRatios | None = None,
    seed: int = 42,
    locked_test_matches: set[str] | None = None,
) -> dict[str, SplitType]:
    """Deterministically assign every match_id to a single split (no frame-level splitting)."""
    cfg = ratios or SplitRatios(train=0.7, val=0.15, test=0.15)
    locked = locked_test_matches or set()
    match_ids = sorted({e.match_id for e in entries})

    assignments: dict[str, SplitType] = {}
    remaining: list[str] = []
    for mid in match_ids:
        if mid in locked:
            assignments[mid] = SplitType.TEST
        else:
            remaining.append(mid)

    def _score(mid: str) -> str:
        return hashlib.sha256(f"{seed}:{mid}".encode("utf-8")).hexdigest()

    remaining.sort(key=_score)
    n_total = len(match_ids)
    n_test_target = max(len(locked), round(n_total * cfg.test)) if n_total >= 3 else len(locked)
    n_test_needed = max(0, n_test_target - len(locked))

    test_extra = remaining[:n_test_needed]
    rest = remaining[n_test_needed:]
    for mid in test_extra:
        assignments[mid] = SplitType.TEST

    if rest:
        val_denom = cfg.train + cfg.val
        n_val = round(len(rest) * (cfg.val / val_denom)) if val_denom > 0 else 0
        for mid in rest[:n_val]:
            assignments[mid] = SplitType.VAL
        for mid in rest[n_val:]:
            assignments[mid] = SplitType.TRAIN

    return assignments


def check_match_leakage(entries: list[DatasetEntryRecord]) -> list[str]:
    """Detect any match_id appearing in more than one assigned split."""
    match_splits: dict[str, set[SplitType]] = {}
    for entry in entries:
        if entry.split == SplitType.UNASSIGNED:
            continue
        match_splits.setdefault(entry.match_id, set()).add(entry.split)

    errors: list[str] = []
    for mid, splits in sorted(match_splits.items()):
        if len(splits) > 1:
            names = ", ".join(sorted(s.value for s in splits))
            errors.append(f"Match leakage detected for '{mid}': appears in splits [{names}].")
    return errors


class EvaluationEntryRecord(BaseModel):
    """Single entry in a task-specific evaluation manifest."""

    dataset_id: str = Field(min_length=1)
    dataset_version: str = Field(min_length=5)
    task_type: TaskProtocol
    split: SplitType
    match_id: str = Field(min_length=1)
    video_id: str = Field(min_length=1)
    camera_id: str = Field(min_length=1)
    source_video_sha256: str = Field(min_length=64, max_length=64)
    annotation_version: str = Field(min_length=1)
    annotation_sha256: str = Field(min_length=64, max_length=64)
    schema_version: str = "1.0.0"
    included: bool = True
    exclusion_reason: str | None = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class EvaluationQCReport(BaseModel):
    """Structured quality-control report for an evaluation dataset manifest."""

    dataset_id: str
    dataset_version: str
    task_type: TaskProtocol
    total_entries: int
    included_entries: int
    errors: list[str] = Field(default_factory=list)

    @property
    def passed(self) -> bool:
        return len(self.errors) == 0


class EvaluationDatasetManifest(BaseModel):
    """Immutable, versioned task-specific evaluation dataset manifest."""

    schema_version: str = "1.0.0"
    dataset_id: str = Field(min_length=1)
    dataset_version: str = Field(min_length=5)
    task_type: TaskProtocol
    locked_test_matches: list[str] = Field(default_factory=list)
    entries: list[EvaluationEntryRecord] = Field(default_factory=list)
    audit_log: list[str] = Field(default_factory=list)
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    def validate_qc(self) -> EvaluationQCReport:
        errors: list[str] = []
        seen_videos: set[str] = set()
        match_splits: dict[str, set[SplitType]] = {}
        ann_versions: set[str] = set()

        for idx, entry in enumerate(self.entries):
            if entry.video_id in seen_videos:
                errors.append(f"Row {idx}: duplicate video_id '{entry.video_id}'.")
            seen_videos.add(entry.video_id)
            ann_versions.add(entry.annotation_version)
            if entry.split != SplitType.UNASSIGNED:
                match_splits.setdefault(entry.match_id, set()).add(entry.split)

        for mid, splits in sorted(match_splits.items()):
            if len(splits) > 1:
                names = ", ".join(sorted(s.value for s in splits))
                errors.append(f"Match leakage for '{mid}': splits [{names}].")

        if len(ann_versions) > 1:
            errors.append(f"Inconsistent annotation versions: {sorted(ann_versions)}.")

        return EvaluationQCReport(
            dataset_id=self.dataset_id,
            dataset_version=self.dataset_version,
            task_type=self.task_type,
            total_entries=len(self.entries),
            included_entries=sum(1 for e in self.entries if e.included),
            errors=errors,
        )

    def save_json(self, path: str | Path, *, overwrite: bool = False) -> None:
        target = Path(path)
        if target.exists() and not overwrite:
            raise FileExistsError(
                f"Evaluation manifest already exists at {target}. Refusing to overwrite."
            )
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(self.model_dump_json(indent=2), encoding="utf-8")

    @classmethod
    def load_json(cls, path: str | Path) -> EvaluationDatasetManifest:
        return cls.model_validate_json(Path(path).read_text(encoding="utf-8"))
