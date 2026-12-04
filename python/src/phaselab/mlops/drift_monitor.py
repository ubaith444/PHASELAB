"""Phase 10.8: Model Monitoring & Input Distribution Drift Detection."""

from __future__ import annotations

import numpy as np


def compute_psi(baseline: np.ndarray, current: np.ndarray, bins: int = 10) -> float:
    """Compute Population Stability Index (PSI) for input/confidence drift."""
    if len(baseline) == 0 or len(current) == 0:
        return 0.0
    b_hist, edges = np.histogram(baseline, bins=bins, range=(0.0, 1.0))
    c_hist, _ = np.histogram(current, bins=edges)

    b_pct = np.clip(b_hist / max(1, b_hist.sum()), 1e-6, 1.0)
    c_pct = np.clip(c_hist / max(1, c_hist.sum()), 1e-6, 1.0)
    return float(np.sum((c_pct - b_pct) * np.log(c_pct / b_pct)))


def assess_drift(baseline_scores: np.ndarray, current_scores: np.ndarray, psi_threshold: float = 0.20) -> dict:
    """Distinguish input distribution drift from labelled accuracy degradation."""
    psi = compute_psi(baseline_scores, current_scores)
    return {
        "psi": psi,
        "input_distribution_drift_detected": psi >= psi_threshold,
        "accuracy_degradation_verified": False,  # requires labelled evaluation data
    }
