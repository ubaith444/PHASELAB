# PHASELAB — Player Detection Testing Strategy (Phase 1.2.9)

## Test Tiers & Commands (Windows `.venv`)

| Tier | Files | Command |
|---|---|---|
| **Unit, Contract, Taxonomy, Eval, Reliability** | `test_detection*.py`, `test_ground_truth_eval.py`, `test_config.py` | `.\.venv\Scripts\python.exe -m pytest python/tests/test_detection*.py python/tests/test_ground_truth_eval.py python/tests/test_config.py -v` |
| **Performance (CPU Baseline)** | `scripts/benchmark_detection.py` | `.\.venv\Scripts\python.exe scripts\benchmark_detection.py --frames 20` |
| **Rust Kernel Tests** | `rust/phaselab_core` | `cd rust\phaselab_core; cargo test` |

## Principles
- **Mocked Unit Tests**: Never download weights or require external datasets.
- **Model Integration**: Skips gracefully if `models/pretrained/yolo11n.pt` is absent.
- **Ground-Truth Evaluation**: Uses synthetic annotations in unit tests; real match evaluation requires manually reviewed annotations in `datasets/`.
- **Rust**: No detection-specific Rust kernels added (Python/NumPy baseline `< 0.08 ms/frame`).
