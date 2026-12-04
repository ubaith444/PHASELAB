"""Unit tests for Phase 3.0 Analytical Evidence Infrastructure."""

import numpy as np

from phaselab.analytics.evidence import (
    AnalyticalResult,
    CoverageReport,
    EvidenceReference,
    MeasurementQuality,
    MeasurementStatus,
    UncertaintyReport,
)
from phaselab.analytics.temporal import assess_temporal_reliability


def test_temporal_reliability_and_analytical_result() -> None:
    frames = [0, 1, 2, 3, 4]
    xy = np.array([[10.0, 10.0], [10.2, 10.0], [10.4, 10.0], [10.6, 10.0], [10.8, 10.0]])
    rep = assess_temporal_reliability(frames, xy, fps=25.0)
    assert rep.is_reliable is True
    assert rep.coverage_ratio == 1.0
    assert rep.discontinuity_count == 0

    # Impossible jump
    xy_jump = xy.copy()
    xy_jump[3] = [80.0, 50.0]
    rep_bad = assess_temporal_reliability(frames, xy_jump, fps=25.0)
    assert rep_bad.is_reliable is False
    assert "spatial_discontinuity_detected" in rep_bad.issues

    res = AnalyticalResult(
        metric_name="observed_distance_m",
        value=0.8,
        unit="m",
        quality=MeasurementQuality(status=MeasurementStatus.DERIVED, is_valid=True, quality_score=0.95),
        coverage=CoverageReport(total_expected_frames=5, observed_frames=5, coverage_ratio=1.0, missing_gaps=0),
        uncertainty=UncertaintyReport(confidence=0.95, is_sufficient_evidence=True),
        evidence=EvidenceReference(video_id="v1", job_id="j1", algorithm_version="3.0.0", config_hash="cfg1"),
    )
    assert res.quality.status == MeasurementStatus.DERIVED
