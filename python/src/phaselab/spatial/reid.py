"""2.6 Re-identification: appearance embeddings, cosine similarity, and global ID proposals."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np


@dataclass
class IdentityProposal:
    """Global identity proposal requiring analyst verification when uncertain."""

    track_a: str
    track_b: str
    appearance_similarity: float
    motion_compatibility: float
    combined_score: float
    requires_analyst_verification: bool


def cosine_similarity(emb_a: np.ndarray, emb_b: np.ndarray) -> float:
    na = float(np.linalg.norm(emb_a))
    nb = float(np.linalg.norm(emb_b))
    if na <= 1e-8 or nb <= 1e-8:
        return 0.0
    return float(np.dot(emb_a, emb_b) / (na * nb))


def propose_track_reid(
    track_a: str,
    emb_a: np.ndarray,
    last_xy_a: tuple[float, float],
    track_b: str,
    emb_b: np.ndarray,
    first_xy_b: tuple[float, float],
    gap_seconds: float,
    max_speed_mps: float = 11.0,
    auto_accept_threshold: float = 0.85,
) -> IdentityProposal:
    """Combine appearance cosine similarity and spatial motion feasibility."""
    app_sim = max(0.0, cosine_similarity(emb_a, emb_b))
    dist_m = float(np.hypot(first_xy_b[0] - last_xy_a[0], first_xy_b[1] - last_xy_a[1]))
    max_reachable = max(1.0, gap_seconds * max_speed_mps)
    motion_compat = max(0.0, 1.0 - (dist_m / max_reachable)) if dist_m <= max_reachable else 0.0

    combined = 0.65 * app_sim + 0.35 * motion_compat
    return IdentityProposal(
        track_a=track_a,
        track_b=track_b,
        appearance_similarity=app_sim,
        motion_compatibility=motion_compat,
        combined_score=combined,
        requires_analyst_verification=combined < auto_accept_threshold,
    )
