"""Phase 1.3.9: Atomic Parquet export for ball-detection observations."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any, Sequence

from phaselab.core.detection.ball.contracts import BallFrameObservation


def export_run_to_parquet(
    observations: Sequence[BallFrameObservation],
    output_path: Path,
    run_id: str,
    overwrite: bool = False,
) -> Path:
    """Atomically export observations for a run_id to Apache Parquet."""
    try:
        import pyarrow as pa  # type: ignore[import-untyped]
        import pyarrow.parquet as pq  # type: ignore[import-untyped]
    except ImportError as exc:
        raise RuntimeError("pyarrow is required for Parquet export.") from exc

    if output_path.exists() and not overwrite:
        raise FileExistsError(f"Refusing to overwrite existing Parquet artifact: {output_path}")

    ordered = sorted(observations, key=lambda o: o.frame_index)
    records: list[dict[str, Any]] = []
    for obs in ordered:
        bbox = obs.selected_bbox
        records.append(
            {
                "run_id": run_id,
                "video_id": obs.video_id,
                "frame_index": obs.frame_index,
                "pts": obs.pts,
                "timestamp_ms": round(obs.pts * 1000.0, 3),
                "image_width": obs.image_width,
                "image_height": obs.image_height,
                "status": obs.status.value,
                "bbox_x1": bbox.x1 if bbox else None,
                "bbox_y1": bbox.y1 if bbox else None,
                "bbox_x2": bbox.x2 if bbox else None,
                "bbox_y2": bbox.y2 if bbox else None,
                "center_x": bbox.centre_x if bbox else None,
                "center_y": bbox.centre_y if bbox else None,
                "confidence": obs.confidence,
                "model_name": obs.metadata.model_name,
                "model_version": obs.metadata.model_version,
                "inference_config_id": obs.metadata.configuration_id,
                "schema_version": obs.metadata.schema_version,
            }
        )

    table = pa.Table.from_pylist(records)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = output_path.with_suffix(".parquet.tmp")
    pq.write_table(table, tmp_path)
    os.replace(tmp_path, output_path)
    return output_path
