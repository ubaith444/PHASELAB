"""1.5.8 Home/Away Team Mapping: metadata-gated, never assuming cluster 0 == Home."""

from __future__ import annotations

from phaselab.core.team_classification.aggregator import AggregatedTrackEvidence
from phaselab.core.team_classification.contracts import (
    MatchKitMetadata,
    PlayerRole,
    TeamAffiliation,
    UncertaintyReason,
)


def map_cluster_to_affiliation(
    aggregated: AggregatedTrackEvidence,
    role: PlayerRole,
    match_metadata: MatchKitMetadata | None,
    cluster_to_team: dict[str, TeamAffiliation] | None = None,
    kit_similarity_margin: float = 1.0,
    min_kit_margin: float = 0.15,
) -> tuple[TeamAffiliation, list[UncertaintyReason]]:
    """Map aggregated cluster evidence to HOME, AWAY, OFFICIAL, or UNKNOWN."""
    reasons = list(aggregated.uncertainty_reasons)

    if role == PlayerRole.REFEREE:
        return TeamAffiliation.OFFICIAL, reasons

    if match_metadata is None:
        if UncertaintyReason.MISSING_MATCH_METADATA not in reasons:
            reasons.append(UncertaintyReason.MISSING_MATCH_METADATA)
        return TeamAffiliation.UNKNOWN, reasons

    if kit_similarity_margin < min_kit_margin:
        if UncertaintyReason.SIMILAR_KITS not in reasons:
            reasons.append(UncertaintyReason.SIMILAR_KITS)
        return TeamAffiliation.UNKNOWN, reasons

    if aggregated.is_uncertain or aggregated.dominant_label is None:
        return TeamAffiliation.UNKNOWN, reasons

    if not cluster_to_team or aggregated.dominant_label not in cluster_to_team:
        if UncertaintyReason.UNVERIFIED_CLUSTER_MAPPING not in reasons:
            reasons.append(UncertaintyReason.UNVERIFIED_CLUSTER_MAPPING)
        return TeamAffiliation.UNKNOWN, reasons

    return cluster_to_team[aggregated.dominant_label], reasons
