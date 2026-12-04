"""Phase 3.0.4: Temporal reliability engine."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np


@dataclass
class TemporalReliabilityReport:
    is_reliable: bool
    observed_frames: int
    expected_frames: int
    coverage_ratio: float
    gap_count: int
    discontinuity_count: int
    issues: list[str]


def assess_temporal_reliability(
    frame_indices: list[int],
    xy_m: np.ndarray,
    fps: float = 25.0,
    max_speed_mps: float = 12.5,
    min_coverage: float = 0.50,
) -> TemporalReliabilityReport:
    """Assess timestamp ordering, coverage, gaps, and spatial discontinuities."""
    if not frame_indices:
        return TemporalReliabilityReport(False, 0, 0, 0.0, 0, 0, ["no_observations"])

    issues: list[str] = []
    for i in range(1, len(frame_indices)):
        if frame_indices[i] <= frame_indices[i - 1]:
            issues.append("non_increasing_frame_indices")
            break

    expected = (frame_indices[-1] - frame_indices[0]) + 1
    observed = len(frame_indices)
    coverage = observed / max(1, expected)
    gaps = sum(1 for i in range(1, observed) if frame_indices[i] - frame_indices[i - 1] > 1)

    discontinuities = 0
    for i in range(1, observed):
        dt = max(1, frame_indices[i] - frame_indices[i - 1]) / fps
        dist = float(np.linalg.norm(xy_m[i] - xy_m[i - 1]))
        if (dist / dt) > max_speed_mps:
            discontinuities += 1

    if coverage < min_coverage:
        issues.append("insufficient_temporal_coverage")
    if discontinuities > 0:
        issues.append("spatial_discontinuity_detected")

    return TemporalReliabilityReport(
        is_reliable=len(issues) == 0,
        observed_frames=observed,
        expected_frames=expected,
        coverage_ratio=coverage,
        gap_count=gaps,
        discontinuity_count=discontinuities,
        issues=issues,
    )
