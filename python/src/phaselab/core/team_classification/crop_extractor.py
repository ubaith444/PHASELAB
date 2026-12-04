"""1.5.2 Player Crop Extraction: torso/jersey ROI extraction with full provenance."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from phaselab.core.team_classification.contracts import BoundingBox, CropProvenance


@dataclass(frozen=True)
class TorsoCropConfig:
    """Configuration for extracting the torso/jersey region from a player bbox."""

    y_start_frac: float = 0.20  # skip head
    y_end_frac: float = 0.60    # stop above shorts/legs
    x_margin_frac: float = 0.15  # trim left/right background margins


@dataclass
class ExtractedCrop:
    """Extracted torso image array paired with its full provenance."""

    image_rgb: np.ndarray
    provenance: CropProvenance


def compute_torso_bbox(
    source_bbox: BoundingBox,
    frame_width: int,
    frame_height: int,
    config: TorsoCropConfig | None = None,
) -> BoundingBox:
    """Compute clamped torso/jersey bounding box within frame bounds."""
    cfg = config or TorsoCropConfig()
    w = source_bbox.width
    h = source_bbox.height

    x1 = max(0.0, source_bbox.x1 + w * cfg.x_margin_frac)
    x2 = min(float(frame_width), source_bbox.x2 - w * cfg.x_margin_frac)
    y1 = max(0.0, source_bbox.y1 + h * cfg.y_start_frac)
    y2 = min(float(frame_height), source_bbox.y1 + h * cfg.y_end_frac)

    if x2 <= x1:
        x1 = max(0.0, source_bbox.x1)
        x2 = min(float(frame_width), source_bbox.x2)
    if y2 <= y1:
        y1 = max(0.0, source_bbox.y1)
        y2 = min(float(frame_height), source_bbox.y2)

    return BoundingBox(x1=x1, y1=y1, x2=x2, y2=y2)


def extract_torso_crop(
    frame_rgb: np.ndarray,
    match_id: str,
    video_id: str,
    frame_index: int,
    timestamp_ms: float,
    track_id: str,
    source_bbox: BoundingBox,
    crop_id: str | None = None,
    config: TorsoCropConfig | None = None,
) -> ExtractedCrop:
    """Extract a torso/jersey crop from an RGB frame with full provenance."""
    if frame_rgb.ndim != 3 or frame_rgb.shape[2] != 3:
        raise ValueError(f"Expected HxWx3 RGB frame, got shape {frame_rgb.shape}")

    fh, fw = frame_rgb.shape[:2]
    torso_bbox = compute_torso_bbox(source_bbox, fw, fh, config=config)

    ix1, iy1 = int(np.floor(torso_bbox.x1)), int(np.floor(torso_bbox.y1))
    ix2, iy2 = int(np.ceil(torso_bbox.x2)), int(np.ceil(torso_bbox.y2))
    ix2 = max(ix1 + 1, min(fw, ix2))
    iy2 = max(iy1 + 1, min(fh, iy2))

    crop_rgb = frame_rgb[iy1:iy2, ix1:ix2].copy()
    cid = crop_id or f"{match_id}_{video_id}_f{frame_index}_t{track_id}"

    provenance = CropProvenance(
        crop_id=cid,
        match_id=match_id,
        video_id=video_id,
        frame_index=frame_index,
        timestamp_ms=timestamp_ms,
        track_id=track_id,
        source_bbox=source_bbox,
        torso_bbox=torso_bbox,
    )
    return ExtractedCrop(image_rgb=crop_rgb, provenance=provenance)
