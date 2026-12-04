"""Bounded producer-consumer video processing pipeline (Phase 1.1.6)."""

from __future__ import annotations

import logging
import queue
import threading
import time
import tracemalloc
from collections.abc import Callable, Iterable
from typing import TypeVar

from phaselab.video.decoder import DecodedFrame
from phaselab.video.pipeline.contracts import (
    PipelineCancelledError,
    PipelineMetrics,
    PipelineSettings,
)

logger = logging.getLogger(__name__)

T = TypeVar("T")
_EOS = object()


class BoundedVideoPipeline:
    """Memory-bounded producer-consumer pipeline with backpressure and clean cancellation."""

    def __init__(self, settings: PipelineSettings | None = None) -> None:
        self._settings = settings or PipelineSettings()
        self._cancel_event = threading.Event()

    def cancel(self) -> None:
        """Signal cooperative cancellation to both producer and consumer."""
        self._cancel_event.set()

    def run(
        self,
        frame_source: Iterable[DecodedFrame],
        consumer_fn: Callable[[DecodedFrame], T],
        *,
        on_output: Callable[[T], None] | None = None,
        track_memory: bool = True,
    ) -> PipelineMetrics:
        """Execute producer-consumer processing and return PipelineMetrics."""
        self._cancel_event.clear()
        s = self._settings
        q: queue.Queue[object] = queue.Queue(maxsize=s.queue_capacity)

        producer_exc: list[BaseException] = []
        frames_decoded = 0
        frames_processed = 0
        processing_failures = 0
        peak_depth = 0
        producer_time = 0.0
        consumer_time = 0.0
        depth_lock = threading.Lock()

        def _update_peak() -> None:
            nonlocal peak_depth
            d = q.qsize()
            with depth_lock:
                if d > peak_depth:
                    peak_depth = d

        def _producer() -> None:
            nonlocal frames_decoded, producer_time
            t0 = time.perf_counter()
            try:
                for frame in frame_source:
                    if self._cancel_event.is_set():
                        break
                    while not self._cancel_event.is_set():
                        try:
                            q.put(frame, timeout=min(0.05, s.put_timeout_sec))
                            frames_decoded += 1
                            _update_peak()
                            break
                        except queue.Full:
                            continue
            except BaseException as exc:  # noqa: BLE001
                producer_exc.append(exc)
                self._cancel_event.set()
            finally:
                producer_time = time.perf_counter() - t0
                while True:
                    try:
                        q.put(_EOS, timeout=0.05)
                        break
                    except queue.Full:
                        if self._cancel_event.is_set():
                            # Drain one item to guarantee EOS delivery without deadlock
                            try:
                                q.get_nowait()
                            except queue.Empty:
                                pass

        was_tracing = tracemalloc.is_tracing()
        if track_memory and not was_tracing:
            tracemalloc.start()

        t_start = time.perf_counter()
        producer_thread = threading.Thread(target=_producer, name="phaselab-producer", daemon=True)
        producer_thread.start()

        c_start = time.perf_counter()
        try:
            while True:
                if self._cancel_event.is_set() and producer_exc:
                    raise producer_exc[0]
                if self._cancel_event.is_set():
                    raise PipelineCancelledError()

                try:
                    item = q.get(timeout=min(0.05, s.get_timeout_sec))
                except queue.Empty:
                    if not producer_thread.is_alive() and q.empty():
                        break
                    continue

                if item is _EOS:
                    break

                assert isinstance(item, DecodedFrame)
                try:
                    result = consumer_fn(item)
                    if on_output is not None:
                        on_output(result)
                    frames_processed += 1
                except BaseException:
                    processing_failures += 1
                    self._cancel_event.set()
                    raise
        finally:
            consumer_time = time.perf_counter() - c_start
            producer_thread.join(timeout=2.0)
            total_time = time.perf_counter() - t_start
            peak_mem = 0
            if track_memory:
                _, peak_mem = tracemalloc.get_traced_memory()
                if not was_tracing:
                    tracemalloc.stop()

        if producer_exc:
            raise producer_exc[0]

        metrics = PipelineMetrics(
            frames_decoded=frames_decoded,
            frames_processed=frames_processed,
            processing_failures=processing_failures,
            queue_capacity=s.queue_capacity,
            current_queue_depth=q.qsize(),
            peak_queue_depth=peak_depth,
            producer_fps=round(frames_decoded / producer_time, 2) if producer_time > 0 else 0.0,
            consumer_fps=round(frames_processed / consumer_time, 2) if consumer_time > 0 else 0.0,
            duration_sec=round(total_time, 4),
            peak_memory_bytes=peak_mem,
        )
        logger.info("Pipeline completed: %s", metrics.model_dump())
        return metrics
