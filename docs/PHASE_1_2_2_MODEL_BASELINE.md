# PHASELAB — Model Selection & Baseline (Phase 1.2.2)

## 1. Model Selection Rationale
- **Baseline**: `yolo11n` (Ultralytics YOLO11 Nano, pretrained COCO weights) — lowest CPU latency and memory footprint for initial end-to-end pipeline validation.
- **Configurable Alternatives**: `yolo11s` and `yolo11m` are supported in `DetectionSettings` and `configs/experiments/yolo11_comparison.yaml` for controlled comparison on identical evaluation frames.
- **Scope**: COCO class `0` (`person`) identifies *people* (player candidates), **not** verified football players, goalkeepers, referees, or coaches. Fine-tuning is deferred until labelled football evaluation data is measured.
- **Licensing**: `ultralytics` is dual-licensed (AGPL-3.0 / Commercial). Commercial deployment requires an Ultralytics commercial license or migration to a permissively licensed runtime/weights.

## 2. Configuration & Commands

### Configuration
- `configs/detection.yaml`: Default `yolo11n`, `device: cpu`, `imgsz: 640`, `conf_threshold: 0.25`, `iou_threshold: 0.45`, `batch_size: 1`, `max_detections: 100`, `target_classes: [0]`.
- `configs/experiments/yolo11_comparison.yaml`: Comparison template for `yolo11n`, `yolo11s`, `yolo11m`.

### Execution Commands
```powershell
# Run detection + config tests
.\.venv\Scripts\python.exe -m pytest python/tests/test_detection.py python/tests/test_config.py -v

# Run CPU baseline benchmark (writes research/detection_baseline_benchmark.json)
.\.venv\Scripts\python.exe scripts\benchmark_detection.py --frames 20
```

## 3. Measured CPU Baseline Benchmark (`1280x720 -> 640x640`, 20 warm frames)
- **Hardware**: AMD64 (8 logical CPUs, 7.24 GB RAM), Windows 10
- **Software**: `phaselab 0.1.0`, `ultralytics 8.4.226`, `torch 2.15.0+cpu`, `numpy 2.4.6`, `opencv-python-headless 5.1.0.95`
- **Model SHA-256**: `0ebbc80d4a7680d14987a577cd21342b65ecfd94632bd9a8da63ae6417644ee1`
- **Cold Start**: Model load `3007.3 ms`, first frame total `4158.04 ms`
- **Warm Inference**:
  - Preprocess: `3.21 ms`
  - Inference: `110.79 ms`
  - Postprocess: `0.01 ms`
  - Total: `114.12 ms` (**8.73 FPS**)
  - RAM: `56.2 MB -> 400.4 MB` RSS

## 4. Status: Implemented, Tested & Unverified
- **Implemented & Tested**: `DetectionSettings`, `ModelLoader` (worker-scoped singleton + SHA-256 check), `PlayerDetector` (CPU single-frame inference + `FramePreprocessor` + `SpatialTransform` coordinate restoration), `FrameDetections`/`PlayerDetection`/`ModelProvenance` schemas, and `scripts/benchmark_detection.py`.
- **Unverified**: Ground-truth accuracy (mAP, Precision, Recall) on labelled football match footage — not yet evaluated because no labelled evaluation dataset is attached.
