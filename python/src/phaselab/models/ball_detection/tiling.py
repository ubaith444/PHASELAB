"""Tiled inference and duplicate-box NMS for small-football detection."""

from __future__ import annotations

import time
import tracemalloc
from typing import Sequence

import numpy as np
from pydantic import BaseModel, Field

from phaselab.models.ball_detection.detector import PretrainedBallDetector
from phaselab.models.ball_detection.schema import (
    BallDetectionPrediction,
    BallFramePrediction,
)


class TileConfig(BaseModel):
    """Configuration for overlapping tiled inference."""

    tile_size: int = Field(default=640, gt=0)
    overlap: float = Field(default=0.20, ge=0.0, lt=0.9)
    nms_iou_threshold: float = Field(default=0.45, ge=0.0, le=1.0)


def generate_tiles(
    width: int,
    height: int,
    tile_size: int,
    overlap: float,
) -> list[tuple[int, int, int, int]]:
    """Generate overlapping (x1, y1, x2, y2) tile coordinates covering (width, height)."""
    if width <= 0 or height <= 0:
        return []
    step = max(1, int(round(tile_size * (1.0 - overlap))))
    xs = list(range(0, max(1, width - tile_size + 1), step))
    ys = list(range(0, max(1, height - tile_size + 1), step))
    if not xs or xs[-1] + tile_size < width:
        xs.append(max(0, width - tile_size))
    if not ys or ys[-1] + tile_size < height:
        ys.append(max(0, height - tile_size))

    tiles: list[tuple[int, int, int, int]] = []
    for y1 in ys:
        for x1 in xs:
            x2 = min(width, x1 + tile_size)
            y2 = min(height, y1 + tile_size)
            tiles.append((x1, y1, x2, y2))
    return tiles


def _box_iou(a: BallDetectionPrediction, b: BallDetectionPrediction) -> float:
    ix1 = max(a.x1, b.x1)
    iy1 = max(a.y1, b.y1)
    ix2 = min(a.x2, b.x2)
    iy2 = min(a.y2, b.y2)
    inter = max(0.0, ix2 - ix1) * max(0.0, iy2 - iy1)
    if inter <= 0.0:
        return 0.0
    area_a = (a.x2 - a.x1) * (a.y2 - a.y1)
    area_b = (b.x2 - b.x1) * (b.y2 - b.y1)
    union = area_a + area_b - inter
    return inter / union if union > 0.0 else 0.0


def nms_boxes(
    detections: Sequence[BallDetectionPrediction],
    iou_threshold: float = 0.45,
) -> list[BallDetectionPrediction]:
    """Apply greedy Non-Maximum Suppression to merge duplicate detections across tiles."""
    if not detections:
        return []
    ordered = sorted(detections, key=lambda d: d.confidence, reverse=True)
    kept: list[BallDetectionPrediction] = []
    for cand in ordered:
        if all(_box_iou(cand, k) < iou_threshold for k in kept):
            kept.append(cand)
    return kept


class TiledBallDetector:
    """Runs overlapping tiled inference and merges boxes via NMS."""

    def __init__(
        self,
        base_detector: PretrainedBallDetector,
        tile_config: TileConfig | None = None,
    ) -> None:
        self.base_detector = base_detector
        self.tile_config = tile_config or TileConfig()

    def predict_frame(
        self,
        frame: np.ndarray,
        frame_id: str,
        frame_index: int = 0,
    ) -> tuple[BallFramePrediction, float]:
        """Run tiled inference and return (BallFramePrediction, peak_memory_mb)."""
        if frame is None or not isinstance(frame, np.ndarray) or frame.size == 0 or frame.ndim < 2:
            return (
                BallFramePrediction(
                    frame_id=frame_id,
                    frame_index=frame_index,
                    width=1,
                    height=1,
                    latency_ms=0.0,
                    detections=[],
                    error="Invalid or empty frame.",
                ),
                0.0,
            )

        h, w = frame.shape[:2]
        tiles = generate_tiles(w, h, self.tile_config.tile_size, self.tile_config.overlap)

        tracemalloc.start()
        t0 = time.perf_counter()
        all_dets: list[BallDetectionPrediction] = []
        for idx, (x1, y1, x2, y2) in enumerate(tiles):
            crop = frame[y1:y2, x1:x2]
            pred = self.base_detector.predict_frame(
                crop, frame_id=f"{frame_id}_t{idx}", frame_index=frame_index
            )
            for d in pred.detections:
                all_dets.append(
                    BallDetectionPrediction(
                        x1=d.x1 + x1,
                        y1=d.y1 + y1,
                        x2=d.x2 + x1,
                        y2=d.y2 + y1,
                        confidence=d.confidence,
                        class_id=d.class_id,
                        class_name=d.class_name,
                    )
                )

        merged = nms_boxes(all_dets, iou_threshold=self.tile_config.nms_iou_threshold)
        latency_ms = (time.perf_counter() - t0) * 1000.0
        _, peak_bytes = tracemalloc.get_traced_memory()
        tracemalloc.stop()

        return (
            BallFramePrediction(
                frame_id=frame_id,
                frame_index=frame_index,
                width=int(w),
                height=int(h),
                latency_ms=round(latency_ms, 3),
                detections=merged,
            ),
            round(peak_bytes / (1024.0 * 1024.0), 4),
        )
