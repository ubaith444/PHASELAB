"""1.8.2 Annotated Video Rendering with configurable overlays."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Sequence

import cv2
import numpy as np

from phaselab.delivery.integrator import SynchronizedFrameBundle


@dataclass(frozen=True)
class RenderConfig:
    """Configurable colors (BGR), thickness, and optional overlays."""

    affiliation_colors_bgr: dict[str, tuple[int, int, int]] = field(
        default_factory=lambda: {
            "HOME": (40, 40, 220),
            "AWAY": (220, 80, 30),
            "OFFICIAL": (0, 215, 255),
            "UNKNOWN": (160, 160, 160),
        }
    )
    ball_color_bgr: tuple[int, int, int] = (0, 255, 255)
    line_thickness: int = 2
    show_confidence: bool = True
    show_frame_info: bool = True


def render_annotated_video(
    frames_bgr: Sequence[np.ndarray],
    bundles: dict[int, SynchronizedFrameBundle],
    output_path: Path,
    fps: float = 25.0,
    config: RenderConfig | None = None,
    overwrite: bool = False,
) -> Path:
    """Render synchronized CV annotations onto frames and write MP4."""
    if output_path.exists() and not overwrite:
        raise FileExistsError(f"Refusing to overwrite existing video: {output_path}")
    if not frames_bgr:
        raise ValueError("Cannot render empty frame sequence")

    cfg = config or RenderConfig()
    output_path.parent.mkdir(parents=True, exist_ok=True)
    h, w = frames_bgr[0].shape[:2]
    fourcc = cv2.VideoWriter_fourcc(*"mp4v")
    writer = cv2.VideoWriter(str(output_path), fourcc, fps, (w, h))

    try:
        for f_idx, frame in enumerate(frames_bgr):
            canvas = frame.copy()
            bundle = bundles.get(f_idx)
            if bundle is not None:
                for trk in bundle.tracks:
                    cls = bundle.classifications.get(trk.track_id)
                    aff = cls.final_affiliation if cls else "UNKNOWN"
                    role = cls.final_role if cls else "UNKNOWN"
                    color = cfg.affiliation_colors_bgr.get(aff, (160, 160, 160))
                    p1 = (int(trk.x1), int(trk.y1))
                    p2 = (int(trk.x2), int(trk.y2))
                    cv2.rectangle(canvas, p1, p2, color, cfg.line_thickness)
                    label = f"{trk.track_id} {aff}/{role}"
                    if cfg.show_confidence:
                        label += f" {trk.confidence:.2f}"
                    cv2.putText(canvas, label, (p1[0], max(12, p1[1] - 4)), cv2.FONT_HERSHEY_SIMPLEX, 0.4, color, 1)

                if bundle.ball and bundle.ball.status == "DETECTED" and bundle.ball.x1 is not None:
                    bp1 = (int(bundle.ball.x1), int(bundle.ball.y1 or 0))
                    bp2 = (int(bundle.ball.x2 or 0), int(bundle.ball.y2 or 0))
                    cv2.rectangle(canvas, bp1, bp2, cfg.ball_color_bgr, cfg.line_thickness)

            if cfg.show_frame_info:
                ts_ms = bundle.timestamp_ms if bundle else (f_idx * 1000.0 / fps)
                cv2.putText(
                    canvas,
                    f"F:{f_idx} T:{ts_ms:.0f}ms",
                    (10, 22),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.55,
                    (255, 255, 255),
                    1,
                )
            writer.write(canvas)
    finally:
        writer.release()

    return output_path
