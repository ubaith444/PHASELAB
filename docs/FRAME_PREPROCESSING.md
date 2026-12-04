# PHASELAB — Frame Preprocessing & Resizing (Phase 1.1.5)

## Architecture
`FramePreprocessor` in `phaselab.video.preprocessing` transforms `DecodedFrame` objects into `PreprocessedFrame` objects with `SpatialTransform` metadata, without mutating source frames.

## Coordinate Transformations
`SpatialTransform` provides `forward_box(x1, y1, x2, y2)` (original -> output) and `inverse_box(x1, y1, x2, y2)` (output -> original), accounting for `scale_x`, `scale_y`, `pad_left`, `pad_top`, and boundary clipping.

## Configuration (`PreprocessingSettings`)
Supports `resize_enabled`, `max_width`, `max_height`, `preserve_aspect_ratio`, `allow_upscale`, `letterbox_enabled`, `target_width`, `target_height`, `interpolation` (`nearest`, `linear`, `area`, `cubic`), `input_color_format` / `output_color_format` (`rgb`, `bgr`), and `output_dtype` (`uint8`, `float32`).

## Test Results
`pytest python/tests/test_frame_preprocessing.py python/tests/test_config.py -v`: **17 passed** in `0.96s`.

## Benchmark (Measured: 1920×1080 → 640×640 Letterbox, 100 frames)
- `linear`: `749.3 fps` (`1.33 ms/frame`), peak traced RAM `1.83 MiB`
- `area`: `364.4 fps` (`2.74 ms/frame`), peak traced RAM `1.83 MiB`
