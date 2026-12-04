"""1.5.4 HSV & Lab Feature Extraction for jersey/torso crops."""

from __future__ import annotations

import cv2
import numpy as np


def _pitch_foreground_mask(crop_rgb: np.ndarray) -> np.ndarray:
    """Return boolean mask of non-pitch foreground pixels."""
    hsv = cv2.cvtColor(crop_rgb, cv2.COLOR_RGB2HSV)
    h, s, v = hsv[:, :, 0], hsv[:, :, 1], hsv[:, :, 2]
    pitch = (h >= 35) & (h <= 85) & (s >= 40) & (v >= 40)
    fg = ~pitch
    if fg.sum() < max(4, int(0.05 * crop_rgb.shape[0] * crop_rgb.shape[1])):
        return np.ones(crop_rgb.shape[:2], dtype=bool)
    return fg


def extract_hsv_features(
    crop_rgb: np.ndarray,
    h_bins: int = 18,
    s_bins: int = 8,
    mask_pitch: bool = True,
) -> np.ndarray:
    """Extract L1-normalized 2D H-S histogram + mean V summary."""
    hsv = cv2.cvtColor(crop_rgb, cv2.COLOR_RGB2HSV)
    mask = _pitch_foreground_mask(crop_rgb) if mask_pitch else np.ones(crop_rgb.shape[:2], dtype=bool)
    mask_u8 = mask.astype(np.uint8) * 255

    hist = cv2.calcHist([hsv], [0, 1], mask_u8, [h_bins, s_bins], [0, 180, 0, 256]).flatten()
    hist = hist.astype(np.float32)
    total = float(hist.sum())
    if total > 0:
        hist /= total

    v_mean = np.array([0.2 * float(hsv[:, :, 2][mask].mean()) / 255.0], dtype=np.float32)
    feat = np.concatenate([hist, v_mean])
    norm = float(np.linalg.norm(feat))
    return feat / norm if norm > 0 else feat


def extract_lab_features(
    crop_rgb: np.ndarray,
    a_bins: int = 8,
    b_bins: int = 8,
    mask_pitch: bool = True,
) -> np.ndarray:
    """Extract L1-normalized CIELAB (a, b) chrominance histogram + mean L."""
    lab = cv2.cvtColor(crop_rgb, cv2.COLOR_RGB2LAB)
    mask = _pitch_foreground_mask(crop_rgb) if mask_pitch else np.ones(crop_rgb.shape[:2], dtype=bool)
    mask_u8 = mask.astype(np.uint8) * 255

    hist = cv2.calcHist([lab], [1, 2], mask_u8, [a_bins, b_bins], [0, 256, 0, 256]).flatten()
    hist = hist.astype(np.float32)
    total = float(hist.sum())
    if total > 0:
        hist /= total

    l_mean = np.array([0.2 * float(lab[:, :, 0][mask].mean()) / 255.0], dtype=np.float32)
    feat = np.concatenate([hist, l_mean])
    norm = float(np.linalg.norm(feat))
    return feat / norm if norm > 0 else feat
