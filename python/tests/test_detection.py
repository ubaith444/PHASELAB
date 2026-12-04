"""Unit and integration tests for Phase 1.2.2 player detection."""

from __future__ import annotations

import math
from pathlib import Path
from unittest.mock import MagicMock, patch

import numpy as np
import pytest

from phaselab.models.detection.config import DetectionSettings
from phaselab.models.detection.inference import PlayerDetector
from phaselab.models.detection.loader import ModelLoader, compute_file_sha256
from phaselab.models.detection.postprocess import (
    RawDetectionRecord,
    filter_and_restore_detections,
)
from phaselab.models.detection.schemas import BoundingBox, ModelLoadError
from phaselab.video.decoder import DecodedFrame
from phaselab.video.preprocessing.config import ColorFormat, PreprocessingSettings
from phaselab.video.preprocessing.contracts import InvalidFrameError
from phaselab.video.preprocessing.preprocessor import FramePreprocessor


def _make_decoded_frame(width: int = 1920, height: int = 1080, frame_index: int = 0) -> DecodedFrame:
    data = np.zeros((height, width, 3), dtype=np.uint8)
    return DecodedFrame(
        video_id="vid_test_001",
        frame_index=frame_index,
        pts=frame_index * 40,
        time_base_num=1,
        time_base_den=1000,
        timestamp_seconds=frame_index * 0.04,
        width=width,
        height=height,
        pixel_format="rgb24",
        frame=data,
    )


def test_detection_settings_validation() -> None:
    cfg = DetectionSettings()
    assert cfg.model_name == "yolo11n"
    assert cfg.device == "cpu"
    assert cfg.imgsz == 640
    assert cfg.target_classes == (0,)

    with pytest.raises(ValueError):
        DetectionSettings(model_name="yolov5_unknown")

    with pytest.raises(ValueError):
        DetectionSettings(conf_threshold=1.5)

    with pytest.raises(ValueError):
        DetectionSettings(target_classes=())


def test_bounding_box_validation() -> None:
    box = BoundingBox(x1=10.0, y1=20.0, x2=50.0, y2=80.0)
    assert box.x2 > box.x1

    with pytest.raises(ValueError):
        BoundingBox(x1=50.0, y1=20.0, x2=10.0, y2=80.0)

    with pytest.raises(ValueError):
        BoundingBox(x1=10.0, y1=20.0, x2=float("nan"), y2=80.0)


def test_model_loader_missing_weights_raises() -> None:
    ModelLoader.clear_cache()
    cfg = DetectionSettings(weights_path="models/pretrained/does_not_exist.pt")
    with pytest.raises(ModelLoadError):
        ModelLoader.get_model(cfg)


def test_model_loader_sha256_mismatch_raises(tmp_path: Path) -> None:
    ModelLoader.clear_cache()
    dummy_weights = tmp_path / "yolo11n.pt"
    dummy_weights.write_bytes(b"dummy-weights-content")

    cfg = DetectionSettings(
        weights_path=str(dummy_weights),
        expected_weight_sha256="0" * 64,
    )
    with pytest.raises(ModelLoadError):
        ModelLoader.get_model(cfg)


def test_model_loader_caches_once_per_worker(tmp_path: Path) -> None:
    ModelLoader.clear_cache()
    dummy_weights = tmp_path / "yolo11n.pt"
    dummy_weights.write_bytes(b"dummy-weights-content")
    expected_hash = compute_file_sha256(dummy_weights)

    mock_yolo_cls = MagicMock()
    mock_instance = MagicMock()
    mock_yolo_cls.return_value = mock_instance

    cfg = DetectionSettings(
        weights_path=str(dummy_weights),
        expected_weight_sha256=expected_hash,
    )

    with patch("ultralytics.YOLO", mock_yolo_cls):
        first = ModelLoader.get_model(cfg)
        second = ModelLoader.get_model(cfg)

    assert first is second
    assert mock_yolo_cls.call_count == 1
    assert first.weight_sha256 == expected_hash


def test_coordinate_restoration_and_filtering() -> None:
    preprocessor = FramePreprocessor(
        PreprocessingSettings(
            resize_enabled=True,
            preserve_aspect_ratio=True,
            letterbox_enabled=True,
            target_width=640,
            target_height=640,
            output_color_format=ColorFormat.BGR,
            output_dtype="uint8",
        )
    )
    frame = _make_decoded_frame(1920, 1080)
    preprocessed = preprocessor.process(frame)
    transform = preprocessed.transform

    # Map a known original-frame box (100, 200, 300, 500) into letterbox space
    lx1, ly1, lx2, ly2 = transform.forward_box(100.0, 200.0, 300.0, 500.0)

    raw_records = [
        # Valid person detection
        RawDetectionRecord(x1=lx1, y1=ly1, x2=lx2, y2=ly2, confidence=0.85, class_id=0),
        # Non-person class (e.g., sports ball = 32) -> filtered out
        RawDetectionRecord(x1=lx1, y1=ly1, x2=lx2, y2=ly2, confidence=0.95, class_id=32),
        # Low confidence -> filtered out
        RawDetectionRecord(x1=lx1, y1=ly1, x2=lx2, y2=ly2, confidence=0.10, class_id=0),
        # Non-finite confidence -> rejected
        RawDetectionRecord(x1=lx1, y1=ly1, x2=lx2, y2=ly2, confidence=math.nan, class_id=0),
        # Degenerate box -> rejected
        RawDetectionRecord(x1=lx1, y1=ly1, x2=lx1, y2=ly2, confidence=0.90, class_id=0),
    ]

    detections = filter_and_restore_detections(
        raw_records,
        transform=transform,
        target_classes=(0,),
        conf_threshold=0.25,
        max_detections=100,
        video_id="vid_test_001",
        job_id="job_test_001",
        frame_index=0,
        timestamp_sec=0.0,
    )

    assert len(detections) == 1
    det = detections[0]
    assert det.class_id == 0
    assert det.class_name == "person"
    assert det.track_id is None
    assert det.player_id is None
    assert det.bbox.x1 == pytest.approx(100.0, abs=1e-3)
    assert det.bbox.y1 == pytest.approx(200.0, abs=1e-3)
    assert det.bbox.x2 == pytest.approx(300.0, abs=1e-3)
    assert det.bbox.y2 == pytest.approx(500.0, abs=1e-3)


def test_empty_frame_raises_invalid_frame_error(tmp_path: Path) -> None:
    ModelLoader.clear_cache()
    dummy_weights = tmp_path / "yolo11n.pt"
    dummy_weights.write_bytes(b"dummy-weights-content")

    mock_yolo_cls = MagicMock()
    cfg = DetectionSettings(weights_path=str(dummy_weights))

    with patch("ultralytics.YOLO", mock_yolo_cls):
        detector = PlayerDetector(settings=cfg)

    empty_frame = DecodedFrame(
        video_id="vid_empty",
        frame_index=0,
        pts=0,
        time_base_num=1,
        time_base_den=1000,
        timestamp_seconds=0.0,
        width=0,
        height=0,
        pixel_format="rgb24",
        frame=np.zeros((0, 0, 3), dtype=np.uint8),
    )
    with pytest.raises(InvalidFrameError):
        detector.detect_frame(empty_frame, job_id="job_empty")


def test_cpu_inference_integration_if_weights_present() -> None:
    weights = Path("models/pretrained/yolo11n.pt")
    if not weights.is_file():
        pytest.skip("Pretrained weights models/pretrained/yolo11n.pt not present locally")

    ModelLoader.clear_cache()
    detector = PlayerDetector(settings=DetectionSettings(weights_path=str(weights), device="cpu"))
    frame = _make_decoded_frame(1280, 720, frame_index=0)
    result = detector.detect_frame(frame, job_id="job_cpu_int")

    assert result.frame_width == 1280
    assert result.frame_height == 720
    assert result.provenance.model_name == "yolo11n"
    assert result.provenance.inference_width == 640
    assert result.provenance.inference_height == 640
    assert result.provenance.preprocessing_config["letterbox_enabled"] is True
    assert len(result.provenance.weight_sha256) == 64
    assert detector.last_timing is not None
    assert detector.last_timing.inference_ms > 0.0

    # Reuse same detector on a second frame without reloading
    second_detector = PlayerDetector(settings=DetectionSettings(weights_path=str(weights), device="cpu"))
    assert second_detector.loaded_model is detector.loaded_model
