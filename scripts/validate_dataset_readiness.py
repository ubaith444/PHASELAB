"""CLI entry point for Phase 1.3.0 dataset readiness validation."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from phaselab.datasets.readiness import validate_dataset_readiness, write_manifests


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate Phase 1.3.0 dataset readiness.")
    parser.add_argument(
        "--datasets-root",
        type=Path,
        default=Path("datasets"),
        help="Root datasets directory to scan recursively.",
    )
    parser.add_argument(
        "--videos-manifest",
        type=Path,
        default=Path("datasets/ball_detection/manifests/videos.jsonl"),
        help="Output path for videos.jsonl.",
    )
    parser.add_argument(
        "--versions-manifest",
        type=Path,
        default=Path("datasets/ball_detection/manifests/dataset_versions.json"),
        help="Output path for dataset_versions.json.",
    )
    args = parser.parse_args()

    repo_root = Path.cwd()
    result = validate_dataset_readiness(args.datasets_root, repo_root=repo_root)
    write_manifests(result, args.videos_manifest, args.versions_manifest)

    summary = {k: v for k, v in result.items() if k != "records"}
    print(json.dumps(summary, indent=2))
    return 0 if result["status"] == "READY" else 2


if __name__ == "__main__":
    raise SystemExit(main())
