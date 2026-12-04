"""1.5.7 Independent Player Role Classification."""

from __future__ import annotations

from dataclasses import dataclass

from phaselab.core.team_classification.contracts import PlayerRole, UncertaintyReason


@dataclass(frozen=True)
class RoleContextFeatures:
    """Track-level spatial and visual cues for independent role classification."""

    penalty_box_fraction: float = 0.0
    referee_kit_similarity: float = 0.0
    gk_kit_similarity: float = 0.0
    outfield_kit_similarity: float = 0.0


def classify_track_role(
    context: RoleContextFeatures,
    min_confidence: float = 0.60,
) -> tuple[PlayerRole, dict[str, float], dict[str, float], list[UncertaintyReason]]:
    """Classify track role independently of Home/Away team affiliation."""
    ev_outfield = context.outfield_kit_similarity * (1.0 - 0.5 * context.penalty_box_fraction)
    ev_gk = 0.6 * context.gk_kit_similarity + 0.4 * context.penalty_box_fraction
    ev_ref = context.referee_kit_similarity * (1.0 - 0.3 * context.penalty_box_fraction)

    evidence = {
        PlayerRole.OUTFIELD_PLAYER.value: float(ev_outfield),
        PlayerRole.GOALKEEPER.value: float(ev_gk),
        PlayerRole.REFEREE.value: float(ev_ref),
    }
    total = sum(max(0.0, v) for v in evidence.values())
    if total <= 1e-8:
        probs = {k: 1.0 / 3.0 for k in evidence}
        return PlayerRole.UNKNOWN, evidence, probs, [UncertaintyReason.INSUFFICIENT_OBSERVATIONS]

    probs = {k: max(0.0, v) / total for k, v in evidence.items()}
    best_role_str = max(probs, key=lambda k: probs[k])
    if probs[best_role_str] < min_confidence:
        return PlayerRole.UNKNOWN, evidence, probs, [UncertaintyReason.CONFLICTING_EVIDENCE]

    return PlayerRole(best_role_str), evidence, probs, []
