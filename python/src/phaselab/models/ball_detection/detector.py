"""Independent pretrained sports-ball detector for Phase 1.3.2."""

from __future__ import annotations

import time
from pathlib import Path
from typing import Any

import cv2
import numpy as np
from pydantic import BaseModel, Field

from phaselab.models.ball_detection.schema import (
    COCO_SPORTS_BALL_CLASS_ID,
    COCO_SPORTS_BALL_CLASS_NAME,
    BallDetectionPrediction,
    BallFramePrediction,
)


class BallDetectorConfig(BaseModel):
    """Configuration for pretrained sports-ball inference."""

    model_name: str = "yolo11n"
    weights_path: str = "yolo11n.pt"
    device: str = "cpu"
    imgsz: int = Field(default=640, gt=0)
    conf_threshold: float = Field(default=0.25, ge=0.0, le=1.0)
    iou_threshold: float = Field(default=0.45, ge=0.0, le=1.0)
    max_detections: int = Field(default=20, ge=1)
    target_class_id: int = COCO_SPORTS_BALL_CLASS_ID


class PretrainedBallDetector:
    """Independent sports-ball detector wrapping Ultralytics YOLO (COCO class 32)."""

    def __init__(
        self,
        config: BallDetectorConfig | None = None,
        model_backend: Any | None = None,
    ) -> None:
        self.config = config or BallDetectorConfig()
        if model_backend is not None:
            self._model = model_backend
        else:
            from ultralytics import YOLO

            weights = Path(self.config.weights_path)
            if not weights.exists():
                raise FileNotFoundError(f"Model weights not found: {weights}")
            self._model = YOLO(str(weights))

    def predict_frame(
        self,
        frame: np.ndarray,
        frame_id: str,
        frame_index: int = 0,
    ) -> BallFramePrediction:
        """Run ball-only inference on a single BGR frame, preserving original resolution."""
        if frame is None or not isinstance(frame, np.ndarray) or frame.size == 0 or frame.ndim < 2:
            return BallFramePrediction(
                frame_id=frame_id,
                frame_index=frame_index,
                width=1,
                height=1,
                latency_ms=0.0,
                detections=[],
                error="Invalid or empty frame.",
            )

        h, w = frame.shape[:2]
        t0 = time.perf_counter()
        try:
            results = self._model.predict(
                source=frame,
                conf=self.config.conf_threshold,
                iou=self.config.iou_threshold,
                imgsz=self.config.imgsz,
                device=self.config.device,
                classes=[self.config.target_class_id],
                max_det=self.config.max_detections,
                verbose=False,
            )
            latency_ms = (time.perf_counter() - t0) * 1000.0
        except Exception as exc:
            latency_ms = (time.perf_counter() - t0) * 1000.0
            return BallFramePrediction(
                frame_id=frame_id,
                frame_index=frame_index,
                width=int(w),
                height=int(h),
                latency_ms=round(latency_ms, 3),
                detections=[],
                error=f"Inference failed: {exc}",
            )

        detections: list[BallDetectionPrediction] = []
        if results:
            boxes = getattr(results[0], "boxes", None)
            if boxes is not None and len(boxes) > 0:
                xyxy_list = boxes.xyxy.tolist()
                conf_list = boxes.conf.tolist()
                cls_list = boxes.cls.tolist()
                for xyxy, conf, cls_id in zip(xyxy_list, conf_list, cls_list):
                    if int(cls_id) != self.config.target_class_id:
                        continue
                    x1, y1, x2, y2 = [float(v) for v in xyxy]
                    x1 = max(0.0, min(x1, float(w)))
                    y1 = max(0.0, min(y1, float(h)))
                    x2 = max(0.0, min(x2, float(w)))
                    y2 = max(0.0, min(y2, float(h)))
                    if x2 <= x1 or y2 <= y1:
                        continue
                    detections.append(
                        BallDetectionPrediction(
                            x1=x1,
                            y1=y1,
                            x2=x2,
                            y2=y2,
                            confidence=float(conf),
                            class_id=self.config.target_class_id,
                            class_name=COCO_SPORTS_BALL_CLASS_NAME,
                        )
                    )

        return BallFramePrediction(
            frame_id=frame_id,
            frame_index=frame_index,
            width=int(w),
            height=int(h),
            latency_ms=round(latency_ms, 3),
            detections=detections,
        )


def export_annotated_video(
    video_path: Path,
    output_path: Path,
    detector: PretrainedBallDetector,
    match_id: str = "match",
) -> list[BallFramePrediction]:
    """Run ball detection on a video and export an annotated MP4 preserving original resolution."""
    if not video_path.exists():
        raise FileNotFoundError(f"Video not found: {video_path}")

    cap = cv2.VideoCapture(str(video_path))
    if not cap.isOpened():
        raise RuntimeError(f"Failed to open video: {video_path}")

    fps = float(cap.get(cv2.CAP_PROP_FPS) or 25.0)
    w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH) or 0)
    h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT) or 0)
    if w <= 0 or h <= 0:
        cap.release()
        raise ValueError(f"Invalid video dimensions ({w}x{h}) for {video_path}")

    output_path.parent.mkdir(parents=True, exist_ok=True)
    fourcc = cv2.VideoWriter_fourcc(*"mp4v")
    writer = cv2.VideoWriter(str(output_path), fourcc, fps, (w, h))
    if not writer.isOpened():
        cap.release()
        raise RuntimeError(f"Failed to open VideoWriter: {output_path}")

    predictions: list[BallFramePrediction] = []
    frame_idx = 0
    try:
        while True:
            ret, frame = cap.read()
            if not ret:
                break
            pred = detector.predict_frame(
                frame=frame,
                frame_id=f"{match_id}_f{frame_idx:06d}",
                frame_index=frame_idx,
            )
            predictions.append(pred)
            annotated = frame.copy()
            for det in pred.detections:
                cv2.rectangle(
                    annotated,
                    (int(det.x1), int(det.y1)),
                    (int(det.x2), int(det.y2)),
                    (0, 255, 255),
                    2,
                )
                cv2.putText(
                    annotated,
                    f"ball {det.confidence:.2f}",
                    (int(det.x1), max(15, int(det.y1) - 6)),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.5,
                    (0, 255, 255),
                    1,
                    cv2.LINE_AA,
                )
            writer.write(annotated)
            frame_idx += 1
    finally:
        cap.release()
        writer.release()

    return predictions
