"""Benchmark Python/NumPy baseline for Phase 1.2.8 Rust optimization candidates."""

from __future__ import annotations

import json
import time
from pathlib import Path

import numpy as np


def bench_bbox_validation_numpy(boxes: np.ndarray, width: float, height: float, iters: int) -> float:
    t0 = time.perf_counter()
    for _ in range(iters):
        valid = (
            np.isfinite(boxes).all(axis=1)
            & (boxes[:, 0] >= 0.0)
            & (boxes[:, 1] >= 0.0)
            & (boxes[:, 2] > boxes[:, 0])
            & (boxes[:, 3] > boxes[:, 1])
            & (boxes[:, 2] <= width)
            & (boxes[:, 3] <= height)
        )
        _ = valid.sum()
    return (time.perf_counter() - t0) * 1000.0 / iters


def bench_coord_restore_numpy(
    boxes: np.ndarray, pad_left: float, pad_top: float, scale_x: float, scale_y: float, w: float, h: float, iters: int
) -> float:
    t0 = time.perf_counter()
    for _ in range(iters):
        out = np.empty_like(boxes)
        out[:, 0] = np.clip((boxes[:, 0] - pad_left) / scale_x, 0.0, w)
        out[:, 1] = np.clip((boxes[:, 1] - pad_top) / scale_y, 0.0, h)
        out[:, 2] = np.clip((boxes[:, 2] - pad_left) / scale_x, 0.0, w)
        out[:, 3] = np.clip((boxes[:, 3] - pad_top) / scale_y, 0.0, h)
    return (time.perf_counter() - t0) * 1000.0 / iters


def bench_pairwise_iou_numpy(boxes: np.ndarray, iters: int) -> float:
    t0 = time.perf_counter()
    for _ in range(iters):
        x1 = np.maximum(boxes[:, None, 0], boxes[None, :, 0])
        y1 = np.maximum(boxes[:, None, 1], boxes[None, :, 1])
        x2 = np.minimum(boxes[:, None, 2], boxes[None, :, 2])
        y2 = np.minimum(boxes[:, None, 3], boxes[None, :, 3])
        inter = np.maximum(0.0, x2 - x1) * np.maximum(0.0, y2 - y1)
        area = (boxes[:, 2] - boxes[:, 0]) * (boxes[:, 3] - boxes[:, 1])
        union = area[:, None] + area[None, :] - inter
        _ = np.where(union > 0.0, inter / union, 0.0)
    return (time.perf_counter() - t0) * 1000.0 / iters


if __name__ == "__main__":
    rng = np.random.default_rng(42)
    n_boxes = 25
    iters = 1000
    x1 = rng.uniform(0, 500, size=n_boxes)
    y1 = rng.uniform(0, 500, size=n_boxes)
    boxes = np.stack([x1, y1, x1 + rng.uniform(20, 80, size=n_boxes), y1 + rng.uniform(40, 120, size=n_boxes)], axis=1)

    results = {
        "n_boxes_per_frame": n_boxes,
        "iterations": iters,
        "bbox_validation_numpy_ms_per_frame": round(bench_bbox_validation_numpy(boxes, 1280.0, 720.0, iters), 5),
        "coord_restore_numpy_ms_per_frame": round(bench_coord_restore_numpy(boxes, 0.0, 140.0, 0.5, 0.5, 1280.0, 720.0, iters), 5),
        "pairwise_iou_numpy_ms_per_frame": round(bench_pairwise_iou_numpy(boxes, iters), 5),
    }
    out_path = Path("research/rust_candidates_benchmark.json")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(results, indent=2), encoding="utf-8")
    print(json.dumps(results, indent=2))
