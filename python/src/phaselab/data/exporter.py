"""1.7.7 Export and Read-Back for Parquet, CSV, JSON, and Annotated MP4."""

from __future__ import annotations

import csv
import json
from pathlib import Path
from typing import Sequence, TypeVar

import cv2
import numpy as np
from pydantic import BaseModel

from phaselab.data.artifacts import ArtifactManager
from phaselab.data.contracts import ArtifactMetadataContract
from phaselab.data.parquet_store import read_contracts_parquet, write_contracts_parquet

T = TypeVar("T", bound=BaseModel)


def export_csv(records: Sequence[T], output_path: Path, overwrite: bool = False) -> Path:
    if output_path.exists() and not overwrite:
        raise FileExistsError(f"Refusing to overwrite existing CSV: {output_path}")
    if not records:
        raise ValueError("Cannot export empty records to CSV")
    output_path.parent.mkdir(parents=True, exist_ok=True)
    rows = [r.model_dump(mode="json") for r in records]
    fieldnames = list(rows[0].keys())
    with output_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)
    return output_path


def export_json_manifest(data: dict, output_path: Path, overwrite: bool = False) -> Path:
    if output_path.exists() and not overwrite:
        raise FileExistsError(f"Refusing to overwrite existing JSON: {output_path}")
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(data, indent=2, default=str), encoding="utf-8")
    return output_path


def export_annotated_mp4(
    frames_bgr: Sequence[np.ndarray],
    output_path: Path,
    fps: float = 25.0,
    overwrite: bool = False,
) -> Path:
    if output_path.exists() and not overwrite:
        raise FileExistsError(f"Refusing to overwrite existing MP4: {output_path}")
    if not frames_bgr:
        raise ValueError("Cannot export empty frames to MP4")
    output_path.parent.mkdir(parents=True, exist_ok=True)
    h, w = frames_bgr[0].shape[:2]
    fourcc = cv2.VideoWriter_fourcc(*"mp4v")
    writer = cv2.VideoWriter(str(output_path), fourcc, fps, (w, h))
    try:
        for frame in frames_bgr:
            writer.write(frame)
    finally:
        writer.release()
    return output_path


def export_and_verify_parquet(
    records: Sequence[T],
    model_cls: type[T],
    output_path: Path,
    job_id: str,
    artifact_type: str,
    manager: ArtifactManager | None = None,
) -> tuple[ArtifactMetadataContract, list[T]]:
    """Export to Parquet, register artifact with SHA-256, and verify via read-back."""
    mgr = manager or ArtifactManager()
    path, row_count = write_contracts_parquet(records, output_path, overwrite=False)
    artifact = mgr.register_artifact(
        job_id=job_id,
        artifact_type=artifact_type,
        fmt="parquet",
        storage_uri=str(path),
        row_count=row_count,
    )
    if not mgr.verify_artifact(artifact):
        raise ValueError("Checksum verification failed after Parquet export")
    read_back = read_contracts_parquet(path, model_cls)
    if len(read_back) != len(records):
        raise ValueError(f"Row count mismatch: wrote {len(records)}, read {len(read_back)}")
    return artifact, read_back
