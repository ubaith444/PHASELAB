# PHASELAB — Configurable Frame Sampling (Phase 1.1.4)

## Architecture
`FrameSampler` in `phaselab.video.sampling` operates as an O(1)-memory streaming filter over `Iterable[DecodedFrame]` (and via `sample_video(decoder, settings)`). It preserves original `frame_index`, `pts`, `time_base_num`, `time_base_den`, `timestamp_seconds`, and native `frame` arrays without full-video RAM buffering.

## Supported Strategies
1. `every_frame`: Yields every decoded frame.
2. `frame_interval`: Yields every Nth decoded frame (`frame_interval`), with optional `preserve_last_frame`.
3. `target_fps`: Yields frames at `1.0 / target_fps` intervals using `timestamp_seconds` (PTS × timebase).
4. `time_interval`: Yields frames at `time_interval_seconds` intervals using `timestamp_seconds`.
5. `explicit_timestamps`: Selects frames matching `explicit_timestamps` within `tolerance_seconds` using `selection_policy` (`nearest`, `first_after`, `last_before`).

## Edge-Case & Timestamp Policy
- **Missing PTS (`None`):** Skipped in timestamp-based strategies with a warning; included in `every_frame`/`frame_interval`.
- **Duplicate / Non-Monotonic PTS:** Deduplicated by `frame_index` (never selects the same frame twice); non-monotonic timestamps are logged and skipped.
- **First/Last Frame:** Controlled via `preserve_first_frame` and `preserve_last_frame`.

## Example Configuration (`SamplingSettings`)
```yaml
sampling:
  strategy: target_fps
  target_fps: 5.0
  frame_interval: null
  time_interval_seconds: null
  explicit_timestamps: []
  preserve_first_frame: true
  preserve_last_frame: false
  timestamp_source: pts
  selection_policy: nearest
  tolerance_seconds: 0.1
```

## Evaluation Report
- **Test Command:** `pytest python/tests/test_frame_sampling.py python/tests/test_config.py -v`
- **Result:** **22 passed** (10 sampling tests + 12 config tests) in `1.09s`.
- **Strategy Verification:**
  - `every_frame` on `[0.0, 0.1, 0.2, 0.3]` -> `[0, 1, 2, 3]`.
  - `frame_interval=2, preserve_last_frame=True` on 4 frames -> `[0, 2, 3]`.
  - `target_fps=5.0` on 10 fps stream -> `[0, 2, 4, 6, 8]`.
  - `time_interval=0.3, preserve_first_frame=False` on 10 fps stream -> `[3, 6, 9]`.
  - `explicit_timestamps=[0.18, 0.52, 2.5], tol=0.05, nearest` -> `[1, 2]` (out-of-range `2.5` excluded).
- **Determinism:** Repeated `sample_video` runs on CFR MP4 produced identical `frame_index` lists.
- **VFR Verification:** Real FFmpeg VFR MKV fixture sampled cleanly with preserved `pts` and `time_base_den > 0`.
- **Memory Observation:** 500-frame stream (`320x240`) peaked at `< 5 MiB` traced Python memory.
- **Limitations:** `explicit_timestamps` assumes non-negative targets; non-monotonic PTS frames are skipped rather than re-ordered.
