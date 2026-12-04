"""Module 8.1: Team-aware Player Re-Identification and fragmentation recovery."""

from __future__ import annotations

import numpy as np
from pydantic import BaseModel, Field

from phaselab.spatial.reid import cosine_similarity


class ReIDCandidate(BaseModel):
    track_id: str
    team_affiliation: str
    embedding: list[float]
    last_xy: tuple[float, float]


class ReIDMatchResult(BaseModel):
    track_a: str
    track_b: str
    same_team: bool
    similarity: float = Field(ge=0.0, le=1.0)
    confidence: float = Field(ge=0.0, le=1.0)
    requires_analyst_review: bool


def match_team_aware_reid(
    a: ReIDCandidate,
    b: ReIDCandidate,
    auto_accept_thresh: float = 0.85,
) -> ReIDMatchResult:
    """Associate two tracklets only if team affiliations do not conflict."""
    if a.team_affiliation != "UNKNOWN" and b.team_affiliation != "UNKNOWN" and a.team_affiliation != b.team_affiliation:
        return ReIDMatchResult(
            track_a=a.track_a if hasattr(a, "track_a") else a.track_id,
            track_b=b.track_id,
            same_team=False,
            similarity=0.0,
            confidence=0.0,
            requires_analyst_review=False,
        )

    sim = max(0.0, cosine_similarity(np.array(a.embedding, dtype=np.float32), np.array(b.embedding, dtype=np.float32)))
    return ReIDMatchResult(
        track_a=a.track_id,
        track_b=b.track_id,
        same_team=True,
        similarity=sim,
        confidence=sim,
        requires_analyst_review=sim < auto_accept_thresh,
    )
