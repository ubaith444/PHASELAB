"""2.5 Trajectory Processing: smoothing, jump detection, raw & processed preservation."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from phaselab.spatial.transform import PitchPosition


@dataclass
class ProcessedTrajectory:
    """Preserves raw and smoothed pitch trajectories plus jump flags."""

    track_id: str
    frame_indices: list[int]
    raw_xy: np.ndarray       # (N, 2)
    smoothed_xy: np.ndarray  # (N, 2)
    jump_flags: list[bool]


def smooth_ema(xy: np.ndarray, alpha: float = 0.4) -> np.ndarray:
    """Exponential moving average smoothing on (N, 2) coordinates."""
    if len(xy) <= 1:
        return xy.copy()
    out = np.zeros_like(xy, dtype=np.float64)
    out[0] = xy[0]
    for i in range(1, len(xy)):
        out[i] = alpha * xy[i] + (1.0 - alpha) * out[i - 1]
    return out


def process_trajectory(
    positions: list[PitchPosition],
    fps: float = 25.0,
    max_speed_mps: float = 12.5,
    ema_alpha: float = 0.4,
) -> ProcessedTrajectory:
    """Construct trajectory from valid PitchPositions, detect impossible jumps, and smooth."""
    valid = sorted([p for p in positions if p.is_valid and p.x_m is not None and p.y_m is not None], key=lambda p: p.frame_index)
    if not valid:
        tid = positions[0].track_id if positions else "unknown"
        return ProcessedTrajectory(tid, [], np.zeros((0, 2)), np.zeros((0, 2)), [])

    tid = valid[0].track_id
    frames = [p.frame_index for p in valid]
    raw = np.array([[p.x_m, p.y_m] for p in valid], dtype=np.float64)

    jump_flags = [False] * len(valid)
    for i in range(1, len(valid)):
        dt = max(1, frames[i] - frames[i - 1]) / fps
        dist = float(np.linalg.norm(raw[i] - raw[i - 1]))
        if (dist / dt) > max_speed_mps:
            jump_flags[i] = True

    smoothed = smooth_ema(raw, alpha=ema_alpha)
    return ProcessedTrajectory(
        track_id=tid,
        frame_indices=frames,
        raw_xy=raw,
        smoothed_xy=smoothed,
        jump_flags=jump_flags,
    )
