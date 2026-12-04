# PHASELAB — Video Metadata Extraction (Phase 1.1.2)

## Overview
`phaselab.video.metadata_extractor.extract_video_metadata` extracts structured container, video-stream, and audio-stream metadata using `ffprobe` via `subprocess.run(..., shell=False, timeout=...)`.

## Timestamp & VFR Policy
- Preserves raw `time_base`, `start_time_sec`, `avg_frame_rate` (`avg_fps`), and `r_frame_rate` (`nominal_fps`).
- Never computes authoritative frame timestamps from nominal FPS.
- Classifies `frame_rate_mode` as `CFR` (`|avg_fps - nominal_fps| <= 0.05`), `VFR`, or `UNKNOWN`.
- Unavailable FFprobe fields are represented as `None`, never fabricated.

## Representative JSON Output
```json
{
  "video_id": "vid_sample",
  "extraction_status": "SUCCESS",
  "container": {
    "format_name": "mov,mp4,m4a,3gp,3g2,mj2",
    "format_long_name": "QuickTime / MOV",
    "duration_sec": 0.4,
    "file_size_bytes": 12480,
    "bit_rate": 249600,
    "start_time_sec": 0.0
  },
  "video_streams": [
    {
      "stream_index": 0,
      "codec_name": "mpeg4",
      "width": 320,
      "height": 240,
      "pixel_format": "yuv420p",
      "avg_frame_rate": "25/1",
      "avg_fps": 25.0,
      "r_frame_rate": "25/1",
      "nominal_fps": 25.0,
      "time_base": "1/12800",
      "start_time_sec": 0.0,
      "nb_frames": 10,
      "duration_sec": 0.4,
      "bit_rate": 180000,
      "frame_rate_mode": "CFR"
    }
  ],
  "audio_streams": [],
  "errors": []
}
```

## Dependencies & Limitations
- Requires `ffprobe` on `PATH` (or passed via `ffprobe_bin`).
- `nb_frames` and stream `bit_rate` may be `None` for containers/codecs that do not record them in headers (e.g., MKV).

## Test Execution
```bash
pytest python/tests/test_video_metadata_extraction.py -v
```
Result: **12 passed** (including real FFprobe integration across MP4, MOV, MKV, AVI, and VFR fixtures).
