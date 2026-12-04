"""Modules 8.6 & 8.7: Temporal Sequence Reasoning & Multi-Camera Fusion (with single-cam fallback)."""

from __future__ import annotations

import numpy as np


def classify_match_phase_sequence(team_centroids_x: list[float], attacking_right: bool = True) -> str:
    """Classify match phase from a temporal sequence of team centroid X positions."""
    if len(team_centroids_x) < 2:
        return "UNKNOWN"
    delta = team_centroids_x[-1] - team_centroids_x[0]
    if not attacking_right:
        delta = -delta
    if delta > 5.0:
        return "ATTACKING_TRANSITION"
    if delta < -5.0:
        return "DEFENSIVE_TRANSITION"
    return "ESTABLISHED_PHASE"


def fuse_multicamera_positions(
    observations: list[tuple[str, tuple[float, float], float]],
) -> tuple[tuple[float, float] | None, str]:
    """Confidence-weighted multi-camera fusion with automatic single-camera fallback."""
    if not observations:
        return None, "UNAVAILABLE"
    if len(observations) == 1:
        return observations[0][1], "SINGLE_CAMERA_FALLBACK"

    weights = np.array([max(1e-3, obs[2]) for obs in observations], dtype=np.float64)
    pts = np.array([obs[1] for obs in observations], dtype=np.float64)
    fused = (pts * weights[:, None]).sum(axis=0) / weights.sum()
    return (float(fused[0]), float(fused[1])), "MULTI_CAMERA_FUSED"
