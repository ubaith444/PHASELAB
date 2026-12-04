"""Module 8.5: Automated Scouting Insights with evidence links."""

from __future__ import annotations

import numpy as np
from pydantic import BaseModel, Field

from phaselab.spatial.reid import cosine_similarity


class ScoutingProfile(BaseModel):
    player_id: str
    position: str
    metrics_per_90: dict[str, float] = Field(default_factory=dict)
    evidence_match_ids: list[str] = Field(default_factory=list)


class ScoutingRecommendation(BaseModel):
    target_player_id: str
    candidate_player_id: str
    similarity_score: float = Field(ge=0.0, le=1.0)
    supporting_metrics: dict[str, float] = Field(default_factory=dict)
    limitations: str = "Based on observed per-90 metrics; requires analyst video review."


def rank_similar_players(
    target: ScoutingProfile,
    candidates: list[ScoutingProfile],
    top_k: int = 5,
) -> list[ScoutingRecommendation]:
    keys = sorted(target.metrics_per_90.keys())
    if not keys:
        return []
    t_vec = np.array([target.metrics_per_90[k] for k in keys], dtype=np.float32)

    recs: list[ScoutingRecommendation] = []
    for c in candidates:
        if c.player_id == target.player_id:
            continue
        c_vec = np.array([c.metrics_per_90.get(k, 0.0) for k in keys], dtype=np.float32)
        sim = max(0.0, cosine_similarity(t_vec, c_vec))
        recs.append(
            ScoutingRecommendation(
                target_player_id=target.player_id,
                candidate_player_id=c.player_id,
                similarity_score=sim,
                supporting_metrics=c.metrics_per_90,
            )
        )
    recs.sort(key=lambda r: -r.similarity_score)
    return recs[:top_k]
