"""Public exports for Phase 1.3.8 ball-detection evaluation."""

from phaselab.core.detection.ball.evaluation.matching import (
    MatchResult,
    compute_centre_distance,
    match_prediction_to_gt,
)
from phaselab.core.detection.ball.evaluation.metrics import compute_evaluation_metrics
from phaselab.core.detection.ball.evaluation.report import write_evaluation_reports
from phaselab.core.detection.ball.evaluation.size_analysis import BallSizeGroup, classify_ball_size

__all__ = [
    "BallSizeGroup",
    "MatchResult",
    "classify_ball_size",
    "compute_centre_distance",
    "compute_evaluation_metrics",
    "match_prediction_to_gt",
    "write_evaluation_reports",
]
