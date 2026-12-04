"""1.6.6 Reliability tests for Rust/NumPy/Python geometry_ops."""

import numpy as np
import pytest

from phaselab.core.geometry_ops import (
    HAS_RUST_CORE,
    nms,
    nms_numpy,
    pairwise_iou,
    pairwise_iou_numpy,
    pairwise_iou_python,
)


def _random_boxes(n: int, seed: int = 0) -> np.ndarray:
    rng = np.random.default_rng(seed)
    x1 = rng.uniform(0, 1000, size=n)
    y1 = rng.uniform(0, 600, size=n)
    w = rng.uniform(10, 80, size=n)
    h = rng.uniform(20, 140, size=n)
    return np.column_stack([x1, y1, x1 + w, y1 + h])


def test_pairwise_iou_equivalence_and_edge_cases() -> None:
    a = _random_boxes(20, seed=1)
    b = _random_boxes(15, seed=2)

    ref = pairwise_iou_python(a, b)
    np_out = pairwise_iou_numpy(a, b)
    rust_out = pairwise_iou(a, b, use_rust=True)

    assert np.allclose(ref, np_out, atol=1e-12)
    assert np.allclose(ref, rust_out, atol=1e-12)

    # Empty arrays
    empty = np.zeros((0, 4), dtype=np.float64)
    assert pairwise_iou(empty, b).shape == (0, 15)
    assert pairwise_iou(a, empty).shape == (20, 0)

    # Invalid shape / NaN
    with pytest.raises(ValueError):
        pairwise_iou(np.zeros((5, 3)), b)
    bad = a.copy()
    bad[0, 0] = np.nan
    with pytest.raises(ValueError):
        pairwise_iou(bad, b)


def test_nms_equivalence_and_fallback() -> None:
    boxes = _random_boxes(50, seed=42)
    scores = np.random.default_rng(42).uniform(0.1, 0.99, size=50)

    keep_np = nms_numpy(boxes, scores, 0.45)
    keep_rust = nms(boxes, scores, 0.45, use_rust=True)
    keep_fallback = nms(boxes, scores, 0.45, use_rust=False)

    assert np.array_equal(keep_np, keep_fallback)
    if HAS_RUST_CORE:
        assert np.array_equal(keep_np, keep_rust)
