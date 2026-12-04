"""COCO detection and MOTChallenge tracking export adapters (M4)."""

from __future__ import annotations

from typing import Any

from phaselab.datasets.annotations import FrameAnnotationRecord, ObjectType

DEFAULT_COCO_CATEGORIES: dict[ObjectType, int] = {
    ObjectType.PLAYER: 1,
    ObjectType.BALL: 2,
    ObjectType.PERSON: 3,
}


def export_coco_detection(
    frames: list[FrameAnnotationRecord],
    category_map: dict[ObjectType, int] | None = None,
) -> dict[str, Any]:
    """Export FrameAnnotationRecords to COCO object detection format."""
    cats = category_map or DEFAULT_COCO_CATEGORIES
    images: list[dict[str, Any]] = []
    annotations: list[dict[str, Any]] = []
    ann_id = 1

    for img_id, frame in enumerate(frames, start=1):
        images.append(
            {
                "id": img_id,
                "file_name": f"{frame.video_id}_frame_{frame.frame_index:06d}.jpg",
                "width": frame.frame_width,
                "height": frame.frame_height,
                "match_id": frame.match_id,
                "video_id": frame.video_id,
                "camera_id": frame.camera_id,
                "frame_index": frame.frame_index,
            }
        )
        for obj in frame.objects:
            if obj.object_type not in cats:
                continue
            x, y, w, h = obj.bbox.to_xywh()
            annotations.append(
                {
                    "id": ann_id,
                    "image_id": img_id,
                    "category_id": cats[obj.object_type],
                    "bbox": [round(x, 2), round(y, 2), round(w, 2), round(h, 2)],
                    "area": round(w * h, 2),
                    "iscrowd": 0,
                }
            )
            ann_id += 1

    categories = [
        {"id": cid, "name": obj_type.value}
        for obj_type, cid in sorted(cats.items(), key=lambda kv: kv[1])
    ]
    return {"images": images, "annotations": annotations, "categories": categories}


def export_mot_challenge(frames: list[FrameAnnotationRecord]) -> list[str]:
    """Export tracked objects to MOTChallenge CSV lines (1-based frame index)."""
    lines: list[str] = []
    for frame in frames:
        mot_frame = frame.frame_index + 1
        for obj in frame.objects:
            if obj.track_id is None:
                continue
            x, y, w, h = obj.bbox.to_xywh()
            lines.append(
                f"{mot_frame},{obj.track_id},{x:.2f},{y:.2f},{w:.2f},{h:.2f},1,-1,-1,-1"
            )
    return lines
