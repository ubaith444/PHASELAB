"""PHASELAB versioned dataset registry, annotations, and exporters (M3-M4)."""

from phaselab.datasets.annotations import (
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
)
from phaselab.datasets.evaluation import (
    TASK_DATASET_IDS,
    EvaluationDatasetManifest,
    EvaluationEntryRecord,
    EvaluationQCReport,
    SplitRatios,
    check_match_leakage,
    generate_match_splits,
)
from phaselab.datasets.exporters import (
    DEFAULT_COCO_CATEGORIES,
    export_coco_detection,
    export_mot_challenge,
)
from phaselab.datasets.manifest import (
    AnnotationStatus,
    DatasetEntryRecord,
    DatasetManifest,
    SplitType,
)

__all__ = [
    "AnnotationObject",
    "AnnotationStatus",
    "BoundingBoxXYXY",
    "DEFAULT_COCO_CATEGORIES",
    "DatasetEntryRecord",
    "DatasetManifest",
    "FrameAnnotationRecord",
    "FrameAnnotationStatus",
    "ObjectType",
    "ReviewStatus",
    "RoleType",
    "SplitRatios",
    "SplitType",
    "TASK_DATASET_IDS",
    "TaskProtocol",
    "TeamSide",
    "VisibilityState",
    "check_match_leakage",
    "export_annotation_json_schema",
    "export_coco_detection",
    "export_mot_challenge",
    "generate_match_splits",
]
