"""Versioned dataset manifest and JSONL registry schemas (M3)."""

from __future__ import annotations

import json
import re
from datetime import datetime, timezone
from enum import Enum
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, Field, field_validator

from phaselab.video.integrity import verify_sha256
from phaselab.video.registry import ApprovalStatus

_SEMVER_RE = re.compile(r"^\d+\.\d+\.\d+$")


class SplitType(str, Enum):
    """Dataset split assignment."""

    TRAIN = "TRAIN"
    VAL = "VAL"
    TEST = "TEST"
    UNASSIGNED = "UNASSIGNED"


class AnnotationStatus(str, Enum):
    """Annotation lifecycle state for a dataset entry."""

    UNANNOTATED = "UNANNOTATED"
    IN_PROGRESS = "IN_PROGRESS"
    ANNOTATED = "ANNOTATED"
    REVIEWED = "REVIEWED"
    APPROVED = "APPROVED"


class DatasetEntryRecord(BaseModel):
    """Single video entry in a versioned dataset registry (JSONL record)."""

    dataset_id: str = Field(min_length=1)
    dataset_version: str = Field(min_length=5)
    match_id: str = Field(min_length=1)
    video_id: str = Field(min_length=1)
    camera_id: str = Field(min_length=1)
    source_id: str = Field(min_length=1)
    filename: str = Field(min_length=1)
    format: Literal["mp4", "mov", "mkv", "avi"]
    codec: str = Field(min_length=1)
    width: int = Field(gt=0)
    height: int = Field(gt=0)
    fps: float = Field(gt=0.0)
    duration_sec: float = Field(ge=0.0)
    vfr_status: Literal["CFR", "VFR", "UNKNOWN"] = "UNKNOWN"
    sha256: str = Field(min_length=64, max_length=64)
    licensing_status: ApprovalStatus = ApprovalStatus.PENDING_REVIEW
    annotation_status: AnnotationStatus = AnnotationStatus.UNANNOTATED
    split: SplitType = SplitType.UNASSIGNED

    @field_validator("dataset_version")
    @classmethod
    def _validate_semver(cls, value: str) -> str:
        if not _SEMVER_RE.match(value):
            raise ValueError("dataset_version must follow MAJOR.MINOR.PATCH (e.g. 1.0.0).")
        return value

    @field_validator("sha256")
    @classmethod
    def _validate_sha256(cls, value: str) -> str:
        normalized = value.strip().lower()
        if len(normalized) != 64 or any(c not in "0123456789abcdef" for c in normalized):
            raise ValueError("sha256 must be a 64-character hexadecimal string.")
        return normalized


class DatasetManifest(BaseModel):
    """Versioned dataset manifest with change tracking and validation."""

    schema_version: str = "1.0.0"
    dataset_id: str = Field(min_length=1)
    dataset_version: str = Field(min_length=5)
    description: str = ""
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    changelog: list[str] = Field(default_factory=list)
    entries: list[DatasetEntryRecord] = Field(default_factory=list)

    @field_validator("dataset_version")
    @classmethod
    def _validate_semver(cls, value: str) -> str:
        if not _SEMVER_RE.match(value):
            raise ValueError("dataset_version must follow MAJOR.MINOR.PATCH (e.g. 1.0.0).")
        return value

    def add_entry(self, entry: DatasetEntryRecord) -> None:
        if entry.dataset_id != self.dataset_id:
            raise ValueError(
                f"Entry dataset_id '{entry.dataset_id}' does not match manifest '{self.dataset_id}'."
            )
        if entry.dataset_version != self.dataset_version:
            raise ValueError(
                f"Entry dataset_version '{entry.dataset_version}' does not match manifest '{self.dataset_version}'."
            )
        if any(e.video_id == entry.video_id for e in self.entries):
            raise ValueError(f"Duplicate video_id in manifest: {entry.video_id}")
        self.entries.append(entry)

    def validate_entries(self, root_dir: str | Path | None = None) -> list[str]:
        """Return a list of validation errors (empty list means valid)."""
        errors: list[str] = []
        seen_videos: set[str] = set()
        base = Path(root_dir) if root_dir is not None else None

        for idx, entry in enumerate(self.entries):
            if entry.video_id in seen_videos:
                errors.append(f"Row {idx}: duplicate video_id '{entry.video_id}'.")
            seen_videos.add(entry.video_id)

            if entry.licensing_status != ApprovalStatus.APPROVED:
                errors.append(
                    f"Row {idx} ({entry.video_id}): licensing_status is {entry.licensing_status.value}, expected APPROVED."
                )

            if base is not None:
                file_path = base / entry.filename
                if not file_path.is_file():
                    errors.append(f"Row {idx} ({entry.video_id}): missing file '{file_path}'.")
                elif not verify_sha256(file_path, entry.sha256):
                    errors.append(
                        f"Row {idx} ({entry.video_id}): SHA-256 checksum mismatch for '{file_path}'."
                    )
        return errors

    def save_json(self, path: str | Path, *, overwrite: bool = False) -> None:
        target = Path(path)
        if target.exists() and not overwrite:
            raise FileExistsError(
                f"Manifest already exists at {target}. Refusing to overwrite existing version."
            )
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(self.model_dump_json(indent=2), encoding="utf-8")

    @classmethod
    def load_json(cls, path: str | Path) -> DatasetManifest:
        return cls.model_validate_json(Path(path).read_text(encoding="utf-8"))

    def save_jsonl(self, path: str | Path, *, overwrite: bool = False) -> None:
        target = Path(path)
        if target.exists() and not overwrite:
            raise FileExistsError(
                f"Registry JSONL already exists at {target}. Refusing to overwrite existing version."
            )
        target.parent.mkdir(parents=True, exist_ok=True)
        lines = [entry.model_dump_json() for entry in self.entries]
        target.write_text("\n".join(lines) + ("\n" if lines else ""), encoding="utf-8")

    @classmethod
    def load_jsonl_entries(cls, path: str | Path) -> list[DatasetEntryRecord]:
        raw_lines = Path(path).read_text(encoding="utf-8").splitlines()
        return [
            DatasetEntryRecord.model_validate(json.loads(line))
            for line in raw_lines
            if line.strip()
        ]
