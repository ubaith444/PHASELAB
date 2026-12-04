"""Sequential, timestamp-aware video decoding using PyAV (Phase 1.1.3)."""

from __future__ import annotations

import logging
import stat
from collections.abc import Iterator
from dataclasses import dataclass
from fractions import Fraction
from pathlib import Path
from typing import Any

import av
import numpy as np

from phaselab.video.probe import SUPPORTED_CONTAINERS

logger = logging.getLogger(__name__)


class VideoDecodeError(Exception):
    """Base structured error for sequential video decoding."""

    def __init__(self, code: str, message: str, details: dict[str, Any] | None = None) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.details = details or {}


class DecoderInputError(VideoDecodeError):
    """Raised when the input path is invalid, empty, or unsupported."""

    def __init__(self, message: str, details: dict[str, Any] | None = None) -> None:
        super().__init__("DECODER_INPUT_ERROR", message, details)


class DecoderStreamError(VideoDecodeError):
    """Raised when container opening, stream selection, or frame decoding fails."""

    def __init__(self, message: str, details: dict[str, Any] | None = None) -> None:
        super().__init__("DECODER_STREAM_ERROR", message, details)


@dataclass(frozen=True, slots=True)
class DecodedFrame:
    """Validated sequential frame contract with authoritative rational timestamps."""

    video_id: str
    frame_index: int
    pts: int | None
    time_base_num: int
    time_base_den: int
    timestamp_seconds: float | None
    width: int
    height: int
    pixel_format: str
    frame: np.ndarray
    is_duplicate_pts: bool = False


def _validate_input_path(file_path: str | Path) -> Path:
    raw = str(file_path)
    if "\x00" in raw:
        raise DecoderInputError("Input path contains null bytes.")
    path = Path(raw)
    if ".." in path.parts:
        raise DecoderInputError("Input path contains traversal segments.", {"path": raw})
    if not path.exists():
        raise DecoderInputError(f"Video file does not exist: {path}", {"path": raw})
    st = path.stat()
    if not stat.S_ISREG(st.st_mode):
        raise DecoderInputError(f"Input path is not a regular file: {path}", {"path": raw})
    if st.st_size <= 0:
        raise DecoderInputError(f"Video file is empty (0 bytes): {path}", {"path": raw})
    if path.suffix.lower() not in SUPPORTED_CONTAINERS:
        raise DecoderInputError(
            f"Unsupported container extension '{path.suffix.lower()}'.",
            {"extension": path.suffix.lower(), "supported": sorted(SUPPORTED_CONTAINERS)},
        )
    return path


class SequentialVideoDecoder:
    """Memory-bounded sequential video decoder preserving PTS and rational timebase."""

    def __init__(self, file_path: str | Path, video_id: str) -> None:
        self._path = _validate_input_path(file_path)
        self._video_id = video_id
        self._container: av.container.InputContainer | None = None
        self._closed = False

    @property
    def is_closed(self) -> bool:
        return self._closed

    def __enter__(self) -> SequentialVideoDecoder:
        return self

    def __exit__(self, exc_type: Any, exc_val: Any, exc_tb: Any) -> None:
        self.close()

    def close(self) -> None:
        """Release underlying PyAV container resources."""
        if self._container is not None:
            try:
                self._container.close()
            finally:
                self._container = None
        self._closed = True

    def iter_frames(self) -> Iterator[DecodedFrame]:
        """Yield DecodedFrame instances sequentially without loading the video into RAM."""
        try:
            self._container = av.open(str(self._path), mode="r")
        except av.FFmpegError as exc:
            raise DecoderStreamError(
                f"Failed to open video container: {self._path}",
                {"path": str(self._path), "error": str(exc)},
            ) from exc

        try:
            if not self._container.streams.video:
                raise DecoderStreamError(
                    f"No video stream found in {self._path}",
                    {"path": str(self._path)},
                )

            stream = self._container.streams.video[0]
            tb = stream.time_base
            if tb is None or tb.denominator == 0:
                raise DecoderStreamError(
                    "Video stream has invalid or missing time_base.",
                    {"path": str(self._path)},
                )
            tb_num = int(tb.numerator)
            tb_den = int(tb.denominator)

            frame_index = 0
            prev_pts: int | None = None

            for av_frame in self._container.decode(video=0):
                pts = int(av_frame.pts) if av_frame.pts is not None else None
                is_dup = pts is not None and prev_pts is not None and pts == prev_pts
                ts_sec = float(Fraction(pts * tb_num, tb_den)) if pts is not None else None
                if pts is not None:
                    prev_pts = pts

                arr = av_frame.to_ndarray()
                yield DecodedFrame(
                    video_id=self._video_id,
                    frame_index=frame_index,
                    pts=pts,
                    time_base_num=tb_num,
                    time_base_den=tb_den,
                    timestamp_seconds=ts_sec,
                    width=int(av_frame.width),
                    height=int(av_frame.height),
                    pixel_format=str(av_frame.format.name),
                    frame=arr,
                    is_duplicate_pts=is_dup,
                )
                frame_index += 1

            logger.info(
                "Decoded %d frames sequentially for video_id=%s",
                frame_index,
                self._video_id,
            )
        except av.FFmpegError as exc:
            raise DecoderStreamError(
                f"Stream decoding failed for {self._path}: {exc}",
                {"path": str(self._path), "error": str(exc)},
            ) from exc
        finally:
            self.close()
