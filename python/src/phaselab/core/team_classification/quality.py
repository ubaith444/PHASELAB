"""1.5.3 Crop Quality Assessment: blur, resolution, occlusion, exposure, background."""

from __future__ import annotations

from dataclasses import dataclass

import cv2
import numpy as np

from phaselab.core.team_classification.contracts import CropQualityMetrics, CropQualityTier


@dataclass(frozen=True)
class QualityThresholds:
    """Thresholds for crop quality scoring and tier assignment."""

    min_width: int = 12
    min_height: int = 16
    target_area: float = 1600.0
    laplacian_ref: float = 120.0
    min_overall_usable: float = 0.30
    high_tier_min: float = 0.75
    medium_tier_min: float = 0.50


def assess_crop_quality(
    crop_rgb: np.ndarray,
    occlusion_fraction: float = 0.0,
    thresholds: QualityThresholds | None = None,
) -> CropQualityMetrics:
    """Evaluate crop quality across 5 dimensions and assign a quality tier."""
    th = thresholds or QualityThresholds()
    if crop_rgb.ndim != 3 or crop_rgb.shape[2] != 3 or crop_rgb.size == 0:
        return CropQualityMetrics(
            blur_score=0.0,
            resolution_score=0.0,
            occlusion_score=0.0,
            exposure_score=0.0,
            background_contamination_score=0.0,
            overall_quality=0.0,
            quality_tier=CropQualityTier.REJECTED,
            is_usable=False,
            rejection_reasons=["empty_or_invalid_crop"],
        )

    h, w = crop_rgb.shape[:2]
    rejection_reasons: list[str] = []

    # 1. Resolution score
    area = float(h * w)
    resolution_score = float(np.clip(area / th.target_area, 0.0, 1.0))
    if w < th.min_width or h < th.min_height:
        rejection_reasons.append("low_resolution")

    # 2. Blur score (Laplacian variance on grayscale)
    gray = cv2.cvtColor(crop_rgb, cv2.COLOR_RGB2GRAY)
    lap_var = float(cv2.Laplacian(gray, cv2.CV_64F).var())
    blur_score = float(np.clip(lap_var / th.laplacian_ref, 0.0, 1.0))
    if blur_score < 0.15:
        rejection_reasons.append("severe_blur")

    # 3. Occlusion score (1.0 = no occlusion)
    occlusion_score = float(np.clip(1.0 - occlusion_fraction, 0.0, 1.0))
    if occlusion_score < 0.30:
        rejection_reasons.append("heavy_occlusion")

    # 4. Exposure score (penalize clipped darks or blown-out highlights)
    mean_luma = float(gray.mean()) / 255.0
    if mean_luma < 0.12 or mean_luma > 0.92:
        exposure_score = 0.15
        rejection_reasons.append("extreme_exposure")
    else:
        # Peak around 0.50
        exposure_score = float(np.clip(1.0 - abs(mean_luma - 0.50) * 1.4, 0.2, 1.0))

    # 5. Background contamination (green pitch pixels in HSV)
    hsv = cv2.cvtColor(crop_rgb, cv2.COLOR_RGB2HSV)
    h_ch, s_ch, v_ch = hsv[:, :, 0], hsv[:, :, 1], hsv[:, :, 2]
    pitch_mask = (h_ch >= 35) & (h_ch <= 85) & (s_ch >= 40) & (v_ch >= 40)
    pitch_frac = float(pitch_mask.mean())
    bg_score = float(np.clip(1.0 - pitch_frac, 0.0, 1.0))
    if pitch_frac > 0.75:
        rejection_reasons.append("excessive_pitch_background")

    overall = float(
        0.25 * blur_score
        + 0.25 * resolution_score
        + 0.20 * occlusion_score
        + 0.15 * exposure_score
        + 0.15 * bg_score
    )
    overall = float(np.clip(overall, 0.0, 1.0))

    if overall < th.min_overall_usable or len(rejection_reasons) >= 2 or "empty_or_invalid_crop" in rejection_reasons:
        tier = CropQualityTier.REJECTED
        is_usable = False
        if not rejection_reasons:
            rejection_reasons.append("overall_quality_below_threshold")
    elif overall >= th.high_tier_min:
        tier = CropQualityTier.HIGH
        is_usable = True
    elif overall >= th.medium_tier_min:
        tier = CropQualityTier.MEDIUM
        is_usable = True
    else:
        tier = CropQualityTier.LOW
        is_usable = True

    return CropQualityMetrics(
        blur_score=blur_score,
        resolution_score=resolution_score,
        occlusion_score=occlusion_score,
        exposure_score=exposure_score,
        background_contamination_score=bg_score,
        overall_quality=overall,
        quality_tier=tier,
        is_usable=is_usable,
        rejection_reasons=rejection_reasons,
    )
