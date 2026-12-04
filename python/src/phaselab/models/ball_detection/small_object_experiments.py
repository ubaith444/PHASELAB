"""Small-object detection experiment runner (resolutions, tiling, preprocessing)."""

from __future__ import annotations

import tracemalloc
from pathlib import Path
from typing import Any

import cv2
import numpy as np
from pydantic import BaseModel, Field

from phaselab.datasets.ball_detection.schema import BallFrameAnnotation
from phaselab.models.ball_detection.detector import (
    BallDetectorConfig,
    PretrainedBallDetector,
)
from phaselab.models.ball_detection.evaluator import evaluate_ball_predictions
from phaselab.models.ball_detection.schema import (
    BallEvaluationReport,
    BallFramePrediction,
)
from phaselab.models.ball_detection.tiling import TileConfig, TiledBallDetector


class SmallObjectExperimentConfig(BaseModel):
    """Configuration for a single small-object detection experiment."""

    experiment_name: str
    imgsz: int = Field(default=640, gt=0)
    conf_threshold: float = Field(default=0.25, ge=0.0, le=1.0)
    use_tiling: bool = False
    tile_config: TileConfig = Field(default_factory=TileConfig)
    sharpen_preprocessing: bool = False
    weights_path: str = "yolo11n.pt"
    device: str = "cpu"


class SmallObjectExperimentResult(BaseModel):
    """Experiment output with evaluation metrics and peak memory usage."""

    config: SmallObjectExperimentConfig
    report: BallEvaluationReport
    peak_memory_mb: float


def apply_small_object_preprocessing(frame: np.ndarray, sharpen: bool = False) -> np.ndarray:
    """Apply optional unsharp-mask sharpening for distant/blurred footballs."""
    if not sharpen or frame is None or frame.size == 0:
        return frame
    blurred = cv2.GaussianBlur(frame, (0, 0), sigmaX=1.5)
    return cv2.addWeighted(frame, 1.5, blurred, -0.5, 0)


def run_small_object_experiment(
    frames: list[tuple[str, int, np.ndarray]],
    ground_truth: list[BallFrameAnnotation],
    config: SmallObjectExperimentConfig,
    model_backend: Any | None = None,
    output_dir: Path | None = None,
) -> SmallObjectExperimentResult:
    """Run full-frame or tiled inference over held-out frames and evaluate."""
    det_cfg = BallDetectorConfig(
        weights_path=config.weights_path,
        device=config.device,
        imgsz=config.imgsz,
        conf_threshold=config.conf_threshold,
    )
    base_detector = PretrainedBallDetector(config=det_cfg, model_backend=model_backend)
    tiled_detector = TiledBallDetector(base_detector, config.tile_config) if config.use_tiling else None

    predictions: list[BallFramePrediction] = []
    peak_mb = 0.0

    for frame_id, frame_idx, raw_frame in frames:
        proc_frame = apply_small_object_preprocessing(raw_frame, sharpen=config.sharpen_preprocessing)
        if tiled_detector is not None:
            pred, mem_mb = tiled_detector.predict_frame(proc_frame, frame_id=frame_id, frame_index=frame_idx)
            peak_mb = max(peak_mb, mem_mb)
        else:
            tracemalloc.start()
            pred = base_detector.predict_frame(proc_frame, frame_id=frame_id, frame_index=frame_idx)
            _, peak_bytes = tracemalloc.get_traced_memory()
            tracemalloc.stop()
            peak_mb = max(peak_mb, round(peak_bytes / (1024.0 * 1024.0), 4))
        predictions.append(pred)

    out_json = (output_dir / f"{config.experiment_name}.json") if output_dir else None
    out_md = (output_dir / f"{config.experiment_name}.md") if output_dir else None

    report = evaluate_ball_predictions(
        predictions=predictions,
        ground_truth=ground_truth,
        experiment_name=config.experiment_name,
        model_weights=config.weights_path,
        conf_threshold=config.conf_threshold,
        output_json_path=out_json,
        output_md_path=out_md,
    )

    return SmallObjectExperimentResult(
        config=config,
        report=report,
        peak_memory_mb=peak_mb,
    )
