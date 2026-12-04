"""Phase 4.1: Football Event Recognition taxonomy, schemas, baseline classifier, and evaluator."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

import numpy as np
from pydantic import BaseModel, Field


class EventType(str, Enum):
    PASS = "PASS"
    SHOT = "SHOT"
    TACKLE = "TACKLE"
    INTERCEPTION = "INTERCEPTION"
    FOUL = "FOUL"
    CORNER = "CORNER"
    CROSS = "CROSS"
    RECOVERY = "RECOVERY"
    GOAL = "GOAL"
    ATTACKING_TRANSITION = "ATTACKING_TRANSITION"
    DEFENSIVE_TRANSITION = "DEFENSIVE_TRANSITION"
    UNKNOWN = "UNKNOWN"


class EventAnnotation(BaseModel):
    event_id: str = Field(min_length=1)
    match_id: str = Field(min_length=1)
    event_type: EventType
    start_ms: float = Field(ge=0.0)
    occurrence_ms: float = Field(ge=0.0)
    end_ms: float = Field(ge=0.0)
    team_affiliation: str = "UNKNOWN"
    track_id: str | None = None


@dataclass(frozen=True)
class EventWindowFeatures:
    ball_speed_mps: float
    ball_delta_x_m: float
    nearest_player_dist_m: float
    possession_changed: bool
    in_penalty_box: bool
    is_corner_zone: bool


def classify_event_baseline(feat: EventWindowFeatures) -> tuple[EventType, float]:
    """Deterministic spatial-temporal baseline classifier for football events."""
    if feat.is_corner_zone and feat.ball_speed_mps > 8.0:
        return EventType.CORNER, 0.78
    if feat.in_penalty_box and feat.ball_speed_mps >= 15.0 and feat.ball_delta_x_m > 3.0:
        return EventType.SHOT, 0.80
    if feat.possession_changed and feat.nearest_player_dist_m <= 1.8 and feat.ball_speed_mps < 8.0:
        return EventType.INTERCEPTION, 0.72
    if not feat.possession_changed and feat.ball_speed_mps >= 6.0 and feat.nearest_player_dist_m <= 2.5:
        return EventType.PASS, 0.75
    return EventType.UNKNOWN, 0.40


def evaluate_event_classification(
    y_true: list[EventType],
    y_pred: list[EventType],
) -> dict[str, dict[str, float]]:
    """Compute per-class precision, recall, and F1."""
    labels = sorted({e.value for e in y_true} | {e.value for e in y_pred})
    metrics: dict[str, dict[str, float]] = {}
    for lbl in labels:
        tp = sum(1 for t, p in zip(y_true, y_pred) if t.value == lbl and p.value == lbl)
        fp = sum(1 for t, p in zip(y_true, y_pred) if t.value != lbl and p.value == lbl)
        fn = sum(1 for t, p in zip(y_true, y_pred) if t.value == lbl and p.value != lbl)
        prec = tp / (tp + fp) if (tp + fp) > 0 else 0.0
        rec = tp / (tp + fn) if (tp + fn) > 0 else 0.0
        f1 = (2 * prec * rec / (prec + rec)) if (prec + rec) > 0 else 0.0
        metrics[lbl] = {"precision": prec, "recall": rec, "f1": f1}
    return metrics
