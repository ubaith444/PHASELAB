"""2.2 Camera Calibration: RANSAC homography, reprojection error, degeneracy checks."""

from __future__ import annotations

import uuid
from datetime import datetime, timezone

import cv2
import numpy as np
from pydantic import BaseModel, Field

from phaselab.spatial.pitch import STANDARD_PITCH_KEYPOINTS_M, PitchKeypointAnnotation


class CalibrationRecord(BaseModel):
    """Versioned camera calibration record with validity and reprojection metrics."""

    calibration_id: str
    frame_index: int = Field(ge=0)
    homography_matrix: list[list[float]] | None = None  # 3x3 image -> pitch (meters)
    inlier_count: int = Field(ge=0)
    total_keypoints: int = Field(ge=0)
    inlier_ratio: float = Field(ge=0.0, le=1.0)
    reprojection_error_m: float | None = None
    is_valid: bool
    failure_reason: str | None = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


def estimate_homography(
    keypoints: list[PitchKeypointAnnotation],
    frame_index: int,
    ransac_reproj_thresh_m: float = 1.5,
    min_inliers: int = 4,
    max_reproj_error_m: float = 2.0,
) -> CalibrationRecord:
    """Estimate image-to-pitch homography using OpenCV RANSAC and validate quality."""
    valid_kps = [
        kp for kp in keypoints
        if kp.is_visible and kp.keypoint_name in STANDARD_PITCH_KEYPOINTS_M
    ]
    cid = f"cal_{uuid.uuid4().hex[:12]}"
    if len(valid_kps) < min_inliers:
        return CalibrationRecord(
            calibration_id=cid,
            frame_index=frame_index,
            inlier_count=0,
            total_keypoints=len(valid_kps),
            inlier_ratio=0.0,
            is_valid=False,
            failure_reason="insufficient_keypoints",
        )

    src_pts = np.array([[kp.image_x, kp.image_y] for kp in valid_kps], dtype=np.float64)
    dst_pts = np.array([STANDARD_PITCH_KEYPOINTS_M[kp.keypoint_name] for kp in valid_kps], dtype=np.float64)

    H, mask = cv2.findHomography(src_pts, dst_pts, cv2.RANSAC, ransac_reproj_thresh_m)
    if H is None or mask is None:
        return CalibrationRecord(
            calibration_id=cid,
            frame_index=frame_index,
            inlier_count=0,
            total_keypoints=len(valid_kps),
            inlier_ratio=0.0,
            is_valid=False,
            failure_reason="homography_estimation_failed",
        )

    det = float(np.linalg.det(H))
    if not np.isfinite(det) or abs(det) < 1e-9:
        return CalibrationRecord(
            calibration_id=cid,
            frame_index=frame_index,
            inlier_count=0,
            total_keypoints=len(valid_kps),
            inlier_ratio=0.0,
            is_valid=False,
            failure_reason="degenerate_homography",
        )

    inliers = mask.ravel().astype(bool)
    inlier_count = int(inliers.sum())
    inlier_ratio = inlier_count / len(valid_kps)
    if inlier_count < min_inliers:
        return CalibrationRecord(
            calibration_id=cid,
            frame_index=frame_index,
            inlier_count=inlier_count,
            total_keypoints=len(valid_kps),
            inlier_ratio=inlier_ratio,
            is_valid=False,
            failure_reason="insufficient_inliers",
        )

    # Compute mean reprojection error in meters on inliers
    proj = cv2.perspectiveTransform(src_pts[inliers].reshape(-1, 1, 2), H).reshape(-1, 2)
    reproj_err = float(np.linalg.norm(proj - dst_pts[inliers], axis=1).mean())

    is_valid = reproj_err <= max_reproj_error_m
    return CalibrationRecord(
        calibration_id=cid,
        frame_index=frame_index,
        homography_matrix=H.tolist(),
        inlier_count=inlier_count,
        total_keypoints=len(valid_kps),
        inlier_ratio=inlier_ratio,
        reprojection_error_m=reproj_err,
        is_valid=is_valid,
        failure_reason=None if is_valid else "reprojection_error_too_high",
    )
