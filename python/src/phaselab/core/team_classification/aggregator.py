"""1.5.6 Track-Level Evidence Aggregation with uncertainty preservation."""

from __future__ import annotations

from dataclasses import dataclass, field

from phaselab.core.team_classification.contracts import (
    ObservationEvidence,
    UncertaintyReason,
)


@dataclass
class AggregatedTrackEvidence:
    """Aggregated track-level evidence, probabilities, and uncertainty state."""

    track_id: str
    observation_count: int
    usable_observation_count: int
    temporal_consistency: float
    mean_quality_weight: float
    aggregated_evidence_scores: dict[str, float]
    aggregated_probabilities: dict[str, float]
    dominant_label: str | None
    is_uncertain: bool
    uncertainty_reasons: list[UncertaintyReason] = field(default_factory=list)


def aggregate_track_evidence(
    track_id: str,
    observations: list[ObservationEvidence],
    min_usable_observations: int = 3,
    min_confidence: float = 0.60,
    min_temporal_consistency: float = 0.60,
    min_mean_quality: float = 0.35,
) -> AggregatedTrackEvidence:
    """Aggregate quality- and reliability-weighted evidence across a track."""
    usable = [
        obs for obs in observations
        if obs.quality_weight > 0.0 and obs.observation_reliability > 0.0 and obs.calibrated_probabilities
    ]
    reasons: list[UncertaintyReason] = []

    if len(usable) < min_usable_observations:
        reasons.append(UncertaintyReason.INSUFFICIENT_OBSERVATIONS)

    if not usable:
        return AggregatedTrackEvidence(
            track_id=track_id,
            observation_count=len(observations),
            usable_observation_count=0,
            temporal_consistency=0.0,
            mean_quality_weight=0.0,
            aggregated_evidence_scores={},
            aggregated_probabilities={},
            dominant_label=None,
            is_uncertain=True,
            uncertainty_reasons=reasons,
        )

    weights = [obs.quality_weight * obs.observation_reliability for obs in usable]
    total_w = sum(weights)
    if total_w <= 0.0:
        weights = [1.0] * len(usable)
        total_w = float(len(usable))

    labels = sorted({k for obs in usable for k in obs.calibrated_probabilities.keys()})
    agg_probs: dict[str, float] = {lbl: 0.0 for lbl in labels}
    agg_evid: dict[str, float] = {lbl: 0.0 for lbl in labels}

    for obs, w in zip(usable, weights):
        norm_w = w / total_w
        for lbl in labels:
            agg_probs[lbl] += norm_w * obs.calibrated_probabilities.get(lbl, 0.0)
            agg_evid[lbl] += norm_w * obs.evidence_scores.get(lbl, 0.0)

    dominant_label = max(agg_probs, key=lambda k: agg_probs[k])
    top_prob = agg_probs[dominant_label]

    # Temporal consistency: fraction of usable observations whose argmax matches dominant_label
    agree_count = sum(
        1 for obs in usable
        if max(obs.calibrated_probabilities, key=lambda k: obs.calibrated_probabilities[k]) == dominant_label
    )
    temporal_consistency = agree_count / len(usable)
    mean_quality = sum(obs.quality_weight for obs in usable) / len(usable)

    if mean_quality < min_mean_quality:
        reasons.append(UncertaintyReason.LOW_CROP_QUALITY)
    if top_prob < min_confidence or temporal_consistency < min_temporal_consistency:
        reasons.append(UncertaintyReason.CONFLICTING_EVIDENCE)

    is_uncertain = len(reasons) > 0
    return AggregatedTrackEvidence(
        track_id=track_id,
        observation_count=len(observations),
        usable_observation_count=len(usable),
        temporal_consistency=float(temporal_consistency),
        mean_quality_weight=float(mean_quality),
        aggregated_evidence_scores=agg_evid,
        aggregated_probabilities=agg_probs,
        dominant_label=None if is_uncertain else dominant_label,
        is_uncertain=is_uncertain,
        uncertainty_reasons=reasons,
    )
