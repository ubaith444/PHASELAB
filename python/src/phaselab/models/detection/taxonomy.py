"""Strict, extensible detection taxonomy for Phase 1.2 player detection."""

from __future__ import annotations

from enum import IntEnum, StrEnum


class DetectionClassId(IntEnum):
    """Stable numeric class IDs aligned with COCO person=0 for Phase 1.2."""

    PERSON = 0


class DetectionClassName(StrEnum):
    """Canonical class names for Phase 1.2 detection outputs."""

    PERSON = "person"


class VisibilityState(StrEnum):
    """Annotation visibility/occlusion states for ground-truth labels."""

    VISIBLE = "visible"
    PARTIALLY_OCCLUDED = "partially_occluded"
    HEAVILY_OCCLUDED = "heavily_occluded"
    UNKNOWN = "unknown"


# Phase 1.2 scope: only COCO class 0 (person) is active.
# Ball (COCO 32: sports ball) is explicitly excluded and deferred to Phase 1.3.
ACTIVE_CLASS_IDS: tuple[int, ...] = (DetectionClassId.PERSON.value,)
EXCLUDED_COCO_CLASSES: dict[int, str] = {
    32: "ball (deferred to Phase 1.3)",
}

CLASS_ID_TO_NAME: dict[int, DetectionClassName] = {
    DetectionClassId.PERSON.value: DetectionClassName.PERSON,
}


def validate_detection_class(class_id: int, class_name: str) -> DetectionClassName:
    """Validate that (class_id, class_name) belongs to the active Phase 1.2 taxonomy."""
    if class_id in EXCLUDED_COCO_CLASSES:
        raise ValueError(
            f"Class ID {class_id} is excluded in Phase 1.2: {EXCLUDED_COCO_CLASSES[class_id]}"
        )
    expected_name = CLASS_ID_TO_NAME.get(class_id)
    if expected_name is None:
        raise ValueError(f"Unsupported detection class_id: {class_id}")
    if class_name != expected_name.value:
        raise ValueError(
            f"Class name '{class_name}' does not match class_id {class_id} ('{expected_name.value}')"
        )
    return expected_name


def is_active_class(class_id: int) -> bool:
    """Return True if class_id is active in Phase 1.2."""
    return class_id in CLASS_ID_TO_NAME
