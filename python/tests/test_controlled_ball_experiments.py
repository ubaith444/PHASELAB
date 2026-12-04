"""Tests for Phase 1.3.3 Controlled Ball Detection Experiment Suite."""

from __future__ import annotations

import csv
import json
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

from phaselab.datasets.ball_detection import (
    BallBoxAnnotation,
    BallFrameAnnotation,
    BallScale,
    FrameCategory,
    NormalizedYOLOBBox,
)
from phaselab.models.ball_detection import (
    COCO_SPORTS_BALL_CLASS_ID,
    load_experiment_suite_yaml,
    run_controlled_experiment_suite,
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


def test_load_yaml_and_run_controlled_suite(tmp_path: Path) -> None:
    suite_yaml = Path("d:/PHASELAB/experiments/ball_detection/configs/controlled_suite.yaml")
    suite = load_experiment_suite_yaml(suite_yaml)
    assert suite.suite_name == "ball_detection_controlled_v1"
    assert len(suite.experiments) == 3

    # Reproducible experiment_id
    id1 = suite.experiments[0].experiment_id()
    id2 = suite.experiments[0].experiment_id()
    assert id1 == id2 and len(id1) == 12

    frame = np.zeros((720, 1280, 3), dtype=np.uint8)
    gt_box = NormalizedYOLOBBox.from_xyxy(40.0, 30.0, 60.0, 50.0, img_w=1280, img_h=720)
    val_gt = [
        BallFrameAnnotation(
            frame_id="val_f0",
            match_id="m_val",
            video_id="v1",
            frame_index=0,
            timestamp_sec=0.0,
            image_path="val_f0.jpg",
            label_path="val_f0.txt",
            width=1280,
            height=720,
            category=FrameCategory.POSITIVE,
            annotator_id="ann_1",
            annotations=[BallBoxAnnotation(bbox=gt_box, ball_scale=BallScale.SMALL)],
        )
    ]
    test_gt = [
        BallFrameAnnotation(
            frame_id="test_f0",
            match_id="m_test",
            video_id="v1",
            frame_index=0,
            timestamp_sec=0.0,
            image_path="test_f0.jpg",
            label_path="test_f0.txt",
            width=1280,
            height=720,
            category=FrameCategory.POSITIVE,
            annotator_id="ann_1",
            annotations=[BallBoxAnnotation(bbox=gt_box, ball_scale=BallScale.SMALL)],
        )
    ]

    summary = run_controlled_experiment_suite(
        suite_config=suite,
        val_frames=[("val_f0", 0, frame)],
        val_ground_truth=val_gt,
        output_dir=tmp_path,
        test_frames=[("test_f0", 0, frame)],
        test_ground_truth=test_gt,
        model_backend=_MockBackend(),
    )

    assert summary["independent_test_result"] is not None
    results_dir = tmp_path / "results"
    assert (results_dir / "metrics.csv").exists()
    assert (results_dir / "experiment_summary.json").exists()
    assert (results_dir / "comparison_report.md").exists()

    with (results_dir / "metrics.csv").open("r", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    assert len(rows) == 3

    loaded_summary = json.loads((results_dir / "experiment_summary.json").read_text(encoding="utf-8"))
    assert loaded_summary["suite_name"] == "ball_detection_controlled_v1"


def test_load_missing_yaml_raises(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError):
        load_experiment_suite_yaml(tmp_path / "missing.yaml")
