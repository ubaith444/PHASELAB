"""Unit tests for 1.5.6 Aggregation, 1.5.7 Role Classification, 1.5.8 Home/Away Mapping."""

from phaselab.core.team_classification.affiliation_mapper import map_cluster_to_affiliation
from phaselab.core.team_classification.aggregator import aggregate_track_evidence
from phaselab.core.team_classification.contracts import (
    MatchKitMetadata,
    ObservationEvidence,
    PlayerRole,
    TeamAffiliation,
    UncertaintyReason,
)
from phaselab.core.team_classification.role_classifier import (
    RoleContextFeatures,
    classify_track_role,
)


def _obs(cid: str, p0: float, q: float = 0.9) -> ObservationEvidence:
    return ObservationEvidence(
        crop_id=cid,
        track_id="trk_1",
        quality_weight=q,
        observation_reliability=1.0,
        feature_type="hsv",
        cluster_id=0 if p0 >= 0.5 else 1,
        similarity_scores={"cluster_0": p0, "cluster_1": 1.0 - p0},
        evidence_scores={"cluster_0": p0, "cluster_1": 1.0 - p0},
        calibrated_probabilities={"cluster_0": p0, "cluster_1": 1.0 - p0},
    )


def test_aggregation_preserves_uncertainty_and_weights_quality() -> None:
    # Insufficient observations -> uncertain
    agg_few = aggregate_track_evidence("trk_1", [_obs("c1", 0.9), _obs("c2", 0.9)])
    assert agg_few.is_uncertain is True
    assert UncertaintyReason.INSUFFICIENT_OBSERVATIONS in agg_few.uncertainty_reasons

    # Conflicting evidence -> uncertain
    agg_conf = aggregate_track_evidence(
        "trk_1", [_obs("c1", 0.9), _obs("c2", 0.1), _obs("c3", 0.5), _obs("c4", 0.5)]
    )
    assert agg_conf.is_uncertain is True
    assert UncertaintyReason.CONFLICTING_EVIDENCE in agg_conf.uncertainty_reasons

    # Consistent high-quality observations -> certain
    agg_ok = aggregate_track_evidence(
        "trk_1", [_obs("c1", 0.9), _obs("c2", 0.85), _obs("c3", 0.92)]
    )
    assert agg_ok.is_uncertain is False
    assert agg_ok.dominant_label == "cluster_0"


def test_independent_role_classification() -> None:
    role_gk, _, _, _ = classify_track_role(
        RoleContextFeatures(penalty_box_fraction=0.9, gk_kit_similarity=0.85, outfield_kit_similarity=0.1)
    )
    assert role_gk == PlayerRole.GOALKEEPER

    role_ref, _, _, _ = classify_track_role(
        RoleContextFeatures(penalty_box_fraction=0.1, referee_kit_similarity=0.9, outfield_kit_similarity=0.1)
    )
    assert role_ref == PlayerRole.REFEREE

    role_unk, _, _, reasons = classify_track_role(
        RoleContextFeatures(penalty_box_fraction=0.2, gk_kit_similarity=0.4, outfield_kit_similarity=0.4)
    )
    assert role_unk == PlayerRole.UNKNOWN
    assert UncertaintyReason.CONFLICTING_EVIDENCE in reasons


def test_home_away_mapping_requires_metadata_and_never_assumes_cluster_zero() -> None:
    agg = aggregate_track_evidence("trk_1", [_obs("c1", 0.9), _obs("c2", 0.9), _obs("c3", 0.9)])
    meta = MatchKitMetadata(
        match_id="m1",
        home_team_name="Home FC",
        away_team_name="Away FC",
        home_primary_color="red",
        away_primary_color="blue",
    )

    # Missing metadata -> UNKNOWN
    aff_no_meta, reasons = map_cluster_to_affiliation(agg, PlayerRole.OUTFIELD_PLAYER, None)
    assert aff_no_meta == TeamAffiliation.UNKNOWN
    assert UncertaintyReason.MISSING_MATCH_METADATA in reasons

    # Unverified cluster mapping -> UNKNOWN (never assumes cluster_0 == HOME)
    aff_unmapped, reasons2 = map_cluster_to_affiliation(agg, PlayerRole.OUTFIELD_PLAYER, meta, None)
    assert aff_unmapped == TeamAffiliation.UNKNOWN
    assert UncertaintyReason.UNVERIFIED_CLUSTER_MAPPING in reasons2

    # Explicit mapping -> HOME
    aff_mapped, _ = map_cluster_to_affiliation(
        agg, PlayerRole.OUTFIELD_PLAYER, meta, {"cluster_0": TeamAffiliation.HOME, "cluster_1": TeamAffiliation.AWAY}
    )
    assert aff_mapped == TeamAffiliation.HOME

    # Referee -> OFFICIAL regardless of cluster
    aff_ref, _ = map_cluster_to_affiliation(agg, PlayerRole.REFEREE, meta, None)
    assert aff_ref == TeamAffiliation.OFFICIAL
