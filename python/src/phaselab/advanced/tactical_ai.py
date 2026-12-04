"""Modules 8.3 & 8.4: Advanced Tactical Recognition & Opponent Behaviour Modelling."""

from __future__ import annotations

import numpy as np
from pydantic import BaseModel, Field


class OverloadDetection(BaseModel):
    zone: str  # LEFT_HALFSPACE / CENTRAL / RIGHT_HALFSPACE
    attacking_count: int
    defending_count: int
    is_overload: bool


class OpponentTendencyProfile(BaseModel):
    opponent_team_id: str
    observed_avg_def_line_m: float
    observed_avg_width_m: float
    predicted_pressing_style: str
    confidence: float = Field(ge=0.0, le=1.0)


def detect_channel_overload(
    attacking_xy: np.ndarray,
    defending_xy: np.ndarray,
) -> list[OverloadDetection]:
    """Detect central/wide numerical overloads across pitch width [0, 68]m."""
    zones = [("LEFT_WIDE", 0.0, 22.6), ("CENTRAL", 22.6, 45.4), ("RIGHT_WIDE", 45.4, 68.0)]
    results: list[OverloadDetection] = []
    for name, y_min, y_max in zones:
        att_n = int(((attacking_xy[:, 1] >= y_min) & (attacking_xy[:, 1] < y_max)).sum()) if len(attacking_xy) else 0
        def_n = int(((defending_xy[:, 1] >= y_min) & (defending_xy[:, 1] < y_max)).sum()) if len(defending_xy) else 0
        results.append(OverloadDetection(zone=name, attacking_count=att_n, defending_count=def_n, is_overload=att_n > def_n))
    return results


def build_opponent_profile(
    opponent_team_id: str,
    def_lines_m: list[float],
    widths_m: list[float],
) -> OpponentTendencyProfile:
    avg_line = float(np.mean(def_lines_m)) if def_lines_m else 0.0
    avg_width = float(np.mean(widths_m)) if widths_m else 0.0
    style = "HIGH_PRESS" if avg_line >= 42.0 else "MID_LOW_BLOCK"
    return OpponentTendencyProfile(
        opponent_team_id=opponent_team_id,
        observed_avg_def_line_m=avg_line,
        observed_avg_width_m=avg_width,
        predicted_pressing_style=style,
        confidence=0.75 if len(def_lines_m) >= 3 else 0.40,
    )
