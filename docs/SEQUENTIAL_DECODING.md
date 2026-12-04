# PHASELAB — Sequential Video Decoding (Phase 1.1.3)

## Architecture
`SequentialVideoDecoder` in `phaselab.video.decoder` wraps PyAV (`av.open` + `container.decode(video=0)`) as a context-managed generator (`iter_frames()`). Frames are yielded one at a time without loading the full video into memory, and the container is always closed in `finally` (including on `GeneratorExit` or decode errors).

## Timestamp Policy
- Rational `time_base_num` and `time_base_den` from `stream.time_base` are authoritative.
- `timestamp_seconds` is derived as `float(Fraction(pts * time_base_num, time_base_den))` when `pts is not None`.
- Nominal FPS is never used for timestamps.
- Missing PTS (`None`) yields `pts=None, timestamp_seconds=None` (never interpolated).
- Duplicate PTS values are flagged via `is_duplicate_pts=True`.

## `DecodedFrame` Contract
Fields: `video_id`, `frame_index`, `pts`, `time_base_num`, `time_base_den`, `timestamp_seconds`, `width`, `height`, `pixel_format`, `frame` (`np.ndarray` in native pixel format/dimensions), `is_duplicate_pts`.

## Error Handling
- `DecoderInputError`: missing, empty, non-regular, traversal (`..` / null bytes), or unsupported container extension.
- `DecoderStreamError`: container open failure, missing video stream, invalid timebase, or PyAV `FFmpegError`.

## Supported Formats & Limitations
- Supports `.mp4`, `.mov`, `.mkv`, `.avi`.
- Decodes primary video stream (`video=0`) only; no sampling, resizing, or color conversion.

## Test Results
`pytest python/tests/test_video_decoder.py -v`: **9 passed** in 1.29s.

## Benchmark (Measured)
- **Environment:** Windows 11 (AMD64), Python 3.12.10, PyAV 19.0.2, NumPy 2.5.5, FFmpeg 9.1
- **Fixture:** 640×480, 25 fps, 50 frames (`mpeg4` MP4)
- **Throughput:** `1413.11 fps` (`0.0354s` wall time)
- **CPU:** `0.0469s` process time (`132.5%` multi-thread utilization)
- **Peak Traced Python Memory:** `0.90 MiB`
