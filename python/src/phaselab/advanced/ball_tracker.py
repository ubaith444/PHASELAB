"""Module 8.2: Motion-aware Ball Tracking with occlusion reacquisition."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np


@dataclass
class BallState:
    frame_index: int
    xy: tuple[float, float] | None
    confidence: float
    is_interpolated: bool = False


class MotionAwareBallTracker:
    """Constant-velocity ball tracker with bounded occlusion prediction."""

    def __init__(self, max_predict_frames: int = 5, max_jump_m: float = 12.0) -> None:
        self.max_predict_frames = max_predict_frames
        self.max_jump_m = max_jump_m
        self._last_xy: np.ndarray | None = None
        self._vel: np.ndarray = np.zeros(2, dtype=np.float64)
        self._missed = 0

    def update(self, frame_index: int, observed_xy: tuple[float, float] | None, confidence: float) -> BallState:
        if observed_xy is not None:
            obs = np.array(observed_xy, dtype=np.float64)
            if self._last_xy is not None and float(np.linalg.norm(obs - self._last_xy)) <= self.max_jump_m:
                self._vel = obs - self._last_xy
            self._last_xy = obs
            self._missed = 0
            return BallState(frame_index=frame_index, xy=observed_xy, confidence=confidence, is_interpolated=False)

        self._missed += 1
        if self._last_xy is not None and self._missed <= self.max_predict_frames:
            pred = self._last_xy + self._vel
            self._last_xy = pred
            decayed_conf = max(0.1, 0.7 * (0.8 ** self._missed))
            return BallState(frame_index=frame_index, xy=(float(pred[0]), float(pred[1])), confidence=decayed_conf, is_interpolated=True)

        return BallState(frame_index=frame_index, xy=None, confidence=0.0, is_interpolated=False)
