"""Phase 4.2: Temporal Action Classification and timestamp estimation."""

from __future__ import annotations

from pydantic import BaseModel, Field

from phaselab.intelligence.events import EventType


class TemporalActionPrediction(BaseModel):
    action_id: str = Field(min_length=1)
    event_type: EventType
    start_ms: float = Field(ge=0.0)
    occurrence_ms: float = Field(ge=0.0)
    end_ms: float = Field(ge=0.0)
    confidence: float = Field(ge=0.0, le=1.0)


def resolve_overlapping_actions(
    predictions: list[TemporalActionPrediction],
    min_gap_ms: float = 200.0,
) -> list[TemporalActionPrediction]:
    """Suppress overlapping lower-confidence predictions of the same event type."""
    ordered = sorted(predictions, key=lambda p: -p.confidence)
    kept: list[TemporalActionPrediction] = []
    for cand in ordered:
        overlaps = any(
            k.event_type == cand.event_type
            and not (cand.end_ms + min_gap_ms < k.start_ms or cand.start_ms > k.end_ms + min_gap_ms)
            for k in kept
        )
        if not overlaps:
            kept.append(cand)
    return sorted(kept, key=lambda p: p.occurrence_ms)


def temporal_localization_error_ms(pred_ms: float, gt_ms: float) -> float:
    return abs(pred_ms - gt_ms)
