"""Tests for small-object football detection experiments (tiling, NMS, resolutions)."""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace

import numpy as np

from phaselab.datasets.ball_detection import (
    BallBoxAnnotation,
    BallFrameAnnotation,
    BallScale,
    FrameCategory,
    NormalizedYOLOBBox,
)
from phaselab.models.ball_detection import (
    COCO_SPORTS_BALL_CLASS_ID,
    BallDetectionPrediction,
    SmallObjectExperimentConfig,
    TileConfig,
    generate_tiles,
    nms_boxes,
    run_small_object_experiment,
)


class _MockBoxes:
    def __init__(self, xyxy, conf, cls) -> None:
        self.xyxy = np.array(xyxy, dtype=np.float32)
        self.conf = np.array(conf, dtype=np.float32)
        self.cls = np.array(cls, dtype=np.float32)

    def __len__(self) -> int:
        return len(self.conf)


class _MockBackend:
    def predict(self, **kwargs):
        return [
            SimpleNamespace(
                boxes=_MockBoxes(
                    xyxy=[[40.0, 30.0, 60.0, 50.0]],
                    conf=[0.80],
                    cls=[COCO_SPORTS_BALL_CLASS_ID],
                )
            )
        ]


def test_generate_tiles_and_nms() -> None:
    tiles = generate_tiles(width=1000, height=600, tile_size=640, overlap=0.20)
    assert len(tiles) >= 2
    for x1, y1, x2, y2 in tiles:
        assert 0 <= x1 < x2 <= 1000
        assert 0 <= y1 < y2 <= 600

    b1 = BallDetectionPrediction(x1=10, y1=10, x2=30, y2=30, confidence=0.9)
    b2 = BallDetectionPrediction(x1=11, y1=11, x2=31, y2=31, confidence=0.7)
    kept = nms_boxes([b1, b2], iou_threshold=0.45)
    assert len(kept) == 1
    assert kept[0].confidence == 0.9


def test_run_small_object_experiment_full_and_tiled(tmp_path: Path) -> None:
    frame = np.zeros((720, 1280, 3), dtype=np.uint8)
    gt_box = NormalizedYOLOBBox.from_xyxy(40.0, 30.0, 60.0, 50.0, img_w=1280, img_h=720)
    gt = [
        BallFrameAnnotation(
            frame_id="f0",
            match_id="m1",
            video_id="v1",
            frame_index=0,
            timestamp_sec=0.0,
            image_path="f0.jpg",
            label_path="f0.txt",
            width=1280,
            height=720,
            category=FrameCategory.POSITIVE,
            annotator_id="ann_1",
            annotations=[BallBoxAnnotation(bbox=gt_box, ball_scale=BallScale.SMALL)],
        )
    ]

    res_full = run_small_object_experiment(
        frames=[("f0", 0, frame)],
        ground_truth=gt,
        config=SmallObjectExperimentConfig(experiment_name="full_640", imgsz=640, use_tiling=False),
        model_backend=_MockBackend(),
        output_dir=tmp_path,
    )
    assert res_full.report.overall.true_positives == 1
    assert res_full.peak_memory_mb >= 0.0
    assert (tmp_path / "full_640.json").exists()

    res_tiled = run_small_object_experiment(
        frames=[("f0", 0, frame)],
        ground_truth=gt,
        config=SmallObjectExperimentConfig(
            experiment_name="tiled_640",
            imgsz=640,
            use_tiling=True,
            tile_config=TileConfig(tile_size=640, overlap=0.20, nms_iou_threshold=0.45),
            sharpen_preprocessing=True,
        ),
        model_backend=_MockBackend(),
        output_dir=tmp_path,
    )
    assert res_tiled.report.overall.num_frames == 1
    assert (tmp_path / "tiled_640.md").exists()
