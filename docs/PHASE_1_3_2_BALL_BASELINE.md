# PHASELAB — Phase 1.3.2: Pretrained Sports-Ball Detector Baseline

**Status:** Infrastructure Implemented & Unit-Tested (Real-match evaluation pending annotated dataset in `datasets/ball_detection/`)  
**Candidate Model:** `yolo11n.pt` (Ultralytics YOLO11n, COCO-pretrained, AGPL-3.0, COCO class `32` = `sports ball`)

## 1. Model Selection Rationale
- `yolo11n.pt` is already present in the repository, lightweight for CPU/GPU baseline benchmarking, and includes COCO class `32` (`sports ball`).
- Keeps ball detection strictly independent of player detection (`classes=[32]`) and preserves original frame resolution.

## 2. Modules
- `configs/ball_detection_baseline.yaml` — Reproducible inference & evaluation configuration.
- `python/src/phaselab/models/ball_detection/schema.py` — `BallDetectionPrediction`, `BallFramePrediction`, `BallSliceMetrics`, `BallEvaluationReport`.
- `python/src/phaselab/models/ball_detection/detector.py` — `PretrainedBallDetector` and `export_annotated_video`.
- `python/src/phaselab/models/ball_detection/evaluator.py` — `evaluate_ball_predictions` computing Precision, Recall, F1, AP50, AP50-95, FP/frame, miss rate, latency/FPS, and stratified slices (`small`, `blurred`, `partially_occluded`, `clear`).

## 3. Known Limitations & Blockers
- **Dataset Blocker:** `datasets/ball_detection/` currently contains no real-match footage or manual annotations. Therefore, real-match baseline metrics have not been generated yet.
- **Pretrained Domain Gap:** Generic COCO `sports ball` weights are expected to struggle on tiny (<16px), motion-blurred, or partially occluded broadcast footballs—this will be quantified once Phase 1.3.1 real-match annotations are populated.
