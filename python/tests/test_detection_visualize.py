"""Tests for Phase 1.2.9/1.2 visual inspection overlay."""

from __future__ import annotations

import numpy as np

from phaselab.models.detection.provenance import build_provenance
from phaselab.models.detection.config import DetectionSettings
from phaselab.models.detection.loader import LoadedModel
from phaselab.models.detection.schemas import BoundingBox, FrameDetections, PlayerDetection
from phaselab.models.detection.visualize import draw_detections


def test_draw_detections_does_not_mutate_source() -> None:
    src = np.zeros((360, 640, 3), dtype=np.uint8)
    loaded = LoadedModel(
        model=None,
        model_name="yolo11n",
        weights_path=None,  # type: ignore[arg-type]
        weight_sha256="0" * 64,
        device="cpu",
        load_time_ms=1.0,
    )
    prov = build_provenance(
        loaded_model=loaded,
        settings=DetectionSettings(),
        source_video_id="vid-viz",
        frame_index=0,
        original_width=640,
        original_height=360,
        run_id="run-viz",
    )
    fd = FrameDetections(
        video_id="vid-viz",
        job_id="job-viz",
        frame_index=0,
        timestamp_sec=0.0,
        frame_width=640,
        frame_height=360,
        detections=[
            PlayerDetection(
                detection_id="det-viz-1",
                frame_index=0,
                class_id=0,
                class_name="person",
                confidence=0.91,
                bbox=BoundingBox(x1=50.0, y1=50.0, x2=150.0, y2=250.0),
                video_id="vid-viz",
                job_id="job-viz",
            )
        ],
        provenance=prov,
    )
    annotated = draw_detections(src, fd)
    assert annotated.shape == src.shape
    assert np.all(src == 0)
    assert np.any(annotated > 0)
