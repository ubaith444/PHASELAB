"""Controlled Ball Detection Experiment Suite Runner (Phase 1.3.3)."""

from __future__ import annotations

import csv
import hashlib
import json
from enum import Enum
from pathlib import Path
from typing import Any, Literal

import numpy as np
import yaml
from pydantic import BaseModel, Field

from phaselab.datasets.ball_detection.schema import BallFrameAnnotation
from phaselab.models.ball_detection.small_object_experiments import (
    SmallObjectExperimentConfig,
    run_small_object_experiment,
)
from phaselab.models.ball_detection.tiling import TileConfig


class ExperimentCategory(str, Enum):
    RESOLUTION = "resolution"
    INFERENCE_STRATEGY = "inference_strategy"
    TRAINING_STRATEGY = "training_strategy"
    ARCHITECTURE = "architecture"
    DETECTION_PARAMETERS = "detection_parameters"


class ExperimentSpec(BaseModel):
    """Single controlled experiment specification."""

    name: str = Field(min_length=1)
    category: ExperimentCategory
    architecture: str = "yolo11n"
    weights_path: str = "yolo11n.pt"
    resolution: int = Field(default=640, gt=0)
    inference_strategy: Literal[
        "full_frame", "fixed_tiling", "overlapping_tiling", "multi_scale"
    ] = "full_frame"
    tile_size: int = Field(default=640, gt=0)
    tile_overlap: float = Field(default=0.20, ge=0.0, lt=0.9)
    training_strategy: Literal[
        "pretrained", "fine_tuned", "augmented", "hard_negative"
    ] = "pretrained"
    conf_threshold: float = Field(default=0.25, ge=0.0, le=1.0)
    nms_iou_threshold: float = Field(default=0.45, ge=0.0, le=1.0)
    device: str = "cpu"

    def experiment_id(self) -> str:
        """Deterministic short SHA-256 ID for reproducibility."""
        canonical = self.model_dump_json()
        return hashlib.sha256(canonical.encode("utf-8")).hexdigest()[:12]


class ControlledExperimentSuiteConfig(BaseModel):
    """YAML-backed controlled experiment suite configuration."""

    suite_name: str = Field(min_length=1)
    dataset_version: str = "1.0.0"
    selection_split: Literal["VAL"] = "VAL"
    final_eval_split: Literal["TEST"] = "TEST"
    experiments: list[ExperimentSpec] = Field(min_length=1)


def load_experiment_suite_yaml(path: Path) -> ControlledExperimentSuiteConfig:
    """Load and validate a controlled experiment suite YAML file."""
    if not path.exists():
        raise FileNotFoundError(f"Experiment suite YAML not found: {path}")
    raw = yaml.safe_load(path.read_text(encoding="utf-8"))
    return ControlledExperimentSuiteConfig.model_validate(raw)


def run_controlled_experiment_suite(
    suite_config: ControlledExperimentSuiteConfig,
    val_frames: list[tuple[str, int, np.ndarray]],
    val_ground_truth: list[BallFrameAnnotation],
    output_dir: Path,
    test_frames: list[tuple[str, int, np.ndarray]] | None = None,
    test_ground_truth: list[BallFrameAnnotation] | None = None,
    model_backend: Any | None = None,
) -> dict[str, Any]:
    """Run controlled experiments on VAL, rank by F1/AP50, and optionally evaluate best on TEST."""
    results_dir = output_dir / "results"
    results_dir.mkdir(parents=True, exist_ok=True)

    rows: list[dict[str, Any]] = []
    for spec in suite_config.experiments:
        exp_id = spec.experiment_id()
        use_tiling = spec.inference_strategy in ("fixed_tiling", "overlapping_tiling")
        overlap = 0.0 if spec.inference_strategy == "fixed_tiling" else spec.tile_overlap

        so_cfg = SmallObjectExperimentConfig(
            experiment_name=f"{spec.name}_{exp_id}",
            imgsz=spec.resolution,
            conf_threshold=spec.conf_threshold,
            use_tiling=use_tiling,
            tile_config=TileConfig(
                tile_size=spec.tile_size,
                overlap=overlap,
                nms_iou_threshold=spec.nms_iou_threshold,
            ),
            weights_path=spec.weights_path,
            device=spec.device,
        )
        res = run_small_object_experiment(
            frames=val_frames,
            ground_truth=val_ground_truth,
            config=so_cfg,
            model_backend=model_backend,
            output_dir=results_dir,
        )
        o = res.report.overall
        small_recall = res.report.slices["small"].recall if "small" in res.report.slices else None
        rows.append(
            {
                "experiment_id": exp_id,
                "name": spec.name,
                "category": spec.category.value,
                "architecture": spec.architecture,
                "resolution": spec.resolution,
                "inference_strategy": spec.inference_strategy,
                "training_strategy": spec.training_strategy,
                "conf_threshold": spec.conf_threshold,
                "nms_iou_threshold": spec.nms_iou_threshold,
                "precision": o.precision,
                "recall": o.recall,
                "f1_score": o.f1_score,
                "ap50": o.ap50,
                "ap50_95": o.ap50_95,
                "small_ball_recall": small_recall,
                "fp_per_frame": o.false_positives_per_frame,
                "miss_rate": o.miss_rate,
                "latency_ms": res.report.mean_latency_ms,
                "fps": res.report.fps,
                "peak_memory_mb": res.peak_memory_mb,
            }
        )

    ranked = sorted(rows, key=lambda r: (r["f1_score"], r["ap50"]), reverse=True)
    best_row = ranked[0]

    # Write metrics.csv
    csv_path = results_dir / "metrics.csv"
    with csv_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(ranked[0].keys()))
        writer.writeheader()
        writer.writerows(ranked)

    # Optional independent TEST evaluation of best-ranked configuration
    test_result_summary: dict[str, Any] | None = None
    if test_frames is not None and test_ground_truth is not None:
        best_spec = next(s for s in suite_config.experiments if s.experiment_id() == best_row["experiment_id"])
        use_tiling = best_spec.inference_strategy in ("fixed_tiling", "overlapping_tiling")
        overlap = 0.0 if best_spec.inference_strategy == "fixed_tiling" else best_spec.tile_overlap
        test_res = run_small_object_experiment(
            frames=test_frames,
            ground_truth=test_ground_truth,
            config=SmallObjectExperimentConfig(
                experiment_name=f"{best_spec.name}_TEST",
                imgsz=best_spec.resolution,
                conf_threshold=best_spec.conf_threshold,
                use_tiling=use_tiling,
                tile_config=TileConfig(
                    tile_size=best_spec.tile_size,
                    overlap=overlap,
                    nms_iou_threshold=best_spec.nms_iou_threshold,
                ),
                weights_path=best_spec.weights_path,
                device=best_spec.device,
            ),
            model_backend=model_backend,
            output_dir=results_dir,
        )
        test_result_summary = test_res.report.overall.model_dump()

    summary = {
        "suite_name": suite_config.suite_name,
        "dataset_version": suite_config.dataset_version,
        "best_val_experiment": best_row,
        "ranked_val_results": ranked,
        "independent_test_result": test_result_summary,
    }
    (results_dir / "experiment_summary.json").write_text(
        json.dumps(summary, indent=2), encoding="utf-8"
    )

    md_lines = [
        f"# Controlled Ball Detection Comparison Report ({suite_config.suite_name})",
        "",
        f"- **Dataset Version:** `{suite_config.dataset_version}`",
        f"- **Best VAL Experiment:** `{best_row['name']}` (`{best_row['experiment_id']}`) — F1={best_row['f1_score']:.4f}, AP50={best_row['ap50']:.4f}",
        "",
        "## Ranked Validation Results",
        "| Rank | Name | Res | Strategy | F1 | AP50 | Latency (ms) |",
        "| --- | --- | --- | --- | --- | --- | --- |",
    ]
    for idx, r in enumerate(ranked, start=1):
        md_lines.append(
            f"| {idx} | {r['name']} | {r['resolution']} | {r['inference_strategy']} | "
            f"{r['f1_score']:.4f} | {r['ap50']:.4f} | {r['latency_ms']:.2f} |"
        )
    (results_dir / "comparison_report.md").write_text("\n".join(md_lines) + "\n", encoding="utf-8")

    return summary
