"""Phase 1.3.4: Production-oriented Ball Detection Integration Pipeline."""

from __future__ import annotations

import json
from enum import Enum
from pathlib import Path

import cv2
import numpy as np
from pydantic import BaseModel, Field, model_validator

from phaselab.models.ball_detection.detector import PretrainedBallDetector


class BallDetectionStatus(str, Enum):
    DETECTED = "detected"
    MISSING = "missing"
    ERROR = "error"


class BallVisibilityState(str, Enum):
    VISIBLE = "visible"
    PARTIALLY_OCCLUDED = "partially_occluded"
    UNKNOWN = "unknown"


class IntegratedBallBox(BaseModel):
    """Validated ball bounding box and center coordinates in original video space."""

    x1: float = Field(ge=0.0)
    y1: float = Field(ge=0.0)
    x2: float = Field(gt=0.0)
    y2: float = Field(gt=0.0)
    center_x: float = Field(ge=0.0)
    center_y: float = Field(ge=0.0)
    confidence: float = Field(ge=0.0, le=1.0)

    @model_validator(mode="after")
    def _validate_order(self) -> IntegratedBallBox:
        if self.x2 <= self.x1 or self.y2 <= self.y1:
            raise ValueError("Invalid bounding box: x2 > x1 and y2 > y1 required.")
        return self


class IntegratedBallFrameResult(BaseModel):
    """Frame-level ball detection contract."""

    frame_number: int = Field(ge=0)
    timestamp_sec: float = Field(ge=0.0)
    width: int = Field(gt=0)
    height: int = Field(gt=0)
    status: BallDetectionStatus
    visibility: BallVisibilityState = BallVisibilityState.UNKNOWN
    model_version: str = Field(min_length=1)
    detections: list[IntegratedBallBox] = Field(default_factory=list)
    error: str | None = None

    @model_validator(mode="after")
    def _validate_status_consistency(self) -> IntegratedBallFrameResult:
        if self.status == BallDetectionStatus.DETECTED and len(self.detections) == 0:
            raise ValueError("DETECTED status requires at least one detection.")
        if self.status in (BallDetectionStatus.MISSING, BallDetectionStatus.ERROR) and len(self.detections) > 0:
            raise ValueError(f"{self.status.value} status must not contain fabricated detections.")
        return self


def clamp_and_center_box(
    x1: float,
    y1: float,
    x2: float,
    y2: float,
    width: int,
    height: int,
    confidence: float,
) -> IntegratedBallBox | None:
    """Clamp coordinates to frame bounds and compute accurate center."""
    cx1 = max(0.0, min(float(x1), float(width)))
    cy1 = max(0.0, min(float(y1), float(height)))
    cx2 = max(0.0, min(float(x2), float(width)))
    cy2 = max(0.0, min(float(y2), float(height)))
    if cx2 <= cx1 or cy2 <= cy1:
        return None
    return IntegratedBallBox(
        x1=round(cx1, 3),
        y1=round(cy1, 3),
        x2=round(cx2, 3),
        y2=round(cy2, 3),
        center_x=round((cx1 + cx2) / 2.0, 3),
        center_y=round((cy1 + cy2) / 2.0, 3),
        confidence=round(float(confidence), 6),
    )


class BallDetectionPipeline:
    """Independent ball detection pipeline (no tracking, no player coupling)."""

    def __init__(self, detector: PretrainedBallDetector, model_version: str = "yolo11n-1.0.0") -> None:
        self.detector = detector
        self.model_version = model_version

    def process_frame(
        self,
        frame: np.ndarray,
        frame_number: int,
        timestamp_sec: float,
        visibility: BallVisibilityState = BallVisibilityState.UNKNOWN,
    ) -> IntegratedBallFrameResult:
        """Run ball detection on a single frame without inferring occlusion from confidence."""
        pred = self.detector.predict_frame(
            frame=frame,
            frame_id=f"f{frame_number:06d}",
            frame_index=frame_number,
        )
        if pred.error is not None:
            return IntegratedBallFrameResult(
                frame_number=frame_number,
                timestamp_sec=round(timestamp_sec, 6),
                width=pred.width,
                height=pred.height,
                status=BallDetectionStatus.ERROR,
                visibility=BallVisibilityState.UNKNOWN,
                model_version=self.model_version,
                detections=[],
                error=pred.error,
            )

        boxes: list[IntegratedBallBox] = []
        for d in pred.detections:
            box = clamp_and_center_box(
                d.x1, d.y1, d.x2, d.y2, pred.width, pred.height, d.confidence
            )
            if box is not None:
                boxes.append(box)

        status = BallDetectionStatus.DETECTED if boxes else BallDetectionStatus.MISSING
        return IntegratedBallFrameResult(
            frame_number=frame_number,
            timestamp_sec=round(timestamp_sec, 6),
            width=pred.width,
            height=pred.height,
            status=status,
            visibility=visibility,
            model_version=self.model_version,
            detections=boxes,
        )


def run_video_ball_detection(
    video_path: Path,
    pipeline: BallDetectionPipeline,
    output_mp4_path: Path | None = None,
    output_json_path: Path | None = None,
) -> list[IntegratedBallFrameResult]:
    """Process a video, preserving timing/dimensions, and export annotated MP4 + JSON."""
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
        raise ValueError(f"Invalid video dimensions ({w}x{h}).")

    writer = None
    if output_mp4_path is not None:
        output_mp4_path.parent.mkdir(parents=True, exist_ok=True)
        fourcc = cv2.VideoWriter_fourcc(*"mp4v")
        writer = cv2.VideoWriter(str(output_mp4_path), fourcc, fps, (w, h))

    results: list[IntegratedBallFrameResult] = []
    frame_idx = 0
    try:
        while True:
            ret, frame = cap.read()
            if not ret:
                break
            ts_sec = frame_idx / fps if fps > 0.0 else 0.0
            res = pipeline.process_frame(frame, frame_number=frame_idx, timestamp_sec=ts_sec)
            results.append(res)

            if writer is not None:
                annotated = frame.copy()
                cv2.putText(
                    annotated,
                    f"f={frame_idx} t={ts_sec:.2f}s",
                    (10, 22),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.55,
                    (255, 255, 255),
                    1,
                    cv2.LINE_AA,
                )
                for b in res.detections:
                    cv2.rectangle(annotated, (int(b.x1), int(b.y1)), (int(b.x2), int(b.y2)), (0, 255, 255), 2)
                    cv2.circle(annotated, (int(b.center_x), int(b.center_y)), 3, (0, 0, 255), -1)
                    cv2.putText(
                        annotated,
                        f"{b.confidence:.2f}",
                        (int(b.x1), max(15, int(b.y1) - 5)),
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
        if writer is not None:
            writer.release()

    if output_json_path is not None:
        output_json_path.parent.mkdir(parents=True, exist_ok=True)
        output_json_path.write_text(
            json.dumps([r.model_dump(mode="json") for r in results], indent=2),
            encoding="utf-8",
        )

    return results
