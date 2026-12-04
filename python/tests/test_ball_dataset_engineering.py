"""Automated tests for Phase 1.3.3 Dataset Engineering & Validation."""

from __future__ import annotations

from pathlib import Path

import cv2
import numpy as np
import yaml

from phaselab.datasets.ball_detection import (
    BallBoxAnnotation,
    BallFrameAnnotation,
    FrameCategory,
    NormalizedYOLOBBox,
    compute_sha256,
    export_yolo_data_yaml,
    ingest_football_video,
    load_annotations_jsonl,
    run_dataset_audit,
    save_annotations_jsonl,
)


def _create_test_video(path: Path, num_frames: int = 8, fps: float = 4.0) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fourcc = cv2.VideoWriter_fourcc(*"mp4v")
    writer = cv2.VideoWriter(str(path), fourcc, fps, (160, 120))
    assert writer.isOpened()
    for _ in range(num_frames):
        writer.write(np.zeros((120, 160, 3), dtype=np.uint8))
    writer.release()


def test_video_ingestion_and_immutability(tmp_path: Path) -> None:
    vid = tmp_path / "raw" / "match_a.mp4"
    _create_test_video(vid, num_frames=8, fps=4.0)
    before_hash = compute_sha256(vid)
    manifest = tmp_path / "metadata" / "videos.jsonl"

    rec = ingest_football_video(
        video_path=vid,
        match_id="match_a",
        video_id="cam_1",
        source="licensed_broadcaster",
        license_name="CC-BY-4.0",
        manifest_path=manifest,
    )
    assert rec.sha256 == before_hash
    assert rec.width == 160
    assert rec.height == 120
    assert rec.frame_count == 8
    assert rec.duration_sec == 2.0
    assert manifest.exists()


def test_jsonl_persistence_yolo_yaml_and_audit(tmp_path: Path) -> None:
    img_path = tmp_path / "frames" / "m1_f0.jpg"
    lbl_path = tmp_path / "labels" / "m1_f0.txt"
    img_path.parent.mkdir(parents=True, exist_ok=True)
    lbl_path.parent.mkdir(parents=True, exist_ok=True)
    cv2.imwrite(str(img_path), np.zeros((120, 160, 3), dtype=np.uint8))

    bbox = NormalizedYOLOBBox(x_center=0.5, y_center=0.5, width=0.05, height=0.05)
    lbl_path.write_text(bbox.to_yolo_line() + "\n", encoding="utf-8")

    rec = BallFrameAnnotation(
        frame_id="m1_v1_f0",
        match_id="m1",
        video_id="v1",
        frame_index=0,
        timestamp_sec=0.0,
        image_path=str(img_path),
        label_path=str(lbl_path),
        width=160,
        height=120,
        category=FrameCategory.POSITIVE,
        annotator_id="ann_1",
        annotations=[BallBoxAnnotation(bbox=bbox)],
    )

    jsonl_path = tmp_path / "annotations" / "annotations.jsonl"
    save_annotations_jsonl([rec], jsonl_path)
    loaded = load_annotations_jsonl(jsonl_path)
    assert len(loaded) == 1
    assert loaded[0].frame_id == "m1_v1_f0"

    data_yaml = export_yolo_data_yaml(tmp_path, tmp_path / "data.yaml", dataset_version="1.0.0")
    parsed_yaml = yaml.safe_load(data_yaml.read_text(encoding="utf-8"))
    assert parsed_yaml["nc"] == 1
    assert parsed_yaml["names"][0] == "football"

    report, split_manifest = run_dataset_audit(
        records=loaded,
        reports_dir=tmp_path / "reports",
        splits_path=tmp_path / "splits" / "splits.json",
        dataset_version="1.0.0",
        check_files=True,
    )
    assert report.passed is True
    assert split_manifest.leakage_free is True
    assert (tmp_path / "reports" / "validation_v1.0.0.json").exists()
    assert (tmp_path / "reports" / "validation_v1.0.0.md").exists()
