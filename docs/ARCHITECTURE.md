# PHASELAB System Architecture

## 1. High-Level Overview
PHASELAB separates **AI/ML, orchestration, and application logic** (Python 3.11) from **performance-critical compute kernels** (Rust via PyO3).

```mermaid
flowchart LR
    Video["[PROPOSED] Video Ingestion (FFmpeg)"] --> Vision["[PROPOSED] Detection & Pitch (PyTorch/OpenCV)"]
    Vision --> Tracking["[PROPOSED] Multi-Object Tracking"]
    Tracking --> RustCore["[STUB] phaselab_core (Rust/PyO3)"]
    Tracking --> Analytics["[PROPOSED] Football Analytics"]
    Analytics --> DB["[PROPOSED] PostgreSQL 16"]
    Config["[IMPLEMENTED] phaselab.config"] --> Video
    Config --> Vision
    Config --> DB
```

## 2. Component Responsibilities

| Component | Status | Responsibility |
|---|---|---|
| `phaselab.config` | **Implemented** | Typed Pydantic validation, YAML loading (`configs/*.yaml`), `.env` & `PHASELAB_*` overrides, `SecretStr` protection |
| `rust/phaselab_core` | **Stub** | PyO3 crate (`geometry`, `tracking`, `performance` modules) with baseline unit tests |
| `phaselab.video` | **Stub** | `[PROPOSED]` FFmpeg decoding, frame extraction, FPS normalization |
| `phaselab.vision` | **Stub** | `[PROPOSED]` Pitch detection, homography/calibration, 2D-to-3D mapping |
| `phaselab.models` | **Stub** | `[PROPOSED]` Player/ball detection, team classification, Re-ID |
| `phaselab.tracking` | **Stub** | `[PROPOSED]` Multi-object tracking and identity association |
| `phaselab.analytics` | **Stub** | `[PROPOSED]` Spatial metrics, offside analysis |
| `phaselab.database` | **Stub** | `[PROPOSED]` PostgreSQL 16 persistence |
| `apps/api`, `apps/web` | **Empty** | `[PROPOSED]` Backend API and frontend UI |

## 3. Architecture Decisions & Trade-offs
- **Python + Rust boundary**: Python owns ML/orchestration; Rust is reserved for benchmark-justified bottlenecks (geometry/tracking kernels).
- **Config separation**: Hardware (`configs/hardware.yaml`), video (`configs/processing.yaml`), and environment (`configs/development.yaml`) are decoupled; secrets live only in `.env` / environment variables.
