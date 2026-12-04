# PHASELAB Hardware & Benchmark Environment Specification (Phase 1.0)

## Reproducible Environment Capture
Use `phaselab.core.benchmark.capture_benchmark_environment()` to record:
- OS platform, CPU count, available RAM (MB)
- CUDA availability and GPU device names
- Python, Rust (`rustc`), FFmpeg, OpenCV (`cv2`), PyTorch (`torch`), and ONNX Runtime (`onnxruntime`) versions

## Policy
- Do not claim benchmark results before execution.
- Always attach a `BenchmarkEnvironment` JSON snapshot to any future Phase 1.1+ benchmark run.
