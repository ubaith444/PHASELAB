"""Quality assurance, validation, and independent review tools for Phase 1.3.1."""

from __future__ import annotations

from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

from pydantic import BaseModel, Field

from phaselab.datasets.ball_detection.schema import (
    BALL_CLASS_ID,
    BallBoxAnnotation,
    BallFrameAnnotation,
    FrameCategory,
    NormalizedYOLOBBox,
)


class BallDatasetValidationReport(BaseModel):
    """Validation and quality assurance report for the ball detection dataset."""

    dataset_version: str = "1.0.0"
    generated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    passed: bool
    total_frames: int
    positive_frames: int
    negative_frames: int
    ignore_frames: int
    total_boxes: int
    errors: list[str] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)
    distributions: dict[str, dict[str, int]] = Field(default_factory=dict)

    def to_markdown(self) -> str:
        """Render a concise Markdown quality report."""
        status = "PASSED" if self.passed else "FAILED"
        lines = [
            f"# Football Ball Detection Dataset Quality Report (v{self.dataset_version})",
            "",
            f"- **Status:** {status}",
            f"- **Total Frames:** {self.total_frames}",
            f"- **Positive Frames:** {self.positive_frames}",
            f"- **Negative Frames:** {self.negative_frames}",
            f"- **Ignore Frames:** {self.ignore_frames}",
            f"- **Total Bounding Boxes:** {self.total_boxes}",
            f"- **Errors:** {len(self.errors)}",
            f"- **Warnings:** {len(self.warnings)}",
        ]
        if self.errors:
            lines.extend(["", "## Errors", *[f"- {e}" for e in self.errors]])
        if self.warnings:
            lines.extend(["", "## Warnings", *[f"- {w}" for w in self.warnings]])
        return "\n".join(lines) + "\n"


def validate_ball_dataset(
    records: list[BallFrameAnnotation],
    check_files: bool = True,
    dataset_version: str = "1.0.0",
) -> BallDatasetValidationReport:
    """Validate image/annotation correspondence, YOLO boxes, classes, and duplicates."""
    errors: list[str] = []
    warnings: list[str] = []
    seen_frame_ids: set[str] = set()

    vis_counts: Counter[str] = Counter()
    occ_counts: Counter[str] = Counter()
    blur_counts: Counter[str] = Counter()
    scale_counts: Counter[str] = Counter()
    qual_counts: Counter[str] = Counter()

    pos_count = 0
    neg_count = 0
    ign_count = 0
    total_boxes = 0

    for rec in records:
        if rec.frame_id in seen_frame_ids:
            errors.append(f"Duplicate frame_id detected: '{rec.frame_id}'.")
        seen_frame_ids.add(rec.frame_id)

        if rec.category == FrameCategory.POSITIVE:
            pos_count += 1
        elif rec.category == FrameCategory.NEGATIVE:
            neg_count += 1
        else:
            ign_count += 1

        # Check duplicate/overlapping boxes within the same frame
        boxes = [ann.bbox for ann in rec.annotations]
        for i in range(len(boxes)):
            for j in range(i + 1, len(boxes)):
                if boxes[i].iou(boxes[j]) > 0.95:
                    errors.append(
                        f"Duplicate/nearly-identical bounding boxes in frame '{rec.frame_id}'."
                    )

        for ann in rec.annotations:
            total_boxes += 1
            if ann.bbox.class_id != BALL_CLASS_ID:
                errors.append(
                    f"Invalid class_id {ann.bbox.class_id} in frame '{rec.frame_id}'."
                )
            vis_counts[ann.visibility.value] += 1
            occ_counts[ann.occlusion.value] += 1
            blur_counts[ann.motion_blur.value] += 1
            scale_counts[ann.ball_scale.value] += 1
            qual_counts[ann.annotation_quality.value] += 1

        if rec.review_status == "disputed":
            warnings.append(f"Frame '{rec.frame_id}' has unresolved 'disputed' review_status.")

        if check_files:
            img_p = Path(rec.image_path)
            lbl_p = Path(rec.label_path)
            if not img_p.exists():
                errors.append(f"Missing image file for '{rec.frame_id}': {img_p}")
            if not lbl_p.exists():
                errors.append(f"Missing label file for '{rec.frame_id}': {lbl_p}")
            else:
                raw_lines = [
                    ln.strip()
                    for ln in lbl_p.read_text(encoding="utf-8").splitlines()
                    if ln.strip()
                ]
                if len(raw_lines) != len(rec.annotations):
                    errors.append(
                        f"Label line count mismatch for '{rec.frame_id}': "
                        f"file has {len(raw_lines)}, record has {len(rec.annotations)}."
                    )
                for ln in raw_lines:
                    try:
                        NormalizedYOLOBBox.from_yolo_line(ln)
                    except ValueError as exc:
                        errors.append(f"Invalid YOLO line in '{lbl_p}': {exc}")

    return BallDatasetValidationReport(
        dataset_version=dataset_version,
        passed=len(errors) == 0,
        total_frames=len(records),
        positive_frames=pos_count,
        negative_frames=neg_count,
        ignore_frames=ign_count,
        total_boxes=total_boxes,
        errors=errors,
        warnings=warnings,
        distributions={
            "visibility": dict(vis_counts),
            "occlusion": dict(occ_counts),
            "motion_blur": dict(blur_counts),
            "ball_scale": dict(scale_counts),
            "annotation_quality": dict(qual_counts),
        },
    )


class ReviewComparisonResult(BaseModel):
    """Result of comparing primary and independent reviewer annotations."""

    frame_id: str
    agreed: bool
    reason: str = ""
    min_iou: float | None = None


def compare_annotations_for_review(
    primary: BallFrameAnnotation,
    reviewer: BallFrameAnnotation,
    iou_threshold: float = 0.5,
) -> ReviewComparisonResult:
    """Compare primary and independent reviewer annotations for a frame."""
    if primary.frame_id != reviewer.frame_id:
        raise ValueError("Cannot compare annotations with different frame_ids.")

    if primary.category != reviewer.category:
        return ReviewComparisonResult(
            frame_id=primary.frame_id,
            agreed=False,
            reason=f"Category mismatch: primary={primary.category.value}, reviewer={reviewer.category.value}",
        )

    if len(primary.annotations) != len(reviewer.annotations):
        return ReviewComparisonResult(
            frame_id=primary.frame_id,
            agreed=False,
            reason=f"Box count mismatch: primary={len(primary.annotations)}, reviewer={len(reviewer.annotations)}",
        )

    if not primary.annotations:
        return ReviewComparisonResult(frame_id=primary.frame_id, agreed=True)

    ious = [
        max(p.bbox.iou(r.bbox) for r in reviewer.annotations)
        for p in primary.annotations
    ]
    min_iou = min(ious)
    if min_iou < iou_threshold:
        return ReviewComparisonResult(
            frame_id=primary.frame_id,
            agreed=False,
            reason=f"Box IoU {min_iou:.3f} below threshold {iou_threshold:.3f}.",
            min_iou=min_iou,
        )

    return ReviewComparisonResult(frame_id=primary.frame_id, agreed=True, min_iou=min_iou)


def resolve_disagreement(
    primary: BallFrameAnnotation,
    resolved_category: FrameCategory,
    resolved_annotations: list[BallBoxAnnotation],
    reviewer_id: str,
    notes: str = "",
) -> BallFrameAnnotation:
    """Produce a resolved annotation record after independent review."""
    return primary.model_copy(
        update={
            "category": resolved_category,
            "annotations": resolved_annotations,
            "reviewer_id": reviewer_id,
            "review_status": "resolved",
            "notes": notes or primary.notes,
        }
    )
