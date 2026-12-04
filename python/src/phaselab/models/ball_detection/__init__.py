"""Phase 1.3.2 Pretrained Sports-Ball Detector Baseline."""

from phaselab.models.ball_detection.baseline_runner import (
    FailureCategory,
    FailureSummary,
    categorize_failures,
    compare_ball_baselines,
    save_predictions_jsonl,
)
from phaselab.models.ball_detection.detector import (
    BallDetectorConfig,
    PretrainedBallDetector,
    export_annotated_video,
)
from phaselab.models.ball_detection.evaluator import evaluate_ball_predictions
from phaselab.models.ball_detection.experiment_suite import (
    ControlledExperimentSuiteConfig,
    ExperimentCategory,
    ExperimentSpec,
    load_experiment_suite_yaml,
    run_controlled_experiment_suite,
)
from phaselab.models.ball_detection.integration import (
    BallDetectionPipeline,
    BallDetectionStatus,
    BallVisibilityState,
    IntegratedBallBox,
    IntegratedBallFrameResult,
    clamp_and_center_box,
    run_video_ball_detection,
)
from phaselab.models.ball_detection.schema import (
    COCO_SPORTS_BALL_CLASS_ID,
    COCO_SPORTS_BALL_CLASS_NAME,
    BallDetectionPrediction,
    BallEvaluationReport,
    BallFramePrediction,
    BallSliceMetrics,
)
from phaselab.models.ball_detection.small_object_experiments import (
    SmallObjectExperimentConfig,
    SmallObjectExperimentResult,
    apply_small_object_preprocessing,
    run_small_object_experiment,
)
from phaselab.models.ball_detection.tiling import (
    TileConfig,
    TiledBallDetector,
    generate_tiles,
    nms_boxes,
)
from phaselab.models.ball_detection.trainer import (
    BallTrainingConfig,
    BallTrainingResult,
    train_ball_detector,
)

__all__ = [
    "BallDetectionPipeline",
    "BallDetectionPrediction",
    "BallDetectionStatus",
    "BallDetectorConfig",
    "BallEvaluationReport",
    "BallFramePrediction",
    "BallSliceMetrics",
    "BallTrainingConfig",
    "BallTrainingResult",
    "BallVisibilityState",
    "COCO_SPORTS_BALL_CLASS_ID",
    "COCO_SPORTS_BALL_CLASS_NAME",
    "ControlledExperimentSuiteConfig",
    "ExperimentCategory",
    "ExperimentSpec",
    "FailureCategory",
    "FailureSummary",
    "IntegratedBallBox",
    "IntegratedBallFrameResult",
    "PretrainedBallDetector",
    "SmallObjectExperimentConfig",
    "SmallObjectExperimentResult",
    "TileConfig",
    "TiledBallDetector",
    "apply_small_object_preprocessing",
    "categorize_failures",
    "clamp_and_center_box",
    "compare_ball_baselines",
    "evaluate_ball_predictions",
    "export_annotated_video",
    "generate_tiles",
    "load_experiment_suite_yaml",
    "nms_boxes",
    "run_controlled_experiment_suite",
    "run_small_object_experiment",
    "run_video_ball_detection",
    "save_predictions_jsonl",
    "train_ball_detector",
]
