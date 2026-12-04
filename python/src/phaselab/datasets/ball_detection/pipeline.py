"""Versioned dataset engineering, audit, and YOLO export pipeline (Phase 1.3.3)."""

from __future__ import annotations

from pathlib import Path

import yaml

from phaselab.datasets.ball_detection.qa import (
    BallDatasetValidationReport,
    validate_ball_dataset,
)
from phaselab.datasets.ball_detection.schema import (
    BALL_CLASS_ID,
    BALL_CLASS_NAME,
    BallFrameAnnotation,
)
from phaselab.datasets.ball_detection.splitter import (
    BallDatasetSplitManifest,
    create_match_separated_splits,
)


def save_annotations_jsonl(records: list[BallFrameAnnotation], path: Path) -> Path:
    """Persist BallFrameAnnotation records deterministically as JSONL."""
    path.parent.mkdir(parents=True, exist_ok=True)
    ordered = sorted(records, key=lambda r: (r.match_id, r.video_id, r.frame_index))
    lines = [r.model_dump_json() for r in ordered]
    path.write_text("\n".join(lines) + ("\n" if lines else ""), encoding="utf-8")
    return path


def load_annotations_jsonl(path: Path) -> list[BallFrameAnnotation]:
    """Load BallFrameAnnotation records from a JSONL file."""
    if not path.exists():
        raise FileNotFoundError(f"Annotations file not found: {path}")
    records: list[BallFrameAnnotation] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.strip():
            records.append(BallFrameAnnotation.model_validate_json(line))
    return records


def export_yolo_data_yaml(
    dataset_root: Path,
    output_path: Path,
    dataset_version: str = "1.0.0",
) -> Path:
    """Export YOLO-compatible data.yaml for the single-class football dataset."""
    payload = {
        "path": str(dataset_root.resolve()),
        "train": "splits/train.txt",
        "val": "splits/val.txt",
        "test": "splits/test.txt",
        "nc": 1,
        "names": {BALL_CLASS_ID: BALL_CLASS_NAME},
        "dataset_version": dataset_version,
    }
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(yaml.safe_dump(payload, sort_keys=False), encoding="utf-8")
    return output_path


def run_dataset_audit(
    records: list[BallFrameAnnotation],
    reports_dir: Path,
    splits_path: Path,
    dataset_version: str = "1.0.0",
    check_files: bool = True,
) -> tuple[BallDatasetValidationReport, BallDatasetSplitManifest]:
    """Run full dataset QA validation and match-separated split verification."""
    report = validate_ball_dataset(
        records=records,
        check_files=check_files,
        dataset_version=dataset_version,
    )
    split_manifest = create_match_separated_splits(
        records=records,
        output_path=splits_path,
        dataset_version=dataset_version,
    )

    reports_dir.mkdir(parents=True, exist_ok=True)
    (reports_dir / f"validation_v{dataset_version}.json").write_text(
        report.model_dump_json(indent=2), encoding="utf-8"
    )
    (reports_dir / f"validation_v{dataset_version}.md").write_text(
        report.to_markdown(), encoding="utf-8"
    )
    return report, split_manifest
