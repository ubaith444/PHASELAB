"""Phase 3.2 & 3.3: Player Intelligence & Team Tactical Structure."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np


@dataclass
class TeamShapeMetrics:
    observed_players: int
    is_valid: bool
    centroid_xy: tuple[float, float] | None
    width_m: float | None
    length_m: float | None
    defensive_line_x_m: float | None
    rejection_reason: str | None = None


def compute_team_shape(
    player_positions_xy: np.ndarray,
    attacking_right: bool = True,
    min_players: int = 7,
) -> TeamShapeMetrics:
    """Compute team centroid, width, length, and defensive line height."""
    n = len(player_positions_xy)
    if n < min_players:
        return TeamShapeMetrics(n, False, None, None, None, None, "insufficient_observed_players")

    cx, cy = float(player_positions_xy[:, 0].mean()), float(player_positions_xy[:, 1].mean())
    length_m = float(player_positions_xy[:, 0].max() - player_positions_xy[:, 0].min())
    width_m = float(player_positions_xy[:, 1].max() - player_positions_xy[:, 1].min())
    def_line = float(player_positions_xy[:, 0].min() if attacking_right else player_positions_xy[:, 0].max())

    return TeamShapeMetrics(
        observed_players=n,
        is_valid=True,
        centroid_xy=(cx, cy),
        width_m=width_m,
        length_m=length_m,
        defensive_line_x_m=def_line,
    )
