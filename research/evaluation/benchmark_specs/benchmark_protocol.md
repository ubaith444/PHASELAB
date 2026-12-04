# PHASELAB Benchmark Protocol & Metrics Specification (M6)

## 1. Benchmark Execution Rules
- **Fixed Inputs**: Versioned `EvaluationDatasetManifest` (`TEST` split locked in `locked_test_matches`) with verified SHA-256 checksums.
- **Frame Sampling**: Deterministic frame-index sampling on decoded original frames; no VFR/CFR assumptions without FFprobe metadata.
- **Model Weights**: Record exact model weight file path and SHA-256 hash before execution.
- **Warm-up & Repetitions**: Minimum 1 warm-up pass + 3 timed repetitions per benchmark run; report median (P50) and P95 latency.
- **Reproducibility Record**: Attach `BenchmarkEnvironment` JSON, `dataset_version`, `annotation_version`, `git_commit` (when committed), and `benchmark_run_id`.
- **Policy**: `benchmark_results.json` must NOT be created until actual model inference measurements are executed.

## 2. Task-Specific & Performance Metrics
- **Detection (Player & Ball)**: Precision, Recall, `mAP@50`, `mAP@50:95`.
- **Tracking (Player)**: `HOTA`, `IDF1`, `MOTA`, ID switches.
- **Team Classification**: Accuracy, Precision, Recall, F1, confusion matrix.
- **System Performance**: FPS, P50/P95 latency (ms), peak RAM/VRAM (MB), CPU/GPU utilization (%), dropped frames, end-to-end wall time (s).
