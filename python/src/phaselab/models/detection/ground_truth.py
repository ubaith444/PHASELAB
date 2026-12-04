"""Validated ground-truth annotation schemas and dataset loader for Phase 1.2.7."""

from __future__ import annotations

from pathlib import Path
from typing import Literal

from pydantic import BaseModel, Field, model_validator

from phaselab.models.detection.evaluation import CameraCondition, GroundTruthBox
from phaselab.models.detection.loader import compute_file_sha256
from phaselab.models.detection.schemas import BoundingBox
from phaselab.models.detection.taxonomy import (
    DetectionClassId,
    DetectionClassName,
    validate_detection_class,
)


class GroundTruthAnnotation(BaseModel):
    """Manually reviewed ground-truth annotation for a single person."""

    frame_index: int = Field(ge=0)
    frame_width: int = Field(gt=0)
    frame_height: int = Field(gt=0)
    class_id: int = Field(default=DetectionClassId.PERSON.value, ge=0)
    class_name: str = DetectionClassName.PERSON.value
    bbox: BoundingBox
    condition: CameraCondition | None = None
    match_id: str = Field(min_length=1)
    split: Literal["train", "val", "test"] = "val"
    is_manual_review: bool = True

    @model_validator(mode="after")
    def _validate_annotation(self) -> "GroundTruthAnnotation":
        if not self.is_manual_review:
            raise ValueError("Ground-truth annotations must be manually reviewed (never model predictions)")
        validate_detection_class(self.class_id, self.class_name)
        if self.bbox.x2 > float(self.frame_width) or self.bbox.y2 > float(self.frame_height):
            raise ValueError(
                f"Annotation bbox ({self.bbox.x1}, {self.bbox.y1}, {self.bbox.x2}, {self.bbox.y2}) "
                f"exceeds frame dimensions ({self.frame_width}x{self.frame_height})"
            )
        return self

    def to_gt_box(self) -> GroundTruthBox:
        """Convert to lightweight GroundTruthBox for metric computation."""
        return GroundTruthBox(
            frame_index=self.frame_index,
            bbox=self.bbox,
            condition=self.condition,
        )


class GroundTruthDataset(BaseModel):
    """Validated collection of ground-truth annotations with match-level split isolation."""

    dataset_id: str = Field(min_length=1)
    annotation_version: str = Field(default="1.0.0", min_length=1)
    annotations: list[GroundTruthAnnotation]
    dataset_sha256: str | None = None

    @model_validator(mode="after")
    def _validate_dataset_integrity(self) -> "GroundTruthDataset":
        seen_boxes: set[tuple[int, float, float, float, float]] = set()
        match_splits: dict[str, str] = {}

        for ann in self.annotations:
            key = (ann.frame_index, ann.bbox.x1, ann.bbox.y1, ann.bbox.x2, ann.bbox.y2)
            if key in seen_boxes:
                raise ValueError(f"Duplicate ground-truth annotation detected at {key}")
            seen_boxes.add(key)

            prev_split = match_splits.get(ann.match_id)
            if prev_split is not None and prev_split != ann.split:
                raise ValueError(
                    f"Data leakage: match_id '{ann.match_id}' appears in both '{prev_split}' and '{ann.split}'"
                )
            match_splits[ann.match_id] = ann.split
        return self


def load_ground_truth_json(path: Path) -> GroundTruthDataset:
    """Load and validate a GroundTruthDataset from JSON, recording its SHA-256."""
    dataset = GroundTruthDataset.model_validate_json(path.read_text(encoding="utf-8"))
    dataset.dataset_sha256 = compute_file_sha256(path)
    return dataset
