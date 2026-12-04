"""Phase 1.3.1 Football Ball Detection Dataset Preparation."""

from phaselab.datasets.ball_detection.chennaiyin import (
    CameraType,
    ChennaiyinIngestedVideo,
    ChennaiyinMatchRecord,
    HomeAway,
    PermissionStatus,
    ingest_chennaiyin_video,
)
from phaselab.datasets.ball_detection.frame_extractor import (
    ExtractedFrameRecord,
    FrameExtractionConfig,
    SamplingMode,
    extract_frames_from_video,
)
from phaselab.datasets.ball_detection.ingestor import (
    IngestedVideoRecord,
    compute_sha256,
    ingest_football_video,
)
from phaselab.datasets.ball_detection.pipeline import (
    export_yolo_data_yaml,
    load_annotations_jsonl,
    run_dataset_audit,
    save_annotations_jsonl,
)
from phaselab.datasets.ball_detection.qa import (
    BallDatasetValidationReport,
    ReviewComparisonResult,
    compare_annotations_for_review,
    resolve_disagreement,
    validate_ball_dataset,
)
from phaselab.datasets.ball_detection.schema import (
    BALL_CLASS_ID,
    BALL_CLASS_NAME,
    AnnotationQuality,
    BallBoxAnnotation,
    BallFrameAnnotation,
    BallScale,
    BallVisibility,
    FrameCategory,
    MotionBlurLevel,
    NormalizedYOLOBBox,
    OcclusionLevel,
    export_ball_annotation_schema,
)
from phaselab.datasets.ball_detection.splitter import (
    BallDatasetSplitManifest,
    create_match_separated_splits,
)

__all__ = [
    "AnnotationQuality",
    "BALL_CLASS_ID",
    "BALL_CLASS_NAME",
    "BallBoxAnnotation",
    "BallDatasetSplitManifest",
    "BallDatasetValidationReport",
    "BallFrameAnnotation",
    "BallScale",
    "BallVisibility",
    "CameraType",
    "ChennaiyinIngestedVideo",
    "ChennaiyinMatchRecord",
    "ExtractedFrameRecord",
    "FrameCategory",
    "FrameExtractionConfig",
    "HomeAway",
    "IngestedVideoRecord",
    "MotionBlurLevel",
    "NormalizedYOLOBBox",
    "OcclusionLevel",
    "PermissionStatus",
    "ReviewComparisonResult",
    "SamplingMode",
    "compare_annotations_for_review",
    "compute_sha256",
    "create_match_separated_splits",
    "export_ball_annotation_schema",
    "export_yolo_data_yaml",
    "extract_frames_from_video",
    "ingest_chennaiyin_video",
    "ingest_football_video",
    "load_annotations_jsonl",
    "resolve_disagreement",
    "run_dataset_audit",
    "save_annotations_jsonl",
    "validate_ball_dataset",
]
