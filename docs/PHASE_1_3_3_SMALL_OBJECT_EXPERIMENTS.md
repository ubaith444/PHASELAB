# PHASELAB — Small-Object Detection Experiments

**Status:** Infrastructure Implemented & Unit-Tested (Real-match evaluation & benchmarking pending annotated dataset)

## Implemented Components
- `python/src/phaselab/models/ball_detection/tiling.py`: `TileConfig`, `generate_tiles`, `nms_boxes`, and `TiledBallDetector` (overlapping tiled inference + duplicate-box NMS + `tracemalloc` peak memory tracking).
- `python/src/phaselab/models/ball_detection/small_object_experiments.py`: `SmallObjectExperimentConfig`, `apply_small_object_preprocessing`, and `run_small_object_experiment` supporting resolution sweeps (`640`, `960`, `1280`, `1536`), full-frame vs tiled inference, and JSON/Markdown experiment reports.

## Limitations
- Real-match resolution sweeps, tiled vs full-frame accuracy comparisons, and hardware latency/memory benchmarks have **not** been executed because `datasets/ball_detection/` does not yet contain licensed real-match footage or manual ground-truth annotations.
