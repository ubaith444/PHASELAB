"""2.7 Spatial Performance Calculations: distance, speed, acceleration, heatmaps."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from phaselab.spatial.pitch import PITCH_LENGTH_M, PITCH_WIDTH_M
from phaselab.spatial.trajectory import ProcessedTrajectory


@dataclass
class SpatialMetrics:
    """Metric spatial performance summary for a calibrated trajectory."""

    track_id: str
    total_distance_m: float
    net_displacement_m: float
    avg_speed_mps: float
    peak_speed_mps: float
    peak_accel_mps2: float


def compute_spatial_metrics(traj: ProcessedTrajectory, fps: float = 25.0) -> SpatialMetrics:
    """Compute distance, speed, and acceleration from calibrated smoothed trajectory."""
    n = len(traj.frame_indices)
    if n < 2:
        return SpatialMetrics(traj.track_id, 0.0, 0.0, 0.0, 0.0, 0.0)

    xy = traj.smoothed_xy
    frames = traj.frame_indices
    dts = np.array([max(1, frames[i] - frames[i - 1]) / fps for i in range(1, n)], dtype=np.float64)
    diffs = np.linalg.norm(xy[1:] - xy[:-1], axis=1)
    speeds = diffs / dts

    total_dist = float(diffs.sum())
    net_disp = float(np.linalg.norm(xy[-1] - xy[0]))
    total_time = float(dts.sum())
    avg_speed = total_dist / total_time if total_time > 0 else 0.0
    peak_speed = float(speeds.max()) if len(speeds) > 0 else 0.0

    if len(speeds) >= 2:
        accels = np.abs(np.diff(speeds) / dts[1:])
        peak_accel = float(accels.max())
    else:
        peak_accel = 0.0

    return SpatialMetrics(
        track_id=traj.track_id,
        total_distance_m=total_dist,
        net_displacement_m=net_disp,
        avg_speed_mps=avg_speed,
        peak_speed_mps=peak_speed,
        peak_accel_mps2=peak_accel,
    )


def compute_pitch_heatmap(
    xy: np.ndarray,
    bins_x: int = 21,
    bins_y: int = 14,
) -> np.ndarray:
    """Compute 2D pitch occupation heatmap over [0, 105] x [0, 68] meters."""
    if len(xy) == 0:
        return np.zeros((bins_y, bins_x), dtype=np.float64)
    hist, _, _ = np.histogram2d(
        xy[:, 1],
        xy[:, 0],
        bins=[bins_y, bins_x],
        range=[[0.0, PITCH_WIDTH_M], [0.0, PITCH_LENGTH_M]],
    )
    return hist.astype(np.float64)
