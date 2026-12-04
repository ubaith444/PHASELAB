"""CLI validator for Phase 1.3.1 ball annotations and match-level splits."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import yaml

from phaselab.datasets.ball_annotation_protocol import (
    MatchSplitConfig,
    run_annotation_quality_checks,
)


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate Phase 1.3.1 annotations and splits.")
    parser.add_argument(
        "--annotations-dir",
        type=Path,
        default=Path("datasets/ball_detection/annotations"),
    )
    parser.add_argument(
        "--splits-file",
        type=Path,
        default=Path("datasets/ball_detection/splits/match_splits.yaml"),
    )
    args = parser.parse_args()

    split_data = yaml.safe_load(args.splits_file.read_text(encoding="utf-8")) or {}
    split_cfg = MatchSplitConfig.model_validate(split_data)

    records: list[dict] = []
    if args.annotations_dir.exists():
        for jsonl_path in sorted(args.annotations_dir.glob("*.jsonl")):
            for line in jsonl_path.read_text(encoding="utf-8").splitlines():
                if line.strip():
                    records.append(json.loads(line))

    quality = run_annotation_quality_checks(records)
    output = {
        "splits_valid": True,
        "split_unit": split_cfg.split_unit,
        "train_matches": len(split_cfg.train),
        "val_matches": len(split_cfg.val),
        "test_matches": len(split_cfg.test),
        "quality": quality,
    }
    print(json.dumps(output, indent=2))
    return 0 if quality["passed"] and len(records) > 0 else 2


if __name__ == "__main__":
    raise SystemExit(main())
