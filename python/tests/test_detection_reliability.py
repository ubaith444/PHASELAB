"""Reliability and regression tests for Phase 1.2.9 player detection."""

from __future__ import annotations

from pathlib import Path
from unittest.mock import MagicMock, patch

import numpy as np
import pytest

from phaselab.models.detection.config import DetectionSettings
from phaselab.models.detection.inference import PlayerDetector
from phaselab.models.detection.loader import ModelLoader
from phaselab.models.detection.schemas import InferenceError
from phaselab.video.decoder import DecodedFrame


def _make_frame(idx: int = 0) -> DecodedFrame:
    return DecodedFrame(
        video_id="vid-rel",
        frame_index=idx,
        pts=idx * 40,
        time_base_num=1,
        time_base_den=1000,
        timestamp_seconds=idx * 0.04,
        width=1280,
        height=720,
        pixel_format="rgb24",
        frame=np.zeros((720, 1280, 3), dtype=np.uint8),
    )


def test_empty_detections_and_repeated_inference(tmp_path: Path) -> None:
    ModelLoader.clear_cache()
    weights = tmp_path / "yolo11n.pt"
    weights.write_bytes(b"dummy")

    mock_result = MagicMock()
    mock_result.boxes = None
    mock_model = MagicMock()
    mock_model.predict.return_value = [mock_result]

    with patch("ultralytics.YOLO", return_value=mock_model):
        detector = PlayerDetector(settings=DetectionSettings(weights_path=str(weights)))
        for i in range(25):
            out = detector.detect_frame(_make_frame(i), job_id="job-rel")
            assert out.detections == []
            assert out.frame_index == i

    assert mock_model.predict.call_count == 25


def test_inference_runtime_failure_raises_inference_error(tmp_path: Path) -> None:
    ModelLoader.clear_cache()
    weights = tmp_path / "yolo11n.pt"
    weights.write_bytes(b"dummy")

    mock_model = MagicMock()
    mock_model.predict.side_effect = RuntimeError("simulated CPU OOM")

    with patch("ultralytics.YOLO", return_value=mock_model):
        detector = PlayerDetector(settings=DetectionSettings(weights_path=str(weights)))
        with pytest.raises(InferenceError, match="Inference failed"):
            detector.detect_frame(_make_frame(0), job_id="job-fail")
