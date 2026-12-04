"""1.8.6 Benchmark: annotated video rendering throughput (FPS) and API latency."""

from __future__ import annotations

import tempfile
import time
from pathlib import Path

import numpy as np

from phaselab.data.contracts import PlayerDetectionContract, TeamClassificationContract, TrackingObservationContract
from phaselab.delivery.integrator import integrate_cv_outputs
from phaselab.delivery.renderer import render_annotated_video


def main() -> None:
    n_frames = 50
    p_dets = [
        PlayerDetectionContract(
            detection_id=f"d_{f}_{t}", job_id="j1", video_id="v1", frame_index=f,
            timestamp_ms=f * 40.0, x1=50 + t * 40, y1=100, x2=80 + t * 40, y2=200, confidence=0.9,
        )
        for f in range(n_frames) for t in range(10)
    ]
    trks = [
        TrackingObservationContract(
            observation_id=f"o_{f}_{t}", job_id="j1", video_id="v1", frame_index=f,
            timestamp_ms=f * 40.0, detection_id=f"d_{f}_{t}", track_id=f"trk_{t}",
            x1=50 + t * 40, y1=100, x2=80 + t * 40, y2=200, confidence=0.9,
        )
        for f in range(n_frames) for t in range(10)
    ]
    clss = [
        TeamClassificationContract(
            job_id="j1", track_id=f"trk_{t}", predicted_affiliation="HOME" if t < 5 else "AWAY",
            predicted_role="OUTFIELD_PLAYER", final_affiliation="HOME" if t < 5 else "AWAY",
            final_role="OUTFIELD_PLAYER", is_verified=True, confidence=0.95,
        )
        for t in range(10)
    ]

    t0 = time.perf_counter()
    bundles = integrate_cv_outputs(p_dets, trks, clss, [])
    t_join = (time.perf_counter() - t0) * 1000.0

    frames = [np.zeros((720, 1280, 3), dtype=np.uint8) for _ in range(n_frames)]
    with tempfile.TemporaryDirectory() as tmp:
        t1 = time.perf_counter()
        render_annotated_video(frames, bundles, Path(tmp) / "bench.mp4", fps=25.0)
        t_render = time.perf_counter() - t1

    print(
        f"Integration (500 obs / 50 frames): {t_join:.2f}ms | "
        f"Rendering (50x 720p frames, 10 tracks/frame): {t_render:.2f}s ({n_frames / t_render:.1f} FPS)"
    )


if __name__ == "__main__":
    main()
