"""Phase 3.4: Probabilistic Formation & Role Intelligence."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np


FORMATION_TEMPLATES: dict[str, tuple[int, int, int]] = {
    "4-3-3": (4, 3, 3),
    "4-4-2": (4, 4, 2),
    "3-5-2": (3, 5, 2),
}


@dataclass
class FormationEstimate:
    formation: str
    probabilities: dict[str, float]
    is_uncertain: bool
    reason: str | None = None


def estimate_formation(outfield_xy: np.ndarray, min_outfield: int = 9) -> FormationEstimate:
    """Estimate formation from longitudinal (X) clustering into DEF/MID/ATT lines."""
    if len(outfield_xy) < min_outfield:
        return FormationEstimate("UNKNOWN", {}, True, "insufficient_outfield_players")

    xs = outfield_xy[:, 0]
    q33, q66 = np.percentile(xs, [33.3, 66.7])
    n_def = int((xs <= q33).sum())
    n_mid = int(((xs > q33) & (xs <= q66)).sum())
    n_att = int((xs > q66).sum())
    counts = np.array([n_def, n_mid, n_att], dtype=np.float64)

    scores = {
        name: float(np.exp(-np.linalg.norm(counts - np.array(tmpl, dtype=np.float64))))
        for name, tmpl in FORMATION_TEMPLATES.items()
    }
    total = sum(scores.values())
    probs = {k: v / total for k, v in scores.items()} if total > 0 else {}
    best = max(probs, key=lambda k: probs[k]) if probs else "UNKNOWN"
    is_uncertain = not probs or probs[best] < 0.45
    return FormationEstimate(
        formation="UNKNOWN" if is_uncertain else best,
        probabilities=probs,
        is_uncertain=is_uncertain,
        reason="ambiguous_formation" if is_uncertain else None,
    )
