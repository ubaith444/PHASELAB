"""Schemas for Phase 1.3.2 Pretrained Sports-Ball Detector Baseline."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from pydantic import BaseModel, Field


COCO_SPORTS_BALL_CLASS_ID = 32
COCO_SPORTS_BALL_CLASS_NAME = "sports ball"


class BallDetectionPrediction(BaseModel):
    """Single predicted football bounding box in absolute XYXY pixel coordinates."""

    x1: float = Field(ge=0.0)
    y1: float = Field(ge=0.0)
    x2: float = Field(gt=0.0)
    y2: float = Field(gt=0.0)
    confidence: float = Field(ge=0.0, le=1.0)
    class_id: int = Field(default=COCO_SPORTS_BALL_CLASS_ID)
    class_name: str = Field(default=COCO_SPORTS_BALL_CLASS_NAME)


class BallFramePrediction(BaseModel):
    """Frame-level ball detection output."""

    frame_id: str = Field(min_length=1)
    frame_index: int = Field(ge=0)
    width: int = Field(gt=0)
    height: int = Field(gt=0)
    latency_ms: float = Field(ge=0.0)
    detections: list[BallDetectionPrediction] = Field(default_factory=list)
    error: str | None = None


class BallSliceMetrics(BaseModel):
    """Detection evaluation metrics for a dataset slice."""

    slice_name: str
    num_frames: int
    num_gt_boxes: int
    num_pred_boxes: int
    true_positives: int
    false_positives: int
    false_negatives: int
    precision: float
    recall: float
    f1_score: float
    ap50: float
    ap50_95: float
    false_positives_per_frame: float
    miss_rate: float


class BallEvaluationReport(BaseModel):
    """Complete Phase 1.3.2 baseline evaluation report."""

    experiment_name: str = "ball_detection_baseline_yolo11n"
    dataset_version: str = "1.0.0"
    model_name: str = "yolo11n"
    model_weights: str = "yolo11n.pt"
    conf_threshold: float = 0.25
    evaluated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    hardware_info: dict[str, Any] = Field(default_factory=dict)
    mean_latency_ms: float
    fps: float
    overall: BallSliceMetrics
    slices: dict[str, BallSliceMetrics] = Field(default_factory=dict)

    def to_markdown(self) -> str:
        """Render a concise Markdown evaluation report."""
        o = self.overall
        lines = [
            f"# Phase 1.3.2 Ball Detection Baseline Report ({self.experiment_name})",
            "",
            f"- **Model:** `{self.model_name}` (`{self.model_weights}`)",
            f"- **Dataset Version:** `{self.dataset_version}`",
            f"- **Confidence Threshold:** {self.conf_threshold}",
            f"- **Mean Latency:** {self.mean_latency_ms:.2f} ms ({self.fps:.2f} FPS)",
            "",
            "## Overall Metrics",
            f"- **Precision:** {o.precision:.4f}",
            f"- **Recall:** {o.recall:.4f}",
            f"- **F1-score:** {o.f1_score:.4f}",
            f"- **AP50:** {o.ap50:.4f}",
            f"- **AP50-95:** {o.ap50_95:.4f}",
            f"- **FP / Frame:** {o.false_positives_per_frame:.4f}",
            f"- **Miss Rate:** {o.miss_rate:.4f}",
        ]
        if self.slices:
            lines.extend(["", "## Stratified Slices"])
            for name, s in self.slices.items():
                lines.append(
                    f"- **{name}** (frames={s.num_frames}, gt={s.num_gt_boxes}): "
                    f"P={s.precision:.4f}, R={s.recall:.4f}, F1={s.f1_score:.4f}, AP50={s.ap50:.4f}"
                )
        return "\n".join(lines) + "\n"
