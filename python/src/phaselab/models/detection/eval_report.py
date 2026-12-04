"""Machine-readable (JSON) and human-readable (Markdown) evaluation reports for Phase 1.2.7."""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Literal

from pydantic import BaseModel, Field

from phaselab.models.detection.evaluation import (
    DetectionMetrics,
    evaluate_by_condition,
    evaluate_detections,
)
from phaselab.models.detection.ground_truth import GroundTruthDataset
from phaselab.models.detection.schemas import PlayerDetection


class EvaluationReport(BaseModel):
    """Reproducible ground-truth evaluation report."""

    dataset_id: str
    annotation_version: str
    dataset_sha256: str | None = None
    model_name: str
    weight_sha256: str | None = None
    split: Literal["train", "val", "test"]
    frame_count: int = Field(ge=0)
    iou_threshold: float = Field(ge=0.0, le=1.0)
    conf_threshold: float = Field(ge=0.0, le=1.0)
    overall_metrics: DetectionMetrics
    metrics_by_condition: dict[str, DetectionMetrics] = Field(default_factory=dict)
    limitations: list[str] = Field(default_factory=list)
    timestamp_utc: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


def generate_evaluation_report(
    *,
    dataset: GroundTruthDataset,
    predictions: list[PlayerDetection],
    split: Literal["train", "val", "test"],
    model_name: str,
    weight_sha256: str | None,
    iou_threshold: float = 0.50,
    conf_threshold: float = 0.25,
) -> EvaluationReport:
    """Run deterministic evaluation on a dataset split and build an EvaluationReport."""
    split_anns = [a for a in dataset.annotations if a.split == split]
    gt_boxes = [a.to_gt_box() for a in split_anns]
    filtered_preds = [p for p in predictions if p.confidence >= conf_threshold]

    overall = evaluate_detections(filtered_preds, gt_boxes)
    by_cond = evaluate_by_condition(filtered_preds, gt_boxes)
    frame_count = len({a.frame_index for a in split_anns} | {p.frame_index for p in filtered_preds})

    limitations: list[str] = []
    if not gt_boxes:
        limitations.append(f"No ground-truth annotations found for split '{split}'.")
    if not any(g.area < 32.0 * 32.0 for g in gt_boxes):
        limitations.append("No small-player (<32x32 px) annotations; ap_small is 0.0.")

    return EvaluationReport(
        dataset_id=dataset.dataset_id,
        annotation_version=dataset.annotation_version,
        dataset_sha256=dataset.dataset_sha256,
        model_name=model_name,
        weight_sha256=weight_sha256,
        split=split,
        frame_count=frame_count,
        iou_threshold=iou_threshold,
        conf_threshold=conf_threshold,
        overall_metrics=overall,
        metrics_by_condition=by_cond,
        limitations=limitations,
    )


def save_evaluation_report_json(report: EvaluationReport, path: Path) -> None:
    """Save EvaluationReport as formatted JSON."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(report.model_dump_json(indent=2), encoding="utf-8")


def save_evaluation_report_markdown(report: EvaluationReport, path: Path) -> None:
    """Save EvaluationReport as a readable Markdown summary."""
    path.parent.mkdir(parents=True, exist_ok=True)
    m = report.overall_metrics
    lines = [
        f"# Evaluation Report — {report.model_name} ({report.split})",
        "",
        f"- **Dataset**: `{report.dataset_id}` (v{report.annotation_version}, sha256={report.dataset_sha256})",
        f"- **Model**: `{report.model_name}` (sha256={report.weight_sha256})",
        f"- **Frames**: {report.frame_count} | **IoU**: {report.iou_threshold} | **Conf**: {report.conf_threshold}",
        f"- **Precision**: {m.precision:.4f} | **Recall**: {m.recall:.4f} | **F1**: {m.f1_score:.4f}",
        f"- **mAP@0.50**: {m.map50:.4f} | **mAP@0.50:0.95**: {m.map50_95:.4f} | **AP_small**: {m.ap_small:.4f}",
        f"- **TP / FP / FN**: {m.true_positives} / {m.false_positives} / {m.false_negatives}",
    ]
    if report.limitations:
        lines.append("")
        lines.append("## Limitations")
        lines.extend(f"- {lim}" for lim in report.limitations)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
