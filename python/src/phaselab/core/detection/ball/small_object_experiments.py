"""Phase 1.3.5: Small-object ball detection experiment strategies."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from phaselab.core.detection.ball.contracts import (
    BallBoundingBox,
    BallCandidate,
    BallFrameObservation,
)
from phaselab.core.detection.ball.pipeline import (
    BallDetectorBackend,
    BallInferencePipeline,
    BallPipelineConfig,
    FrameInput,
    compute_letterbox_params,
    restore_bbox_coordinates,
)


@dataclass(frozen=True)
class TileSpec:
    """Single overlapping tile region in original frame pixel coordinates."""

    x_offset: int
    y_offset: int
    width: int
    height: int


def generate_overlapping_tiles(
    image_width: int,
    image_height: int,
    tile_size: int = 640,
    overlap: float = 0.2,
) -> list[TileSpec]:
    """Generate overlapping tiles covering the full image."""
    if image_width <= 0 or image_height <= 0 or tile_size <= 0:
        raise ValueError("image_width, image_height, and tile_size must be positive.")
    if not (0.0 <= overlap < 1.0):
        raise ValueError("overlap must be in [0.0, 1.0).")

    stride = max(1, int(tile_size * (1.0 - overlap)))
    xs = list(range(0, max(1, image_width - tile_size + 1), stride))
    if not xs or xs[-1] + tile_size < image_width:
        xs.append(max(0, image_width - tile_size))

    ys = list(range(0, max(1, image_height - tile_size + 1), stride))
    if not ys or ys[-1] + tile_size < image_height:
        ys.append(max(0, image_height - tile_size))

    tiles: list[TileSpec] = []
    for y in ys:
        for x in xs:
            w = min(tile_size, image_width - x)
            h = min(tile_size, image_height - y)
            tiles.append(TileSpec(x_offset=x, y_offset=y, width=w, height=h))
    return tiles


def compute_iou(a: BallBoundingBox, b: BallBoundingBox) -> float:
    """Compute Intersection-over-Union between two BallBoundingBox instances."""
    ix1 = max(a.x1, b.x1)
    iy1 = max(a.y1, b.y1)
    ix2 = min(a.x2, b.x2)
    iy2 = min(a.y2, b.y2)
    if ix2 <= ix1 or iy2 <= iy1:
        return 0.0
    inter = (ix2 - ix1) * (iy2 - iy1)
    area_a = (a.x2 - a.x1) * (a.y2 - a.y1)
    area_b = (b.x2 - b.x1) * (b.y2 - b.y1)
    union = area_a + area_b - inter
    return inter / union if union > 0 else 0.0


def merge_overlapping_candidates(
    candidates: list[BallCandidate],
    iou_threshold: float = 0.5,
) -> list[BallCandidate]:
    """Deduplicate overlapping tile/ROI candidates using greedy NMS."""
    ordered = sorted(candidates, key=lambda c: c.confidence, reverse=True)
    kept: list[BallCandidate] = []
    for cand in ordered:
        if all(compute_iou(cand.bbox, prev.bbox) < iou_threshold for prev in kept):
            kept.append(cand)
    return kept


def run_tiled_inference(
    frame: FrameInput,
    backend: BallDetectorBackend,
    config: BallPipelineConfig,
    tile_size: int = 640,
    overlap: float = 0.2,
    iou_threshold: float = 0.5,
) -> list[BallCandidate]:
    """Strategy C: Overlapping tiled inference with coordinate restoration & NMS."""
    if frame.is_corrupted or frame.frame_rgb is None:
        return []

    tiles = generate_overlapping_tiles(
        frame.image_width, frame.image_height, tile_size=tile_size, overlap=overlap
    )
    all_candidates: list[BallCandidate] = []

    for t_idx, tile in enumerate(tiles):
        scale, pad_x, pad_y = compute_letterbox_params(tile.width, tile.height, config.input_size)
        try:
            raw_preds = backend.predict(frame.frame_rgb, config.input_size)
        except Exception:
            continue

        for p_idx, pred in enumerate(raw_preds):
            try:
                local_bbox = restore_bbox_coordinates(
                    x1=float(pred["x1"]),
                    y1=float(pred["y1"]),
                    x2=float(pred["x2"]),
                    y2=float(pred["y2"]),
                    scale=scale,
                    pad_x=pad_x,
                    pad_y=pad_y,
                    orig_w=tile.width,
                    orig_h=tile.height,
                )
                global_bbox = BallBoundingBox(
                    x1=local_bbox.x1 + tile.x_offset,
                    y1=local_bbox.y1 + tile.y_offset,
                    x2=local_bbox.x2 + tile.x_offset,
                    y2=local_bbox.y2 + tile.y_offset,
                    centre_x=local_bbox.centre_x + tile.x_offset,
                    centre_y=local_bbox.centre_y + tile.y_offset,
                )
                all_candidates.append(
                    BallCandidate(
                        candidate_id=f"{frame.video_id}_{frame.frame_index}_t{t_idx}_c{p_idx}",
                        bbox=global_bbox,
                        confidence=float(pred["confidence"]),
                        class_label=str(pred.get("class_label", "football")),
                    )
                )
            except Exception:
                continue

    return merge_overlapping_candidates(all_candidates, iou_threshold=iou_threshold)


def run_roi_with_fallback(
    frame: FrameInput,
    roi: TileSpec | None,
    backend: BallDetectorBackend,
    config: BallPipelineConfig,
) -> BallFrameObservation:
    """Strategy D: ROI-based inference with automatic full-frame fallback."""
    pipeline = BallInferencePipeline(config, backend)
    if roi is None or frame.is_corrupted or frame.frame_rgb is None:
        return pipeline.process_frame(frame)

    scale, pad_x, pad_y = compute_letterbox_params(roi.width, roi.height, config.input_size)
    try:
        raw_preds = backend.predict(frame.frame_rgb, config.input_size)
    except Exception:
        return pipeline.process_frame(frame)

    roi_candidates: list[BallCandidate] = []
    for idx, pred in enumerate(raw_preds):
        try:
            local_bbox = restore_bbox_coordinates(
                x1=float(pred["x1"]),
                y1=float(pred["y1"]),
                x2=float(pred["x2"]),
                y2=float(pred["y2"]),
                scale=scale,
                pad_x=pad_x,
                pad_y=pad_y,
                orig_w=roi.width,
                orig_h=roi.height,
            )
            global_bbox = BallBoundingBox(
                x1=local_bbox.x1 + roi.x_offset,
                y1=local_bbox.y1 + roi.y_offset,
                x2=local_bbox.x2 + roi.x_offset,
                y2=local_bbox.y2 + roi.y_offset,
                centre_x=local_bbox.centre_x + roi.x_offset,
                centre_y=local_bbox.centre_y + roi.y_offset,
            )
            roi_candidates.append(
                BallCandidate(
                    candidate_id=f"{frame.video_id}_{frame.frame_index}_roi_c{idx}",
                    bbox=global_bbox,
                    confidence=float(pred["confidence"]),
                    class_label=str(pred.get("class_label", "football")),
                )
            )
        except Exception:
            continue

    if not roi_candidates or max(c.confidence for c in roi_candidates) < config.confidence_threshold:
        return pipeline.process_frame(frame)

    best = max(roi_candidates, key=lambda c: c.confidence)
    return BallFrameObservation(
        video_id=frame.video_id,
        frame_index=frame.frame_index,
        pts=frame.pts,
        image_width=frame.image_width,
        image_height=frame.image_height,
        status="DETECTED",
        selected_bbox=best.bbox,
        confidence=best.confidence,
        candidates=tuple(roi_candidates),
        metadata=pipeline.metadata,
    )
