"""Phase 3.5: Ball Possession & Passing Intelligence."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

import numpy as np


class PossessionState(str, Enum):
    CONTROLLED = "CONTROLLED"
    CONTESTED = "CONTESTED"
    LOOSE = "LOOSE"
    UNKNOWN = "UNKNOWN"


@dataclass
class PossessionEstimate:
    state: PossessionState
    controlling_track_id: str | None
    nearest_distance_m: float | None


def estimate_possession_state(
    ball_xy: tuple[float, float] | None,
    player_xy_by_track: dict[str, tuple[float, float]],
    control_radius_m: float = 2.0,
) -> PossessionEstimate:
    """Estimate possession state without fabricating missing ball observations."""
    if ball_xy is None or not player_xy_by_track:
        return PossessionEstimate(PossessionState.UNKNOWN, None, None)

    dists = {
        tid: float(np.hypot(px - ball_xy[0], py - ball_xy[1]))
        for tid, (px, py) in player_xy_by_track.items()
    }
    sorted_tids = sorted(dists, key=lambda k: dists[k])
    nearest_tid = sorted_tids[0]
    d1 = dists[nearest_tid]

    if d1 > control_radius_m:
        return PossessionEstimate(PossessionState.LOOSE, None, d1)
    if len(sorted_tids) >= 2 and dists[sorted_tids[1]] <= control_radius_m:
        return PossessionEstimate(PossessionState.CONTESTED, None, d1)
    return PossessionEstimate(PossessionState.CONTROLLED, nearest_tid, d1)
