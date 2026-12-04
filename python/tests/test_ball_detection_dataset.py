"""Unit and integration tests for Phase 1.3.1 Football Ball Detection Dataset."""

from __future__ import annotations

from pathlib import Path

import cv2
import numpy as np
import pytest
from pydantic import ValidationError

from phaselab.datasets.ball_detection import (
    BALL_CLASS_ID,
    AnnotationQuality,
    BallBoxAnnotation,
    BallFrameAnnotation,
    BallScale,
    BallVisibility,
    FrameCategory,
    FrameExtractionConfig,
    MotionBlurLevel,
    NormalizedYOLOBBox,
    OcclusionLevel,
    SamplingMode,
    compare_annotations_for_review,
    create_match_separated_splits,
    export_ball_annotation_schema,
    extract_frames_from_video,
    resolve_disagreement,
    validate_ball_dataset,
)


def _make_dummy_video(path: Path, num_frames: int = 12, fps: float = 4.0) -> None:
    fourcc = cv2.VideoWriter_fourcc(*"mp4v")
    writer = cv2.VideoWriter(str(path), fourcc, fps, (160, 120))
    assert writer.isOpened()
    for i in range(num_frames):
        frame = np.full((120, 160, 3), fill_value=(i * 15) % 255, dtype=np.uint8)
        writer.write(frame)
    writer.release()


def test_yolo_bbox_and_schema_constraints() -> None:
    bbox = NormalizedYOLOBBox.from_xyxy(40, 30, 60, 50, img_w=200, img_h=100)
    assert bbox.class_id == BALL_CLASS_ID
    assert pytest.approx(bbox.x_center, abs=1e-5) == 0.25
    assert pytest.approx(bbox.y_center, abs=1e-5) == 0.40
    assert pytest.approx(bbox.width, abs=1e-5) == 0.10
    assert pytest.approx(bbox.height, abs=1e-5) == 0.20

    parsed = NormalizedYOLOBBox.from_yolo_line(bbox.to_yolo_line())
    assert parsed.iou(bbox) == pytest.approx(1.0, abs=1e-5)

    # Forbid non-football class
    with pytest.raises(ValidationError):
        NormalizedYOLOBBox(class_id=1, x_center=0.5, y_center=0.5, width=0.1, height=0.1)

    # Forbid inventing boxes for invisible/uncertain balls
    with pytest.raises(ValidationError):
        BallBoxAnnotation(bbox=bbox, visibility=BallVisibility.INVISIBLE)
    with pytest.raises(ValidationError):
        BallBoxAnnotation(bbox=bbox, visibility=BallVisibility.UNCERTAIN)


def test_frame_category_consistency() -> None:
    bbox = NormalizedYOLOBBox(x_center=0.5, y_center=0.5, width=0.05, height=0.05)
    ann = BallBoxAnnotation(
        bbox=bbox,
        visibility=BallVisibility.VISIBLE,
        occlusion=OcclusionLevel.NONE,
        motion_blur=MotionBlurLevel.LOW,
        ball_scale=BallScale.TINY,
        annotation_quality=AnnotationQuality.HIGH,
    )

    # Positive frame requires >= 1 box
    with pytest.raises(ValidationError):
        BallFrameAnnotation(
            frame_id="m1_v1_f0",
            match_id="m1",
            video_id="v1",
            frame_index=0,
            timestamp_sec=0.0,
            image_path="a.jpg",
            label_path="a.txt",
            width=160,
            height=120,
            category=FrameCategory.POSITIVE,
            annotator_id="ann_1",
            annotations=[],
        )

    # Negative / ignore frames must have 0 boxes
    with pytest.raises(ValidationError):
        BallFrameAnnotation(
            frame_id="m1_v1_f1",
            match_id="m1",
            video_id="v1",
            frame_index=1,
            timestamp_sec=0.25,
            image_path="b.jpg",
            label_path="b.txt",
            width=160,
            height=120,
            category=FrameCategory.NEGATIVE,
            annotator_id="ann_1",
            annotations=[ann],
        )


def test_frame_extraction_and_end_to_end_pipeline(tmp_path: Path) -> None:
    video_path = tmp_path / "raw" / "match_01.mp4"
    video_path.parent.mkdir(parents=True, exist_ok=True)
    _make_dummy_video(video_path, num_frames=12, fps=4.0)

    frames_dir = tmp_path / "frames"
    manifest_path = tmp_path / "metadata" / "extraction.jsonl"
    cfg = FrameExtractionConfig(
        temporal_interval_sec=1.0,  # every 4 frames: 0, 4, 8
        event_timestamps_sec=[0.5],  # frame 2
        event_window_sec=0.0,
        difficult_frame_indices=[11],
        image_ext="jpg",
    )
    extracted = extract_frames_from_video(
        video_path=video_path,
        output_dir=frames_dir,
        match_id="match_01",
        video_id="cam_main",
        config=cfg,
        manifest_path=manifest_path,
    )

    indices = [r.frame_index for r in extracted]
    assert indices == [0, 2, 4, 8, 11]
    assert extracted[1].sampling_mode == SamplingMode.EVENT
    assert extracted[-1].sampling_mode == SamplingMode.DIFFICULT
    assert manifest_path.exists()

    # Create annotations + YOLO label files
    labels_dir = tmp_path / "labels"
    labels_dir.mkdir(parents=True, exist_ok=True)
    records: list[BallFrameAnnotation] = []
    bbox = NormalizedYOLOBBox(x_center=0.5, y_center=0.5, width=0.05, height=0.05)

    for i, ext in enumerate(extracted):
        lbl_path = labels_dir / f"{ext.frame_id}.txt"
        if i % 2 == 0:
            lbl_path.write_text(bbox.to_yolo_line() + "\n", encoding="utf-8")
            rec = BallFrameAnnotation(
                frame_id=ext.frame_id,
                match_id=f"match_0{i + 1}",
                video_id=ext.video_id,
                frame_index=ext.frame_index,
                timestamp_sec=ext.timestamp_sec,
                image_path=ext.image_path,
                label_path=str(lbl_path),
                width=ext.width,
                height=ext.height,
                category=FrameCategory.POSITIVE,
                annotator_id="ann_1",
                annotations=[BallBoxAnnotation(bbox=bbox)],
            )
        else:
            lbl_path.write_text("", encoding="utf-8")
            rec = BallFrameAnnotation(
                frame_id=ext.frame_id,
                match_id=f"match_0{i + 1}",
                video_id=ext.video_id,
                frame_index=ext.frame_index,
                timestamp_sec=ext.timestamp_sec,
                image_path=ext.image_path,
                label_path=str(lbl_path),
                width=ext.width,
                height=ext.height,
                category=FrameCategory.NEGATIVE,
                annotator_id="ann_1",
                annotations=[],
            )
        records.append(rec)

    # Validate dataset QA
    report = validate_ball_dataset(records, check_files=True)
    assert report.passed is True
    assert report.total_frames == 5
    assert report.positive_frames == 3
    assert report.negative_frames == 2
    assert report.total_boxes == 3
    assert "PASSED" in report.to_markdown()

    # Match-separated splits
    split_manifest = create_match_separated_splits(
        records, output_path=tmp_path / "splits" / "splits.json"
    )
    assert split_manifest.leakage_free is True
    assert sum(split_manifest.split_counts.values()) == 5

    # Review & disagreement resolution
    primary = records[0]
    reviewer = primary.model_copy(update={"category": FrameCategory.NEGATIVE, "annotations": []})
    cmp_res = compare_annotations_for_review(primary, reviewer)
    assert cmp_res.agreed is False
    resolved = resolve_disagreement(
        primary,
        resolved_category=FrameCategory.POSITIVE,
        resolved_annotations=primary.annotations,
        reviewer_id="rev_1",
        notes="Confirmed ball visible",
    )
    assert resolved.review_status == "resolved"

    # Schema export
    schema_path = export_ball_annotation_schema(tmp_path / "schema.json")
    assert schema_path.exists()
