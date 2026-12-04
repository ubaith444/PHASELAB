"""2.4 Player Position Transformation: ground-contact point and pitch-coordinate mapping."""

from __future__ import annotations

import numpy as np
from pydantic import BaseModel, Field

from phaselab.spatial.calibration import CalibrationRecord
from phaselab.spatial.pitch import PITCH_LENGTH_M, PITCH_WIDTH_M

try:
    import phaselab_core as _rust_core  # type: ignore[import-not-found]
    HAS_RUST_SPATIAL = hasattr(_rust_core, "batch_homography_transform")
except ImportError:
    _rust_core = None
    HAS_RUST_SPATIAL = False


class PitchPosition(BaseModel):
    """Transformed player position in metric pitch coordinates."""

    track_id: str
    frame_index: int
    x_m: float | None = None
    y_m: float | None = None
    confidence: float = Field(ge=0.0, le=1.0)
    calibration_id: str | None = None
    is_valid: bool = False
    rejection_reason: str | None = None


def estimate_ground_contact(x1: float, y1: float, x2: float, y2: float) -> tuple[float, float]:
    """Estimate player ground-contact point as bottom-center of bounding box."""
    return (0.5 * (x1 + x2), float(y2))


def batch_homography_transform_numpy(points_xy: np.ndarray, H: np.ndarray) -> np.ndarray:
    """Transform (N, 2) image points to (N, 2) pitch points using 3x3 homography."""
    pts = np.ascontiguousarray(points_xy, dtype=np.float64)
    if pts.ndim != 2 or pts.shape[1] != 2:
        raise ValueError(f"Expected (N, 2) points, got {pts.shape}")
    if pts.shape[0] == 0:
        return np.zeros((0, 2), dtype=np.float64)
    ones = np.ones((pts.shape[0], 1), dtype=np.float64)
    hom = np.hstack([pts, ones]) @ H.T
    w = hom[:, 2:3]
    safe_w = np.where(np.abs(w) > 1e-9, w, np.nan)
    return hom[:, :2] / safe_w


def batch_homography_transform(points_xy: np.ndarray, H: np.ndarray, use_rust: bool = True) -> np.ndarray:
    """Transform (N, 2) image points using Rust `phaselab_core` when available, else NumPy."""
    pts = np.ascontiguousarray(points_xy, dtype=np.float64)
    h_mat = np.ascontiguousarray(H, dtype=np.float64)
    if pts.shape[0] == 0:
        return np.zeros((0, 2), dtype=np.float64)
    if use_rust and HAS_RUST_SPATIAL:
        return _rust_core.batch_homography_transform(pts, h_mat)
    return batch_homography_transform_numpy(pts, h_mat)


def transform_player_position(
    track_id: str,
    frame_index: int,
    bbox_xyxy: tuple[float, float, float, float],
    confidence: float,
    calibration: CalibrationRecord | None,
    margin_m: float = 2.0,
) -> PitchPosition:
    """Transform a player bbox into metric pitch coordinates, rejecting invalid calibrations."""
    if calibration is None or not calibration.is_valid or calibration.homography_matrix is None:
        return PitchPosition(
            track_id=track_id,
            frame_index=frame_index,
            confidence=confidence,
            calibration_id=calibration.calibration_id if calibration else None,
            is_valid=False,
            rejection_reason="invalid_or_missing_calibration",
        )

    gx, gy = estimate_ground_contact(*bbox_xyxy)
    H = np.array(calibration.homography_matrix, dtype=np.float64)
    out = batch_homography_transform(np.array([[gx, gy]], dtype=np.float64), H)
    xm, ym = float(out[0, 0]), float(out[0, 1])

    if not (np.isfinite(xm) and np.isfinite(ym)):
        return PitchPosition(
            track_id=track_id,
            frame_index=frame_index,
            confidence=confidence,
            calibration_id=calibration.calibration_id,
            is_valid=False,
            rejection_reason="non_finite_projection",
        )

    in_bounds = (-margin_m <= xm <= PITCH_LENGTH_M + margin_m) and (-margin_m <= ym <= PITCH_WIDTH_M + margin_m)
    return PitchPosition(
        track_id=track_id,
        frame_index=frame_index,
        x_m=xm,
        y_m=ym,
        confidence=confidence,
        calibration_id=calibration.calibration_id,
        is_valid=in_bounds,
        rejection_reason=None if in_bounds else "out_of_pitch_bounds",
    )
