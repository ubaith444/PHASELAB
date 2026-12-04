# PHASELAB — Bounded Producer-Consumer Processing (Phase 1.1.6)

## Architecture
`BoundedVideoPipeline` in `phaselab.video.pipeline` decouples sequential decoding (producer thread) from frame processing (consumer on caller thread) via a bounded `queue.Queue(maxsize=queue_capacity)` and cooperative `threading.Event` cancellation.

- **Backpressure:** Producer blocks on `q.put(..., timeout=0.05)` when full, polling `cancel_event` to prevent deadlocks.
- **Exception & Cancellation Propagation:** Any producer or consumer exception sets `cancel_event`, drains/delivers `_EOS`, joins the producer thread, and re-raises the original exception.

## Memory-Bound Model
Peak in-flight frame memory is bounded by `(queue_capacity + 2) * frame_bytes` (queued frames + 1 frame in decoder + 1 frame in consumer), independent of total video duration.

## Test Results
`pytest python/tests/test_bounded_pipeline.py -v`: **9 passed** in `1.03s`.

## Benchmark Results (Measured)
- **Environment:** Windows 11 (AMD64), Python 3.12.10, PyAV 19.0.2, OpenCV 5.1.0, NumPy 2.5.5, FFmpeg 9.1
- **Fixture:** 640×480, 25 fps, 50 frames (`mpeg4` MP4), consumer `cv2.resize(..., (320, 240))`
  - **Sequential (no queue):** `1117.2 fps` (`0.0448s`), peak traced RAM `0.97 MiB`
  - **Bounded (`cap=2`):** `1731.07 fps` (`0.0294s`), `peak_q=1/2`, peak traced RAM `1.47 MiB`
  - **Bounded (`cap=8`):** `1607.34 fps` (`0.0315s`), `peak_q=1/8`, peak traced RAM `1.47 MiB`
  - **Bounded (`cap=32`):** `1598.59 fps` (`0.0318s`), `peak_q=1/32`, peak traced RAM `1.47 MiB`
