"""1.6.4 End-to-end benchmark: Pure Python vs NumPy vs Rust (phaselab_core)."""

from __future__ import annotations

import time
import numpy as np

from phaselab.core.geometry_ops import (
    HAS_RUST_CORE,
    nms,
    nms_numpy,
    pairwise_iou,
    pairwise_iou_numpy,
    pairwise_iou_python,
)


def _bench(fn, *args, warmup: int = 5, iters: int = 50) -> float:
    for _ in range(warmup):
        fn(*args)
    t0 = time.perf_counter()
    for _ in range(iters):
        fn(*args)
    return (time.perf_counter() - t0) * 1000.0 / iters  # ms per call


def main() -> None:
    print(f"HAS_RUST_CORE={HAS_RUST_CORE}")
    rng = np.random.default_rng(42)

    for n in [25, 100, 500]:
        x1 = rng.uniform(0, 1000, size=n)
        y1 = rng.uniform(0, 600, size=n)
        boxes = np.column_stack([x1, y1, x1 + rng.uniform(15, 60, n), y1 + rng.uniform(30, 120, n)])
        scores = rng.uniform(0.1, 0.99, size=n)

        t_py = _bench(pairwise_iou_python, boxes, boxes, warmup=1, iters=5) if n <= 100 else float("nan")
        t_np = _bench(pairwise_iou_numpy, boxes, boxes)
        t_rs = _bench(pairwise_iou, boxes, boxes, True)

        t_nms_np = _bench(nms_numpy, boxes, scores, 0.45)
        t_nms_rs = _bench(nms, boxes, scores, 0.45, True)

        print(
            f"N={n:3d} | IoU: Py={t_py:.3f}ms, NumPy={t_np:.3f}ms, Rust={t_rs:.3f}ms "
            f"(Rust/NumPy={t_np/t_rs:.2f}x) | "
            f"NMS: NumPy={t_nms_np:.3f}ms, Rust={t_nms_rs:.3f}ms (Rust/NumPy={t_nms_np/t_nms_rs:.2f}x)"
        )


if __name__ == "__main__":
    main()
