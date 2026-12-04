# PHASELAB — Player Detection Technical Architecture (Phase 1.2.1)

## 1. Architecture Overview & Design Principles

Phase 1.2 introduces **YOLO11n-based football player detection** as a modular, decoupled subsystem within `phaselab`. It consumes `DecodedFrame` / `PreprocessedFrame` artifacts produced by Phase 1.1 (`phaselab.video`) and emits validated, provenance-stamped `FrameDetections` records.

### Core Design Principles
1. **Python-First, Benchmark-Gated Rust**: Python 3.11 owns model loading, inference orchestration, schema validation, provenance, and visualization. Rust (`phaselab_core` via PyO3) is reserved strictly for independently benchmarked hotspots (e.g., high-volume NMS or batch coordinate restoration if Python/NumPy/PyTorch becomes a proven bottleneck).
2. **Strict Separation of Concerns**: Model loading, preprocessing, inference, postprocessing, coordinate restoration, validation, schemas, provenance, and visualization live in dedicated, single-responsibility modules.
3. **Worker-Scoped Model Lifecycle**: The YOLO11n model is initialized **once per worker process** (singleton/lazy worker cache) and reused across frames/batches to avoid repeated weight deserialization and memory churn.
4. **CPU-First, Resolution-Configurable**: Initial execution targets CPU inference (`device="cpu"`) with configurable input resolution (default `640x640`, aspect-ratio preserved via letterboxing).
5. **Scope Isolation**: Player detection is strictly separated from:
   - **Ball detection** (distinct model/head/thresholding in a later phase),
   - **Multi-object tracking** (`phaselab.tracking`),
   - **Team classification & Re-ID** (downstream appearance/clustering modules).
6. **Identity Separation**:
   - `detection_id`: Ephemeral, per-frame unique identifier for a single bounding box in a single frame.
   - `track_id` (downstream, `None` in Phase 1.2): Temporal association ID across frames.
   - `player_id` (downstream, `None` in Phase 1.2): Real-world player identity (jersey/roster).

---

## 2. Component Responsibilities

| Component | Module | Responsibility |
|---|---|---|
| **Schemas & Contracts** | `phaselab.models.detection.schemas` | Pydantic v2 models for `BoundingBox`, `PlayerDetection`, `FrameDetections`, `ModelProvenance`, and `DetectionConfig`. |
| **Model Loader** | `phaselab.models.detection.loader` | Loads YOLO11n weights once per worker, verifies SHA-256 weight hash against expected manifest, configures CPU threads/device. |
| **Preprocessing** | `phaselab.video.preprocessing` *(existing)* | Reuses `FramePreprocessor` + `SpatialTransform` for aspect-ratio-preserving letterboxing (`1920x1080 -> 640x640`), color conversion, and dtype normalization. |
| **Inference Engine** | `phaselab.models.detection.inference` | Executes forward pass on preprocessed tensors/arrays; returns raw model outputs without mutating input frames. |
| **Postprocessing** | `phaselab.models.detection.postprocess` | Filters by class (`person`/`player`), applies confidence threshold and NMS (Non-Maximum Suppression) in letterboxed space. |
| **Coordinate Restoration** | `phaselab.models.detection.geometry` | Maps letterboxed `[x1, y1, x2, y2]` boxes back to original-frame pixel coordinates using `SpatialTransform.inverse_box(...)` and clips to frame bounds. |
| **Validation** | `phaselab.models.detection.validation` | Enforces invariants: finite coordinates, `x1 < x2`, `y1 < y2`, within `[0, orig_width] x [0, orig_height]`, confidence in `[0.0, 1.0]`. |
| **Provenance** | `phaselab.models.detection.provenance` | Captures `model_version`, `weight_sha256`, `inference_settings`, `preprocessing_config`, `source_video_sha256`, and `software_version`. |
| **Visualization** | `phaselab.models.detection.visualize` | Optional debug overlay renderer (draws boxes, `detection_id`, confidence) onto a copy of the original frame. |
| **Pipeline Facade** | `phaselab.models.detection.pipeline` | Orchestrates `preprocess -> infer -> postprocess -> restore -> validate -> stamp provenance` for single frames or batches. |

---

## 3. System Architecture Diagram

```mermaid
flowchart TB
    subgraph Config["Configuration (phaselab.config)"]
        YAML["configs/processing.yaml & detection.yaml"]
        Env[".env / PHASELAB_*"]
    end

    subgraph Video["Phase 1.1: Video & Preprocessing (phaselab.video)"]
        Dec["SequentialDecoder -> DecodedFrame"]
        Prep["FramePreprocessor (Letterbox + SpatialTransform)"]
    end

    subgraph Detection["Phase 1.2: Player Detection (phaselab.models.detection)"]
        Loader["ModelLoader (Worker-Scoped Singleton + SHA-256 Check)"]
        Infer["YOLO11nInferenceEngine (CPU)"]
        Post["Postprocessor (Class Filter + Conf + NMS)"]
        Restore["CoordinateRestorer (SpatialTransform.inverse_box)"]
        Valid["DetectionValidator (Bounds & Schema Invariants)"]
        Prov["ProvenanceBuilder (Model + Video + Software Hashes)"]
        Viz["DetectionVisualizer (Optional Debug Overlay)"]
    end

    subgraph Rust["Optional Benchmark-Gated Kernel (rust/phaselab_core)"]
        RustNMS["[FUTURE IF BENCHMARKED] Fast NMS / Batch Box Transform"]
    end

    YAML --> Loader
    YAML --> Prep
    Dec --> Prep
    Prep -->|PreprocessedFrame + SpatialTransform| Infer
    Loader -->|Initialized YOLO11n| Infer
    Infer -->|Raw Tensors| Post
    Post -.->|If benchmarked bottleneck| RustNMS
    Post -->|Letterboxed Boxes| Restore
    Prep -->|SpatialTransform| Restore
    Restore -->|Original-Frame Boxes| Valid
    Valid --> Prov
    Prov -->|FrameDetections| Downstream["Downstream: Tracking / Analytics / DB"]
    Valid --> Viz
```

---

## 4. Processing Data-Flow Diagram

```mermaid
sequenceDiagram
    autonumber
    participant W as Worker Process
    participant L as ModelLoader
    participant P as FramePreprocessor
    participant I as YOLO11nInferenceEngine
    participant PP as Postprocessor
    participant R as CoordinateRestorer
    participant V as DetectionValidator
    participant PR as ProvenanceBuilder

    W->>L: get_or_load_model(config)
    L-->>W: YOLO11nModel (cached per worker, SHA-256 verified)

    W->>P: preprocess(decoded_frame)
    P-->>W: PreprocessedFrame + SpatialTransform

    W->>I: predict(preprocessed_frame)
    I-->>W: RawPredictions (boxes, scores, class_ids)

    W->>PP: postprocess(raw_predictions, conf_thresh, iou_thresh)
    PP-->>W: FilteredDetections (letterboxed space)

    W->>R: restore_coordinates(filtered_detections, spatial_transform)
    R-->>W: RestoredDetections (original-frame pixel space)

    W->>V: validate(restored_detections, orig_width, orig_height)
    V-->>W: ValidatedDetections

    W->>PR: attach_provenance(validated_detections, video_hash, model_meta)
    PR-->>W: FrameDetections (immutable, JSON-serializable)
```

---

## 5. Recommended Directory Structure (Aligned with Repository)

```text
PHASELAB/
├── configs/
│   ├── development.yaml
│   ├── hardware.yaml
│   ├── processing.yaml
│   └── detection.yaml               # [NEW] YOLO11n thresholds, resolution, model path/hash
├── docs/
│   ├── PLAYER_DETECTION_ARCHITECTURE.md  # [THIS DOCUMENT]
│   └── ...
├── models/
│   ├── pretrained/                  # [GIT-IGNORED] yolo11n.pt + manifest.json (SHA-256)
│   └── checkpoints/
├── python/
│   ├── src/phaselab/
│   │   ├── config/                  # [EXISTING] Add DetectionSettings
│   │   ├── video/                   # [EXISTING] FramePreprocessor, SpatialTransform
│   │   └── models/
│   │       ├── __init__.py
│   │       └── detection/           # [NEW] Phase 1.2 Player Detection package
│   │           ├── __init__.py
│   │           ├── schemas.py       # Pydantic data contracts
│   │           ├── loader.py        # Worker-scoped model initialization & hash check
│   │           ├── inference.py     # YOLO11n CPU inference wrapper
│   │           ├── postprocess.py   # Class filtering, confidence, NMS
│   │           ├── geometry.py      # Coordinate restoration via SpatialTransform
│   │           ├── validation.py    # Bounding box & schema invariant checks
│   │           ├── provenance.py    # Model, video, preprocessing, software metadata
│   │           ├── visualize.py     # Debug overlay rendering
│   │           └── pipeline.py      # End-to-end DetectionPipeline facade
│   └── tests/
│       ├── test_detection_schemas.py
│       ├── test_detection_geometry.py
│       ├── test_detection_postprocess.py
│       ├── test_detection_pipeline.py
│       └── test_detection_provenance.py
└── rust/phaselab_core/              # [EXISTING] Untouched until Python benchmarks justify offloading
```

---

## 6. Component Interfaces & Data Contracts

### 6.1 Data Contracts (`phaselab.models.detection.schemas`)

```python
from datetime import datetime
from typing import Literal
from pydantic import BaseModel, Field, model_validator

class BoundingBox(BaseModel):
    """Axis-aligned bounding box in original-frame pixel coordinates."""
    x1: float = Field(ge=0.0)
    y1: float = Field(ge=0.0)
    x2: float = Field(gt=0.0)
    y2: float = Field(gt=0.0)

    @model_validator(mode="after")
    def check_ordering(self) -> "BoundingBox":
        if self.x2 <= self.x1 or self.y2 <= self.y1:
            raise ValueError("BoundingBox requires x2 > x1 and y2 > y1")
        return self

class ModelProvenance(BaseModel):
    """Full reproducibility and audit trail for a detection run."""
    model_name: str                  # e.g., "yolo11n"
    model_version: str               # e.g., "ultralytics-8.3.x" or checkpoint tag
    weight_sha256: str               # SHA-256 of .pt/.onnx weights
    inference_settings: dict         # device, imgsz, conf_threshold, iou_threshold
    preprocessing_config: dict       # target_width, target_height, letterbox, interpolation
    source_video_sha256: str         # SHA-256 of source video file
    software_version: str            # phaselab package version + git commit if available
    created_at_utc: datetime

class PlayerDetection(BaseModel):
    """Single player detection in a single frame. Distinct from track_id and player_id."""
    detection_id: str                # Unique per-detection UUID/hash (ephemeral, per-frame)
    frame_index: int = Field(ge=0)
    timestamp_sec: float = Field(ge=0.0)
    class_name: Literal["player"] = "player"
    confidence: float = Field(ge=0.0, le=1.0)
    bbox: BoundingBox                # Original-frame pixel coordinates
    video_id: str
    job_id: str
    # Explicitly None in Phase 1.2; populated by downstream tracking/Re-ID phases
    track_id: str | None = None
    player_id: str | None = None

class FrameDetections(BaseModel):
    """All validated player detections for a single frame with provenance."""
    video_id: str
    job_id: str
    frame_index: int = Field(ge=0)
    timestamp_sec: float = Field(ge=0.0)
    frame_width: int = Field(gt=0)
    frame_height: int = Field(gt=0)
    detections: list[PlayerDetection]
    provenance: ModelProvenance
```

### 6.2 Component Interfaces

- **`ModelLoader.get_model(config: DetectionSettings) -> LoadedModel`**
  - Computes/verifies `weight_sha256`, caches model instance in a module/worker-level registry keyed by `(model_path, device, imgsz)`.
- **`YOLO11nInferenceEngine.infer(frame: PreprocessedFrame) -> RawDetections`**
  - Runs CPU inference; raises `InferenceError` on shape/dtype mismatch or runtime failure.
- **`postprocess(raw: RawDetections, conf_threshold: float, iou_threshold: float, target_classes: tuple[int, ...]) -> list[LetterboxDetection]`**
  - Filters to COCO `person` class (`class_id == 0`), applies confidence threshold and NMS.
- **`restore_coordinates(detections: list[LetterboxDetection], transform: SpatialTransform) -> list[RestoredDetection]`**
  - Calls `transform.inverse_box(x1, y1, x2, y2)` and clips to `[0, orig_width] x [0, orig_height]`.
- **`validate_detections(detections: list[RestoredDetection], width: int, height: int) -> list[PlayerDetection]`**
  - Rejects degenerate boxes (`area <= 0`), NaN/Inf values, or out-of-bounds coordinates.

---

## 7. Dependencies & Justification

| Dependency | Version / Constraint | Justification |
|---|---|---|
| `ultralytics` | `>=8.3.0` | Official YOLO11n implementation, clean Python API, CPU-compatible. |
| `torch` | `>=2.2.0` (CPU wheel initially) | Required backend for YOLO11n inference. |
| `numpy` | `>=1.26.0` | Array manipulation, fast vectorized box/NMS operations. |
| `opencv-python-headless` | `>=4.9.0` | Already used/planned for `FramePreprocessor` and debug visualization without GUI overhead. |
| `pydantic` / `pydantic-settings` | `>=2.6.0` *(existing)* | Schema validation, data contracts, and configuration management. |

---

## 8. Configuration & Error Handling

### Configuration (`configs/detection.yaml` + `DetectionSettings`)
- `model_name`: `"yolo11n"`
- `weights_path`: `"models/pretrained/yolo11n.pt"`
- `expected_weight_sha256`: Optional strict hash check
- `device`: `"cpu"` (configurable to `"cuda:0"` later)
- `imgsz`: `640` (configurable)
- `conf_threshold`: `0.25`
- `iou_threshold`: `0.45`
- `max_detections`: `100`

### Error Handling Strategy
- **Missing/Corrupt Weights**: Fail fast at worker startup with `ModelLoadError` (including expected vs. actual SHA-256).
- **Invalid Frame/Transform**: Raise `PreprocessingError` or `ValidationError` with `frame_index` and `job_id` context.
- **Inference Failure**: Catch runtime exceptions, log structured error with `provenance` context, and propagate `InferenceError` to job orchestrator.

---

## 9. Testing, Evaluation, Logging & Benchmarking Strategy

1. **Unit Tests (`pytest`)**:
   - Schema validation (`BoundingBox` ordering, `track_id`/`player_id` defaulting to `None`).
   - Coordinate restoration round-trip (`forward_box` -> `inverse_box` on `1920x1080 <-> 640x640` letterbox).
   - Postprocessing (class filtering, confidence thresholding, NMS).
   - Worker-scoped singleton loader (mocked weights, SHA-256 verification).
2. **Evaluation**:
   - Standard object detection metrics on annotated football frames: **mAP@0.5**, **mAP@0.5:0.95**, **Precision**, **Recall**, and **False Negative Rate** on occluded/distant players.
3. **Logging**:
   - Structured JSON logging per job/frame batch: `job_id`, `video_id`, `frame_index`, `detection_count`, `inference_ms`, `postprocess_ms`.
4. **Benchmarking**:
   - Measure CPU throughput (FPS, ms/frame) and peak RSS memory across resolutions (`640x640`, `960x960`, `1280x1280`) using `phaselab.core.benchmark`.
   - **Rust Gate**: Only port NMS or batch coordinate restoration to `rust/phaselab_core` if profiling proves they exceed 15% of total frame time.

---

## 10. Licensing & Dataset Permissions

- **Model Licensing**: `ultralytics` YOLO11n is dual-licensed under **AGPL-3.0** (open-source) and a **Commercial License** (Ultralytics Enterprise). For any commercial/closed-source deployment of PHASELAB, either an Ultralytics commercial license must be acquired or weights must be exported/retrained under a permissive-license architecture.
- **Dataset Permissions**: All training/evaluation football datasets (e.g., SoccerNet, Roboflow, custom match footage) must be registered in `docs/dataset_registry.md` and `docs/DATASET_LICENSES.md` with explicit verification of broadcast/research/commercial usage rights before ingestion.
