# PHASELAB — Performance Benchmarking Report (Phase 1.2.10)

## 1. Environment & Provenance
- **Hardware**: AMD64 (8 logical CPUs, 7.24 GB RAM), Windows 10
- **Software**: `phaselab 0.1.0`, `ultralytics 8.4.226`, `torch 2.15.0+cpu`, `numpy 2.4.6`, `opencv-python-headless 5.1.0.95`
- **Model**: `yolo11n` (`models/pretrained/yolo11n.pt`, SHA-256: `0ebbc80d4a7680d14987a577cd21342b65ecfd94632bd9a8da63ae6417644ee1`)
- **Config**: `device=cpu`, `imgsz=640`, `conf=0.25`, `iou=0.45`, `batch_size=1`, `1280x720 -> 640x640`

## 2. Measured CPU Performance (20 Warm Frames)
- **Cold Start**: Model load `2942.21 ms`, first frame total `3379.05 ms`
- **Warm Inference**:
  - **Preprocess**: mean `3.700 ms`, median `3.595 ms`, P95 `4.815 ms`, std `0.456 ms`
  - **Inference**: mean `228.277 ms`, median `168.073 ms`, P95 `1014.474 ms`, std `196.517 ms`
  - **Postprocess**: mean `0.015 ms`, median `0.014 ms`, P95 `0.020 ms`, std `0.003 ms`
  - **End-to-End Total**: mean `232.152 ms`, median `171.682 ms`, P95 `1018.618 ms`, std `196.560 ms`
  - **Throughput**: `4.30 FPS` | **Failures**: `0` | **CPU**: `218.3%` | **RAM**: `56.2 MB -> 399.3 MB` RSS

## 3. Bottleneck Analysis & Rust Recommendation
- **Primary Bottleneck**: **YOLO11n CPU inference** accounts for **98.3%** of end-to-end frame time (`228.28 ms` of `232.15 ms`).
- **Preprocessing**: `3.70 ms` (`1.6%`) via OpenCV/NumPy.
- **Postprocessing**: `0.015 ms` (`< 0.01%`).
- **Rust Recommendation**: **Do not implement Rust optimizations for Phase 1.2.** Python-side postprocessing and coordinate restoration are negligible; meaningful speedup requires ONNX Runtime / OpenVINO / GPU execution for the neural network itself.
