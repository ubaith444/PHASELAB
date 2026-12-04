"""PHASELAB Phase 2: Spatial Intelligence."""

from phaselab.spatial.calibration import CalibrationRecord, estimate_homography
from phaselab.spatial.camera_monitor import CalibrationInterval, detect_shot_transition
from phaselab.spatial.metrics import SpatialMetrics, compute_pitch_heatmap, compute_spatial_metrics
from phaselab.spatial.pitch import (
    PITCH_LENGTH_M,
    PITCH_WIDTH_M,
    STANDARD_PITCH_KEYPOINTS_M,
    PitchKeypointAnnotation,
)
from phaselab.spatial.reid import IdentityProposal, cosine_similarity, propose_track_reid
from phaselab.spatial.trajectory import ProcessedTrajectory, process_trajectory
from phaselab.spatial.transform import (
    PitchPosition,
    batch_homography_transform,
    estimate_ground_contact,
    transform_player_position,
)

__all__ = [
    "CalibrationInterval",
    "CalibrationRecord",
    "IdentityProposal",
    "PITCH_LENGTH_M",
    "PITCH_WIDTH_M",
    "PitchKeypointAnnotation",
    "PitchPosition",
    "ProcessedTrajectory",
    "STANDARD_PITCH_KEYPOINTS_M",
    "SpatialMetrics",
    "batch_homography_transform",
    "compute_pitch_heatmap",
    "compute_spatial_metrics",
    "cosine_similarity",
    "detect_shot_transition",
    "estimate_ground_contact",
    "estimate_homography",
    "process_trajectory",
    "propose_track_reid",
    "transform_player_position",
]
