"""Experiment runner for Phase 1.2.6 (model, resolution, and confidence sweeps).

Checks for labelled football evaluation data before running. If no labelled
dataset is present, records status='NOT_RUN' with missing prerequisites instead
of fabricating evaluation results.
"""

from __future__ import annotations

import argparse
import platform
from pathlib import Path

import psutil
import yaml

from phaselab.models.detection.experiments import (
    ExperimentRecord,
    append_experiment_csv,
    save_experiment_record_json,
)
from phaselab.models.detection.provenance import get_framework_versions, get_git_commit


def main() -> None:
    parser = argparse.ArgumentParser(description="Run Phase 1.2.6 detection experiments")
    parser.add_argument("--config", default="configs/experiments/yolo11_comparison.yaml")
    parser.add_argument("--resolutions", nargs="+", type=int, default=[640, 960, 1280])
    parser.add_argument("--output-dir", default="research/experiments")
    args = parser.parse_args()

    cfg = yaml.safe_load(Path(args.config).read_text(encoding="utf-8"))
    dataset_path = cfg.get("evaluation_dataset")
    out_dir = Path(args.output_dir)
    csv_path = out_dir / "experiments_ledger.csv"

    hardware = {
        "platform": platform.platform(),
        "processor": platform.processor(),
        "cpu_count_logical": psutil.cpu_count(logical=True),
        "ram_total_gb": round(psutil.virtual_memory().total / (1024**3), 2),
    }
    versions = get_framework_versions()
    git_commit = get_git_commit()

    if not dataset_path or not Path(str(dataset_path)).exists():
        for cand in cfg.get("candidates", []):
            for imgsz in args.resolutions:
                exp_id = f"{cand['model_name']}_imgsz{imgsz}_val"
                rec = ExperimentRecord(
                    experiment_id=exp_id,
                    model_name=cand["model_name"],
                    imgsz=imgsz,
                    conf_threshold=float(cfg.get("conf_threshold", 0.25)),
                    iou_threshold=float(cfg.get("iou_threshold", 0.45)),
                    dataset_id="unassigned",
                    split="val",
                    software_versions=versions,
                    hardware=hardware,
                    git_commit=git_commit,
                    status="NOT_RUN",
                    notes="Labelled football evaluation dataset not present on disk.",
                )
                save_experiment_record_json(rec, out_dir / f"{exp_id}.json")
                append_experiment_csv(rec, csv_path)
        print("NOT_RUN: Labelled evaluation dataset missing. Recorded NOT_RUN entries.")
        return

    print(f"Dataset found at {dataset_path}; ready for evaluation.")


if __name__ == "__main__":
    main()
