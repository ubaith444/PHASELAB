# PHASELAB — Phase 1.6: Python–Rust Performance Engineering

## 1. Architecture
- **Rust crate**: `rust/phaselab_core` (`pyo3 = "0.22"`, `numpy = "0.22"`), built via `maturin develop --release`.
- **Python integration**: `python/src/phaselab/core/geometry_ops.py` provides `pairwise_iou()` and `nms()` with automatic NumPy fallback when `phaselab_core` is unavailable.
- **GIL & Memory**: `phaselab_core` validates contiguous `float64` `(N, 4)` arrays, releases the GIL (`py.allow_threads`), and executes pure-Rust kernels.

## 2. Build & Test Commands
```powershell
cargo test --manifest-path rust\phaselab_core\Cargo.toml
.\.venv\Scripts\python.exe -m maturin develop --release --manifest-path rust\phaselab_core\Cargo.toml
.\.venv\Scripts\python.exe -m pytest python/tests/test_phase16_geometry_ops.py -v
.\.venv\Scripts\python.exe scripts/benchmark_phase16.py
```

## 3. End-to-End Benchmark Results (Measured)
Includes Python validation, FFI boundary crossing, and NumPy array return:

| Workload | `pairwise_iou` (Py / NumPy / Rust) | IoU Speedup (vs NumPy) | `nms` (NumPy / Rust) | NMS Speedup (vs NumPy) |
| :--- | :--- | :--- | :--- | :--- |
| `N = 25` | 1.199 ms / 0.054 ms / **0.014 ms** | **3.78x** | 0.602 ms / **0.008 ms** | **74.82x** |
| `N = 100` | 18.300 ms / 0.483 ms / **0.062 ms** | **7.83x** | 2.643 ms / **0.029 ms** | **89.60x** |
| `N = 500` | N/A / 12.842 ms / **3.378 ms** | **3.80x** | 12.928 ms / **0.535 ms** | **24.18x** |

## 4. Parallelization Decision (1.6.5)
Rayon was **not** introduced. Single-threaded Rust executes typical football frame workloads (`N=25..100`) in **8–62 µs**, where thread-pool dispatch overhead would exceed compute time and risk CPU oversubscription alongside ONNX Runtime, OpenCV, and FFmpeg.

## 5. Limitations
- Inputs are coerced to contiguous `float64` arrays; non-contiguous `float32` views incur a copy at the Python boundary.
