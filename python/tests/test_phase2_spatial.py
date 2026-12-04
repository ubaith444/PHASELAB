"""Unit and integration tests for Phase 2 Spatial Intelligence (2.1-2.8)."""

import numpy as np

from phaselab.spatial.calibration import estimate_homography
from phaselab.spatial.camera_monitor import detect_shot_transition
from phaselab.spatial.metrics import compute_pitch_heatmap, compute_spatial_metrics
from phaselab.spatial.pitch import STANDARD_PITCH_KEYPOINTS_M, PitchKeypointAnnotation
from phaselab.spatial.reid import propose_track_reid
from phaselab.spatial.trajectory import process_trajectory
from phaselab.spatial.transform import (
    batch_homography_transform,
    batch_homography_transform_numpy,
    transform_player_position,
)


def test_calibration_transform_trajectory_and_metrics() -> None:
    # Build synthetic 10px-per-meter image-to-pitch correspondence
    kps = [
        PitchKeypointAnnotation(keypoint_name=name, image_x=x * 10.0, image_y=y * 10.0)
        for name, (x, y) in list(STANDARD_PITCH_KEYPOINTS_M.items())[:8]
    ]
    cal = estimate_homography(kps, frame_index=0)
    assert cal.is_valid is True
    assert cal.inlier_count >= 4
    assert cal.reprojection_error_m is not None and cal.reprojection_error_m < 0.05

    # Invalid calibration when < 4 keypoints
    bad_cal = estimate_homography(kps[:2], frame_index=1)
    assert bad_cal.is_valid is False
    pos_bad = transform_player_position("trk_1", 1, (100, 100, 120, 200), 0.9, bad_cal)
    assert pos_bad.is_valid is False

    # Transform 10 frames of player running 0.2m/frame -> 5.0 m/s @ 25fps
    positions = [
        transform_player_position("trk_1", f, (100 + f * 2 - 10, 200, 100 + f * 2 + 10, 300), 0.95, cal)
        for f in range(10)
    ]
    assert all(p.is_valid for p in positions)
    traj = process_trajectory(positions, fps=25.0)
    assert not any(traj.jump_flags)
    metrics = compute_spatial_metrics(traj, fps=25.0)
    assert metrics.total_distance_m > 0.0
    heatmap = compute_pitch_heatmap(traj.smoothed_xy)
    assert heatmap.sum() == 10.0


def test_shot_transition_reid_and_rust_equivalence() -> None:
    f1 = np.full((64, 64, 3), [0, 0, 255], dtype=np.uint8)
    f2 = np.full((64, 64, 3), [255, 0, 0], dtype=np.uint8)
    assert detect_shot_transition(f1, f1) is False
    assert detect_shot_transition(f1, f2) is True

    emb1 = np.array([1.0, 0.0, 0.0], dtype=np.float32)
    emb2 = np.array([0.95, 0.1, 0.0], dtype=np.float32)
    prop = propose_track_reid("t1", emb1, (10.0, 10.0), "t2", emb2, (12.0, 10.0), gap_seconds=1.0)
    assert prop.combined_score > 0.8

    pts = np.random.default_rng(42).uniform(0, 1000, size=(100, 2))
    H = np.array([[0.1, 0.0, 0.0], [0.0, 0.1, 0.0], [0.0, 0.0, 1.0]], dtype=np.float64)
    out_np = batch_homography_transform_numpy(pts, H)
    out_rs = batch_homography_transform(pts, H, use_rust=True)
    assert np.allclose(out_np, out_rs, atol=1e-12)
