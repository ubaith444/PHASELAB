# PHASELAB — Rust Optimization Candidates (Phase 1.2.8)

## 1. Decision Summary
**No Rust kernels were added to `phaselab_core` for Phase 1.2.**
Measured Python/NumPy baselines for all candidate operations total **< 0.08 ms/frame** (< 0.07% of the `114.12 ms/frame` YOLO11n CPU pipeline). Offloading 25-box per-frame arrays across PyO3 FFI would not yield a meaningful end-to-end speedup.

## 2. Candidate Evaluation & Measured Python/NumPy Baseline
Benchmark: `.\.venv\Scripts\python.exe scripts\benchmark_rust_candidates.py` (`25` boxes/frame, `1000` iterations, saved in `research/rust_candidates_benchmark.json`):

| Candidate | Python/NumPy (ms/frame) | % of 114.12 ms Pipeline | Decision |
|---|---:|---:|---|
| Bounding-box validation | `0.01822` | `0.016%` | **Keep in Python/NumPy** |
| Batch coordinate restoration | `0.02388` | `0.021%` | **Keep in Python/NumPy** |
| Pairwise IoU matrix (25×25) | `0.03577` | `0.031%` | **Keep in Python/NumPy** |
| Custom NMS | — | — | **Not needed** (Ultralytics runs NMS in C++/PyTorch) |

## 3. Re-evaluation Trigger
Revisit Rust (`phaselab_core`) only when:
1. GPU/ONNX/TensorRT inference reduces model latency below `5 ms/frame`, **and**
2. Multi-object tracking / Hungarian assignment / high-density batch geometry in Phase 2+ exceeds `15%` of total frame time in profiling.
