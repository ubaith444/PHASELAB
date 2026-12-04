"""Phase 3.1: Physical Performance (distance, speed zones, HSR, sprint)."""

from __future__ import annotations

from dataclasses import dataclass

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
from phaselab.spatial.trajectory import ProcessedTrajectory


@dataclass(frozen=True)
class SpeedZoneConfig:
    hsr_threshold_mps: float = 5.5     # ~19.8 km/h
    sprint_threshold_mps: float = 7.0  # ~25.2 km/h


def compute_physical_performance(
    traj: ProcessedTrajectory,
    evidence: EvidenceReference,
    fps: float = 25.0,
    zones: SpeedZoneConfig | None = None,
) -> dict[str, AnalyticalResult]:
    """Compute gap-safe observed distance, HSR, and sprint distance."""
    cfg = zones or SpeedZoneConfig()
    rel = assess_temporal_reliability(traj.frame_indices, traj.smoothed_xy, fps=fps)
    cov = CoverageReport(
        total_expected_frames=rel.expected_frames,
        observed_frames=rel.observed_frames,
        coverage_ratio=rel.coverage_ratio,
        missing_gaps=rel.gap_count,
    )
    unc = UncertaintyReport(
        confidence=rel.coverage_ratio if rel.is_reliable else 0.0,
        is_sufficient_evidence=rel.is_reliable and rel.observed_frames >= 2,
        uncertainty_reasons=rel.issues,
    )

    if not unc.is_sufficient_evidence:
        qual = MeasurementQuality(
            status=MeasurementStatus.UNAVAILABLE,
            is_valid=False,
            quality_score=0.0,
            rejection_reasons=rel.issues,
        )
        return {
            name: AnalyticalResult(metric_name=name, value=None, unit="m", quality=qual, coverage=cov, uncertainty=unc, evidence=evidence)
            for name in ("observed_distance_m", "hsr_distance_m", "sprint_distance_m")
        }

    obs_dist = 0.0
    hsr_dist = 0.0
    sprint_dist = 0.0
    xy = traj.smoothed_xy
    frames = traj.frame_indices

    for i in range(1, len(frames)):
        if frames[i] - frames[i - 1] > 1:
            continue  # never differentiate across missing gaps
        d = float(np.linalg.norm(xy[i] - xy[i - 1]))
        v = d * fps
        obs_dist += d
        if v >= cfg.hsr_threshold_mps:
            hsr_dist += d
        if v >= cfg.sprint_threshold_mps:
            sprint_dist += d

    qual = MeasurementQuality(status=MeasurementStatus.DERIVED, is_valid=True, quality_score=rel.coverage_ratio)
    return {
        "observed_distance_m": AnalyticalResult(metric_name="observed_distance_m", value=obs_dist, unit="m", quality=qual, coverage=cov, uncertainty=unc, evidence=evidence),
        "hsr_distance_m": AnalyticalResult(metric_name="hsr_distance_m", value=hsr_dist, unit="m", quality=qual, coverage=cov, uncertainty=unc, evidence=evidence),
        "sprint_distance_m": AnalyticalResult(metric_name="sprint_distance_m", value=sprint_dist, unit="m", quality=qual, coverage=cov, uncertainty=unc, evidence=evidence),
    }
