"""Tests for Phase 1.0 M4: Canonical annotation schema, JSON Schema, and COCO/MOT exports."""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from phaselab.datasets import (
    AnnotationObject,
    BoundingBoxXYXY,
    FrameAnnotationRecord,
    FrameAnnotationStatus,
    ObjectType,
    ReviewStatus,
    RoleType,
    TaskProtocol,
    TeamSide,
    VisibilityState,
    export_annotation_json_schema,
    export_coco_detection,
    export_mot_challenge,
)


def test_bbox_xyxy_and_frame_boundaries() -> None:
    box = BoundingBoxXYXY(x1=10.0, y1=20.0, x2=110.0, y2=220.0)
    assert box.to_xywh() == (10.0, 20.0, 100.0, 200.0)

    with pytest.raises(ValidationError):
        BoundingBoxXYXY(x1=50.0, y1=10.0, x2=50.0, y2=20.0)

    with pytest.raises(ValidationError, match="exceeds frame"):
        FrameAnnotationRecord(
            task_protocol=TaskProtocol.PLAYER_DETECTION,
            match_id="m_001",
            video_id="v_001",
            camera_id="c_001",
            frame_index=0,
            pts=0.0,
            timebase="1/25",
            frame_width=1920,
            frame_height=1080,
            frame_status=FrameAnnotationStatus.ANNOTATED,
            objects=[
                AnnotationObject(
                    annotation_id="ann_1",
                    object_type=ObjectType.PLAYER,
                    bbox=BoundingBoxXYXY(x1=1900.0, y1=100.0, x2=1950.0, y2=200.0),
                )
            ],
        )


def test_unannotated_vs_reviewed_empty() -> None:
    empty_ok = FrameAnnotationRecord(
        task_protocol=TaskProtocol.BALL_DETECTION,
        match_id="m_001",
        video_id="v_001",
        camera_id="c_001",
        frame_index=5,
        pts=0.2,
        timebase="1/25",
        frame_width=1920,
        frame_height=1080,
        frame_status=FrameAnnotationStatus.REVIEWED_EMPTY,
        objects=[],
    )
    assert empty_ok.frame_status == FrameAnnotationStatus.REVIEWED_EMPTY

    with pytest.raises(ValidationError, match="REVIEWED_EMPTY"):
        FrameAnnotationRecord(
            task_protocol=TaskProtocol.BALL_DETECTION,
            match_id="m_001",
            video_id="v_001",
            camera_id="c_001",
            frame_index=5,
            pts=0.2,
            timebase="1/25",
            frame_width=1920,
            frame_height=1080,
            frame_status=FrameAnnotationStatus.REVIEWED_EMPTY,
            objects=[
                AnnotationObject(
                    annotation_id="ann_1",
                    object_type=ObjectType.BALL,
                    bbox=BoundingBoxXYXY(x1=10.0, y1=10.0, x2=20.0, y2=20.0),
                )
            ],
        )


def test_json_schema_and_coco_mot_exports() -> None:
    schema = export_annotation_json_schema()
    assert schema["title"] == "FrameAnnotationRecord"

    frame = FrameAnnotationRecord(
        task_protocol=TaskProtocol.PLAYER_TRACKING,
        match_id="m_001",
        video_id="v_001",
        camera_id="c_001",
        frame_index=0,
        pts=0.0,
        timebase="1/25",
        frame_width=1920,
        frame_height=1080,
        frame_status=FrameAnnotationStatus.ANNOTATED,
        objects=[
            AnnotationObject(
                annotation_id="ann_1",
                object_type=ObjectType.PLAYER,
                role=RoleType.GOALKEEPER,
                team=TeamSide.HOME,
                bbox=BoundingBoxXYXY(x1=100.0, y1=200.0, x2=150.0, y2=320.0),
                visibility=VisibilityState.VISIBLE,
                review_status=ReviewStatus.APPROVED,
                track_id=7,
            ),
            AnnotationObject(
                annotation_id="ann_2",
                object_type=ObjectType.BALL,
                bbox=BoundingBoxXYXY(x1=500.0, y1=600.0, x2=520.0, y2=620.0),
                track_id=None,
            ),
        ],
    )

    coco = export_coco_detection([frame])
    assert len(coco["images"]) == 1
    assert len(coco["annotations"]) == 2
    assert coco["annotations"][0]["bbox"] == [100.0, 200.0, 50.0, 120.0]

    mot = export_mot_challenge([frame])
    assert len(mot) == 1
    assert mot[0] == "1,7,100.00,200.00,50.00,120.00,1,-1,-1,-1"
