"""Phase 4.0 Readiness & Phase 4.5 End-to-End Integration tests."""

from pathlib import Path

from phaselab.intelligence.analyst import EvidencePackage, answer_analyst_query
from phaselab.intelligence.events import EventType, EventWindowFeatures, classify_event_baseline
from phaselab.intelligence.readiness import (
    EventAnnotationRecord,
    ReadinessState,
    assess_dataset_readiness,
    load_event_annotations_jsonl,
)
from phaselab.intelligence.tactical_patterns import identify_pressing_pattern
from phaselab.intelligence.temporal_actions import TemporalActionPrediction, resolve_overlapping_actions


def test_phase40_readiness_and_45_integration(tmp_path: Path) -> None:
    # 4.0: Empty annotations -> DEVELOPMENT_READY with explicit blockers
    rep_empty = assess_dataset_readiness([], has_video=True)
    assert rep_empty.state == ReadinessState.DEVELOPMENT_READY
    assert "no_reviewed_event_annotations" in rep_empty.blockers

    # JSONL ingestion
    jsonl = tmp_path / "events.jsonl"
    rec = EventAnnotationRecord(
        match_id="m1", video_id="v1", event_id="e1", event_type=EventType.PASS,
        start_ms=100.0, occurrence_ms=150.0, end_ms=250.0, annotator_id="a1", review_status="APPROVED",
    )
    jsonl.write_text(rec.model_dump_json() + "\n", encoding="utf-8")
    loaded = load_event_annotations_jsonl(jsonl)
    assert len(loaded) == 1

    # 4.5: End-to-end 4.1 -> 4.2 -> 4.3 -> 4.4
    ev_type, conf = classify_event_baseline(EventWindowFeatures(9.0, 4.0, 1.5, False, False, False))
    actions = resolve_overlapping_actions([
        TemporalActionPrediction(action_id="a1", event_type=ev_type, start_ms=100.0, occurrence_ms=150.0, end_ms=250.0, confidence=conf)
    ])
    tactic = identify_pressing_pattern(46.0, 34.0)
    pkg = EvidencePackage(
        match_id="m1",
        verified_metrics={"passes_detected": float(len(actions)), **tactic.supporting_evidence},
    )
    resp = answer_analyst_query("Summarize pressing and passes", pkg)
    assert resp.claims_verified is True and resp.refused_unsupported is False
