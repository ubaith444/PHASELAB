"""Phase 3.6: Football Performance Reporting."""

from __future__ import annotations

from pydantic import BaseModel, Field

from phaselab.analytics.evidence import AnalyticalResult


class PlayerPerformanceReport(BaseModel):
    track_id: str
    metrics: dict[str, AnalyticalResult] = Field(default_factory=dict)
    limitations: list[str] = Field(default_factory=list)


def build_player_report(track_id: str, metrics: dict[str, AnalyticalResult]) -> PlayerPerformanceReport:
    limitations = [
        f"{name}: {', '.join(res.quality.rejection_reasons)}"
        for name, res in metrics.items()
        if not res.quality.is_valid
    ]
    return PlayerPerformanceReport(track_id=track_id, metrics=metrics, limitations=limitations)
