"""Phase 6.3-6.6: Detection, Tracking, Spatial, and Tactical accuracy audit."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np


@dataclass
class SpatialErrorMetrics:
    mae_m: float
    rmse_m: float
    median_error_m: float
    p95_error_m: float
    sample_count: int


def compute_spatial_errors(pred_xy: np.ndarray, gt_xy: np.ndarray) -> SpatialErrorMetrics | None:
    """Compute MAE, RMSE, median, and P95 positional error in meters."""
    if len(pred_xy) == 0 or len(gt_xy) == 0 or len(pred_xy) != len(gt_xy):
        return None
    dists = np.linalg.norm(pred_xy - gt_xy, axis=1)
    return SpatialErrorMetrics(
        mae_m=float(np.mean(dists)),
        rmse_m=float(np.sqrt(np.mean(dists ** 2))),
        median_error_m=float(np.median(dists)),
        p95_error_m=float(np.percentile(dists, 95)),
        sample_count=len(dists),
    )
