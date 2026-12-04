# PHASELAB — Phase 1.1.7: Rust Integration Evaluation Report

## Decision
**Retain Python + NumPy/OpenCV/PyAV for Phase 1.1.** No new Rust modules are integrated in Phase 1.1 because measured baselines show Python/NumPy overhead for geometric operations is `< 0.06 ms/frame` (< 5% of decode/preprocess latency), so FFI marshalling would not yield a meaningful end-to-end speedup.

## Candidate Evaluation Table

| Candidate | Measured Python/NumPy Cost | End-to-End Share | Decision |
| --- | --- | --- | --- |
| Video decoding (PyAV/FFmpeg) | `0.71 ms/frame` (1413 fps) | ~35% | Excluded (C/FFmpeg native) |
| Frame preprocessing (OpenCV) | `1.33 ms/frame` (749 fps) | ~60% | Excluded (C++/SIMD native) |
| Batch box inverse transform (50 boxes) | `0.027 ms/frame` (1.86M boxes/s) | ~1.3% | **Retain NumPy** |
| Pairwise IoU (50×50 boxes) | `0.054 ms/frame` (18.6k frames/s) | ~2.6% | **Retain NumPy** |
| Metadata / timestamp math | `< 0.01 ms/frame` | < 0.5% | **Retain Python** |

## Baseline Benchmarks (Measured)
- **Environment:** Windows 11 (AMD64), Python 3.12.10, NumPy 2.5.5, Cargo 1.100.0, Maturin 1.16.0
- **Box inverse (50k boxes = 1000 frames × 50 boxes):**
  - Pure Python (`SpatialTransform.inverse_box`): `0.0742s` (`674,032 boxes/s`)
  - NumPy vectorized: `0.0269s` (`1,861,650 boxes/s`)
- **Pairwise IoU (50×50 × 1000 frames):**
  - NumPy vectorized: `0.0537s` (`18,610 frames/s`)
