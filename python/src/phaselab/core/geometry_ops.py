"""1.6.3 Geometry & NMS operations with optional Rust acceleration and NumPy fallback."""

from __future__ import annotations

import numpy as np

try:
    import phaselab_core as _rust_core  # type: ignore[import-not-found]
    HAS_RUST_CORE = hasattr(_rust_core, "pairwise_iou") and hasattr(_rust_core, "nms")
except ImportError:
    _rust_core = None
    HAS_RUST_CORE = False


def _validate_boxes(boxes: np.ndarray, name: str = "boxes") -> np.ndarray:
    arr = np.ascontiguousarray(boxes, dtype=np.float64)
    if arr.ndim != 2 or arr.shape[1] != 4:
        raise ValueError(f"{name} must have shape (N, 4), got {arr.shape}")
    if not np.all(np.isfinite(arr)):
        raise ValueError(f"{name} must contain only finite values")
    return arr


def pairwise_iou_python(boxes_a: np.ndarray, boxes_b: np.ndarray) -> np.ndarray:
    """Pure Python baseline for pairwise IoU."""
    a = _validate_boxes(boxes_a, "boxes_a")
    b = _validate_boxes(boxes_b, "boxes_b")
    n, m = a.shape[0], b.shape[0]
    out = np.zeros((n, m), dtype=np.float64)
    for i in range(n):
        ax1, ay1, ax2, ay2 = a[i]
        area_a = max(0.0, ax2 - ax1) * max(0.0, ay2 - ay1)
        for j in range(m):
            bx1, by1, bx2, by2 = b[j]
            iw = max(0.0, min(ax2, bx2) - max(ax1, bx1))
            ih = max(0.0, min(ay2, by2) - max(ay1, by1))
            inter = iw * ih
            if inter > 0.0:
                area_b = max(0.0, bx2 - bx1) * max(0.0, by2 - by1)
                union = area_a + area_b - inter
                out[i, j] = inter / union if union > 0.0 else 0.0
    return out


def pairwise_iou_numpy(boxes_a: np.ndarray, boxes_b: np.ndarray) -> np.ndarray:
    """Optimized vectorized NumPy baseline for pairwise IoU."""
    a = _validate_boxes(boxes_a, "boxes_a")
    b = _validate_boxes(boxes_b, "boxes_b")
    if a.shape[0] == 0 or b.shape[0] == 0:
        return np.zeros((a.shape[0], b.shape[0]), dtype=np.float64)

    x1 = np.maximum(a[:, 0:1], b[:, 0][None, :])
    y1 = np.maximum(a[:, 1:2], b[:, 1][None, :])
    x2 = np.minimum(a[:, 2:3], b[:, 2][None, :])
    y2 = np.minimum(a[:, 3:4], b[:, 3][None, :])

    inter = np.maximum(0.0, x2 - x1) * np.maximum(0.0, y2 - y1)
    area_a = np.maximum(0.0, a[:, 2] - a[:, 0]) * np.maximum(0.0, a[:, 3] - a[:, 1])
    area_b = np.maximum(0.0, b[:, 2] - b[:, 0]) * np.maximum(0.0, b[:, 3] - b[:, 1])
    union = area_a[:, None] + area_b[None, :] - inter
    return np.where(union > 0.0, inter / union, 0.0)


def pairwise_iou(boxes_a: np.ndarray, boxes_b: np.ndarray, use_rust: bool = True) -> np.ndarray:
    """Compute pairwise IoU using Rust `phaselab_core` when available, else NumPy."""
    a = _validate_boxes(boxes_a, "boxes_a")
    b = _validate_boxes(boxes_b, "boxes_b")
    if a.shape[0] == 0 or b.shape[0] == 0:
        return np.zeros((a.shape[0], b.shape[0]), dtype=np.float64)
    if use_rust and HAS_RUST_CORE:
        return _rust_core.pairwise_iou(a, b)
    return pairwise_iou_numpy(a, b)


def nms_numpy(boxes: np.ndarray, scores: np.ndarray, iou_threshold: float) -> np.ndarray:
    """Optimized NumPy greedy NMS."""
    b = _validate_boxes(boxes, "boxes")
    s = np.ascontiguousarray(scores, dtype=np.float64)
    if s.ndim != 1 or s.shape[0] != b.shape[0]:
        raise ValueError("scores must be 1D with same length as boxes")
    if b.shape[0] == 0:
        return np.empty(0, dtype=np.int64)

    order = np.argsort(-s, kind="mergesort")
    areas = np.maximum(0.0, b[:, 2] - b[:, 0]) * np.maximum(0.0, b[:, 3] - b[:, 1])
    keep: list[int] = []

    while order.size > 0:
        i = int(order[0])
        keep.append(i)
        if order.size == 1:
            break
        rest = order[1:]
        xx1 = np.maximum(b[i, 0], b[rest, 0])
        yy1 = np.maximum(b[i, 1], b[rest, 1])
        xx2 = np.minimum(b[i, 2], b[rest, 2])
        yy2 = np.minimum(b[i, 3], b[rest, 3])
        inter = np.maximum(0.0, xx2 - xx1) * np.maximum(0.0, yy2 - yy1)
        union = areas[i] + areas[rest] - inter
        iou = np.where(union > 0.0, inter / union, 0.0)
        order = rest[iou <= iou_threshold]

    return np.array(keep, dtype=np.int64)


def nms(boxes: np.ndarray, scores: np.ndarray, iou_threshold: float, use_rust: bool = True) -> np.ndarray:
    """Greedy NMS using Rust `phaselab_core` when available, else NumPy."""
    b = _validate_boxes(boxes, "boxes")
    s = np.ascontiguousarray(scores, dtype=np.float64)
    if s.ndim != 1 or s.shape[0] != b.shape[0]:
        raise ValueError("scores must be 1D with same length as boxes")
    if b.shape[0] == 0:
        return np.empty(0, dtype=np.int64)
    if use_rust and HAS_RUST_CORE:
        return _rust_core.nms(b, s, float(iou_threshold)).astype(np.int64)
    return nms_numpy(b, s, iou_threshold)
