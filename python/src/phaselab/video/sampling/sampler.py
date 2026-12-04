"""Memory-bounded, timestamp-aware frame sampling engine (Phase 1.1.4)."""

from __future__ import annotations

import logging
from collections.abc import Iterable, Iterator

from phaselab.video.decoder import DecodedFrame, SequentialVideoDecoder
from phaselab.video.sampling.config import (
    SamplingSettings,
    SamplingStrategy,
    SelectionPolicy,
)
from phaselab.video.sampling.exceptions import SamplingInputError

logger = logging.getLogger(__name__)


class FrameSampler:
    """Deterministic, O(1)-memory frame sampler operating on DecodedFrame streams."""

    def __init__(self, settings: SamplingSettings) -> None:
        self._settings = settings
        self.skipped_non_monotonic: int = 0
        self.skipped_frames: list[dict[str, object]] = []

    def sample(self, frames: Iterable[DecodedFrame]) -> Iterator[DecodedFrame]:
        """Yield selected DecodedFrame objects in monotonic frame_index order."""
        strategy = self._settings.strategy
        if strategy == SamplingStrategy.EVERY_FRAME:
            yield from self._sample_every_frame(frames)
        elif strategy == SamplingStrategy.FRAME_INTERVAL:
            yield from self._sample_frame_interval(frames)
        elif strategy in (SamplingStrategy.TARGET_FPS, SamplingStrategy.TIME_INTERVAL):
            yield from self._sample_time_step(frames)
        elif strategy == SamplingStrategy.EXPLICIT_TIMESTAMPS:
            yield from self._sample_explicit_timestamps(frames)

    def _sample_every_frame(self, frames: Iterable[DecodedFrame]) -> Iterator[DecodedFrame]:
        count = 0
        for frame in frames:
            count += 1
            yield frame
        if count == 0:
            raise SamplingInputError("Cannot sample from an empty frame stream.")

    def _sample_frame_interval(self, frames: Iterable[DecodedFrame]) -> Iterator[DecodedFrame]:
        step = self._settings.frame_interval or 1
        last_frame: DecodedFrame | None = None
        last_selected_idx: int | None = None
        count = 0

        for idx, frame in enumerate(frames):
            count += 1
            last_frame = frame
            if idx % step == 0:
                last_selected_idx = frame.frame_index
                yield frame

        if count == 0:
            raise SamplingInputError("Cannot sample from an empty frame stream.")

        if (
            self._settings.preserve_last_frame
            and last_frame is not None
            and last_frame.frame_index != last_selected_idx
        ):
            yield last_frame

    def _sample_time_step(self, frames: Iterable[DecodedFrame]) -> Iterator[DecodedFrame]:
        if self._settings.strategy == SamplingStrategy.TARGET_FPS:
            assert self._settings.target_fps is not None
            interval = 1.0 / self._settings.target_fps
        else:
            assert self._settings.time_interval_seconds is not None
            interval = self._settings.time_interval_seconds

        next_target_ts: float | None = None
        last_frame: DecodedFrame | None = None
        last_selected_idx: int | None = None
        prev_ts: float | None = None
        count = 0

        for frame in frames:
            count += 1
            last_frame = frame
            ts = frame.timestamp_seconds
            if ts is None:
                self.skipped_frames.append({"frame_index": frame.frame_index, "pts": frame.pts, "reason": "missing_pts"})
                logger.warning("Skipping frame_index=%d with missing PTS.", frame.frame_index)
                continue

            if prev_ts is not None and ts < prev_ts:
                self.skipped_non_monotonic += 1
                self.skipped_frames.append({"frame_index": frame.frame_index, "pts": frame.pts, "reason": "non_monotonic_pts"})
                logger.warning(
                    "Non-monotonic timestamp %.6f < %.6f at frame_index=%d; skipping.",
                    ts,
                    prev_ts,
                    frame.frame_index,
                )
                continue
            prev_ts = ts

            if next_target_ts is None:
                if self._settings.preserve_first_frame:
                    last_selected_idx = frame.frame_index
                    next_target_ts = ts + interval
                    yield frame
                else:
                    next_target_ts = ts + interval
                continue

            if ts + 1e-9 >= next_target_ts:
                if frame.frame_index != last_selected_idx:
                    last_selected_idx = frame.frame_index
                    yield frame
                while next_target_ts <= ts + 1e-9:
                    next_target_ts += interval

        if count == 0:
            raise SamplingInputError("Cannot sample from an empty frame stream.")

        if (
            self._settings.preserve_last_frame
            and last_frame is not None
            and last_frame.frame_index != last_selected_idx
        ):
            yield last_frame

    def _sample_explicit_timestamps(self, frames: Iterable[DecodedFrame]) -> Iterator[DecodedFrame]:
        targets = sorted(set(self._settings.explicit_timestamps))
        tol = self._settings.tolerance_seconds
        policy = self._settings.selection_policy

        target_idx = 0
        prev_frame: DecodedFrame | None = None
        last_selected_idx: int | None = None
        prev_ts: float | None = None
        count = 0

        for frame in frames:
            count += 1
            ts = frame.timestamp_seconds
            if ts is None:
                logger.warning("Skipping frame_index=%d with missing PTS.", frame.frame_index)
                continue
            if prev_ts is not None and ts < prev_ts:
                self.skipped_non_monotonic += 1
                logger.warning(
                    "Non-monotonic timestamp %.6f < %.6f at frame_index=%d; skipping.",
                    ts,
                    prev_ts,
                    frame.frame_index,
                )
                continue
            prev_ts = ts

            while target_idx < len(targets):
                target = targets[target_idx]
                if ts < target:
                    break

                # ts >= target: choose between prev_frame (< target) and frame (>= target)
                chosen: DecodedFrame | None = None
                if policy == SelectionPolicy.FIRST_AFTER:
                    if abs(ts - target) <= tol:
                        chosen = frame
                elif policy == SelectionPolicy.LAST_BEFORE:
                    if prev_frame is not None and prev_frame.timestamp_seconds is not None:
                        if abs(target - prev_frame.timestamp_seconds) <= tol:
                            chosen = prev_frame
                else:  # NEAREST
                    cand_prev = (
                        abs(target - prev_frame.timestamp_seconds)
                        if prev_frame is not None and prev_frame.timestamp_seconds is not None
                        else float("inf")
                    )
                    cand_curr = abs(ts - target)
                    if cand_prev <= cand_curr and cand_prev <= tol:
                        chosen = prev_frame
                    elif cand_curr <= tol:
                        chosen = frame

                if chosen is not None and chosen.frame_index != last_selected_idx:
                    last_selected_idx = chosen.frame_index
                    yield chosen
                target_idx += 1

            prev_frame = frame

        if count == 0:
            raise SamplingInputError("Cannot sample from an empty frame stream.")

        # Handle remaining targets after stream ends (using last valid frame if within tolerance)
        if prev_frame is not None and prev_frame.timestamp_seconds is not None:
            while target_idx < len(targets):
                target = targets[target_idx]
                if policy in (SelectionPolicy.NEAREST, SelectionPolicy.LAST_BEFORE):
                    if abs(target - prev_frame.timestamp_seconds) <= tol:
                        if prev_frame.frame_index != last_selected_idx:
                            last_selected_idx = prev_frame.frame_index
                            yield prev_frame
                target_idx += 1


def sample_video(
    decoder: SequentialVideoDecoder,
    settings: SamplingSettings,
) -> Iterator[DecodedFrame]:
    """Convenience helper to stream-decode and sample a video."""
    sampler = FrameSampler(settings)
    with decoder:
        yield from sampler.sample(decoder.iter_frames())
