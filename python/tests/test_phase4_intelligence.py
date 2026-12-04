"""Unit and integration tests for Phase 4 (4.1-4.4)."""

from phaselab.intelligence.analyst import (
    EvidencePackage,
    answer_analyst_query,
    verify_numerical_claims,
)
from phaselab.intelligence.events import (
    EventType,
    EventWindowFeatures,
    classify_event_baseline,
    evaluate_event_classification,
)
from phaselab.intelligence.tactical_patterns import EpistemicStatus, identify_pressing_pattern
from phaselab.intelligence.temporal_actions import (
    TemporalActionPrediction,
    resolve_overlapping_actions,
    temporal_localization_error_ms,
)


def test_phase4_events_temporal_tactics_and_analyst() -> None:
    # 4.1 Event recognition
    ev_pass, _ = classify_event_baseline(EventWindowFeatures(9.0, 5.0, 1.5, False, False, False))
    ev_shot, _ = classify_event_baseline(EventWindowFeatures(18.0, 6.0, 1.2, False, True, False))
    assert ev_pass == EventType.PASS and ev_shot == EventType.SHOT
    eval_res = evaluate_event_classification([EventType.PASS, EventType.SHOT], [ev_pass, ev_shot])
    assert eval_res["PASS"]["f1"] == 1.0

    # 4.2 Temporal action overlap suppression
    p1 = TemporalActionPrediction(action_id="a1", event_type=EventType.PASS, start_ms=1000.0, occurrence_ms=1100.0, end_ms=1300.0, confidence=0.9)
    p2 = TemporalActionPrediction(action_id="a2", event_type=EventType.PASS, start_ms=1050.0, occurrence_ms=1150.0, end_ms=1350.0, confidence=0.7)
    kept = resolve_overlapping_actions([p1, p2])
    assert len(kept) == 1 and kept[0].action_id == "a1"
    assert temporal_localization_error_ms(1100.0, 1120.0) == 20.0

    # 4.3 Tactical pattern identification
    pat = identify_pressing_pattern(45.0, 32.0, attacking_right=True)
    assert pat.pattern_name == "HIGH_PRESSING" and pat.epistemic_status == EpistemicStatus.INFERRED
    pat_unk = identify_pressing_pattern(None, None)
    assert pat_unk.epistemic_status == EpistemicStatus.UNAVAILABLE

    # 4.4 AI Analyst & hallucination/claim verification
    pkg = EvidencePackage(match_id="m1", verified_metrics={"observed_distance_m": 10250.5})
    resp = answer_analyst_query("What was the observed distance?", pkg)
    assert resp.claims_verified is True and resp.refused_unsupported is False
    assert verify_numerical_claims("Player ran 99999.0 meters", {10250.5}) is False

    empty_resp = answer_analyst_query("What was the distance?", EvidencePackage(match_id="m1"))
    assert empty_resp.refused_unsupported is True
