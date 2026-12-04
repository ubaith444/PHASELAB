"""Phase 1.3.4: Modular Python football-ball inference pipeline."""

from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Any, Iterable, Protocol

from pydantic import BaseModel, Field

from phaselab.core.detection.ball.contracts import (
    BallBoundingBox,
    BallCandidate,
    BallFrameObservation,
    BallInferenceMetadata,
    BallObservationStatus,
)

logger = logging.getLogger(__name__)


class BallPipelineConfig(BaseModel):
    """Reproducible configuration for ball-detection inference."""

    model_name: str = Field(default="yolo11n", min_length=1)
    model_version: str = Field(default="11.0.0", min_length=1)
    configuration_id: str = Field(default="ball_inference_1_3_4", min_length=1)
    weights_path: str = Field(default="yolo11n.pt", min_length=1)
    input_size: int = Field(default=640, gt=0)
    confidence_threshold: float = Field(default=0.35, ge=0.0, le=1.0)
    uncertain_threshold: float = Field(default=0.15, ge=0.0, le=1.0)
    device: str = Field(default="cpu", min_length=1)


@dataclass(frozen=True)
class FrameInput:
    """Decoded video frame with preserved PTS and original dimensions."""

    video_id: str
    frame_index: int
    pts: float
    image_width: int
    image_height: int
    frame_rgb: Any | None = None
    is_corrupted: bool = False
    error_reason: str | None = None


class BallDetectorBackend(Protocol):
    """Protocol for dedicated ball-detection model backends."""

    def predict(self, image: Any, input_size: int) -> list[dict[str, Any]]:
        """Return raw detections: [{'x1', 'y1', 'x2', 'y2', 'confidence', 'class_label'}]."""
        ...


def compute_letterbox_params(orig_w: int, orig_h: int, target_size: int) -> tuple[float, float, float]:
    """Compute (scale, pad_x, pad_y) for aspect-preserving letterbox resize."""
    if orig_w <= 0 or orig_h <= 0 or target_size <= 0:
        raise ValueError("orig_w, orig_h, and target_size must be positive.")
    scale = min(target_size / orig_w, target_size / orig_h)
    new_w = orig_w * scale
    new_h = orig_h * scale
    pad_x = (target_size - new_w) / 2.0
    pad_y = (target_size - new_h) / 2.0
    return scale, pad_x, pad_y


def restore_bbox_coordinates(
    x1: float,
    y1: float,
    x2: float,
    y2: float,
    scale: float,
    pad_x: float,
    pad_y: float,
    orig_w: int,
    orig_h: int,
) -> BallBoundingBox:
    """Restore letterboxed model coordinates back to original frame pixels."""
    rx1 = max(0.0, min(float(orig_w), (x1 - pad_x) / scale))
    ry1 = max(0.0, min(float(orig_h), (y1 - pad_y) / scale))
    rx2 = max(0.0, min(float(orig_w), (x2 - pad_x) / scale))
    ry2 = max(0.0, min(float(orig_h), (y2 - pad_y) / scale))
    return BallBoundingBox(
        x1=rx1,
        y1=ry1,
        x2=rx2,
        y2=ry2,
        centre_x=(rx1 + rx2) / 2.0,
        centre_y=(ry1 + ry2) / 2.0,
    )


class UltralyticsBallBackend:
    """Lazy-loading Ultralytics YOLO backend for ball detection."""

    def __init__(self, weights_path: str, device: str = "cpu") -> None:
        self._weights_path = weights_path
        self._device = device
        self._model: Any = None

    def _load(self) -> Any:
        if self._model is None:
            from ultralytics import YOLO  # type: ignore[import-untyped]

            self._model = YOLO(self._weights_path)
        return self._model

    def predict(self, image: Any, input_size: int) -> list[dict[str, Any]]:
        model = self._load()
        results = model.predict(image, imgsz=input_size, device=self._device, verbose=False)
        detections: list[dict[str, Any]] = []
        for res in results:
            if res.boxes is None:
                continue
            for box in res.boxes:
                xyxy = box.xyxy[0].tolist()
                conf = float(box.conf[0].item())
                detections.append(
                    {
                        "x1": float(xyxy[0]),
                        "y1": float(xyxy[1]),
                        "x2": float(xyxy[2]),
                        "y2": float(xyxy[3]),
                        "confidence": conf,
                        "class_label": "football",
                    }
                )
        return detections


class BallInferencePipeline:
    """End-to-end frame-level ball inference pipeline."""

    def __init__(self, config: BallPipelineConfig, backend: BallDetectorBackend) -> None:
        self.config = config
        self.backend = backend
        self.metadata = BallInferenceMetadata(
            model_name=config.model_name,
            model_version=config.model_version,
            configuration_id=config.configuration_id,
            schema_version="1.3.3",
            coordinate_convention="xyxy_abs_px",
        )

    def process_frame(self, frame: FrameInput) -> BallFrameObservation:
        """Process a single decoded frame into a validated BallFrameObservation."""
        if frame.is_corrupted or frame.frame_rgb is None:
            reason = frame.error_reason or "corrupted_or_missing_frame"
            logger.warning("Invalid frame %s[%d]: %s", frame.video_id, frame.frame_index, reason)
            return BallFrameObservation(
                video_id=frame.video_id,
                frame_index=frame.frame_index,
                pts=frame.pts,
                image_width=frame.image_width,
                image_height=frame.image_height,
                status=BallObservationStatus.INVALID_FRAME,
                reason=reason,
                metadata=self.metadata,
            )

        try:
            scale, pad_x, pad_y = compute_letterbox_params(
                frame.image_width, frame.image_height, self.config.input_size
            )
            raw_preds = self.backend.predict(frame.frame_rgb, self.config.input_size)
        except Exception as exc:
            logger.exception("Model inference failed on %s[%d]", frame.video_id, frame.frame_index)
            return BallFrameObservation(
                video_id=frame.video_id,
                frame_index=frame.frame_index,
                pts=frame.pts,
                image_width=frame.image_width,
                image_height=frame.image_height,
                status=BallObservationStatus.INVALID_FRAME,
                reason=f"inference_error: {exc}",
                metadata=self.metadata,
            )

        candidates: list[BallCandidate] = []
        for idx, pred in enumerate(raw_preds):
            try:
                bbox = restore_bbox_coordinates(
                    x1=float(pred["x1"]),
                    y1=float(pred["y1"]),
                    x2=float(pred["x2"]),
                    y2=float(pred["y2"]),
                    scale=scale,
                    pad_x=pad_x,
                    pad_y=pad_y,
                    orig_w=frame.image_width,
                    orig_h=frame.image_height,
                )
                cand = BallCandidate(
                    candidate_id=f"{frame.video_id}_{frame.frame_index}_c{idx}",
                    bbox=bbox,
                    confidence=float(pred["confidence"]),
                    class_label=str(pred.get("class_label", "football")),
                )
                candidates.append(cand)
            except Exception as exc:
                logger.warning(
                    "Dropped invalid candidate %d on %s[%d]: %s",
                    idx,
                    frame.video_id,
                    frame.frame_index,
                    exc,
                )

        if not candidates:
            return BallFrameObservation(
                video_id=frame.video_id,
                frame_index=frame.frame_index,
                pts=frame.pts,
                image_width=frame.image_width,
                image_height=frame.image_height,
                status=BallObservationStatus.NOT_DETECTED,
                metadata=self.metadata,
            )

        best = max(candidates, key=lambda c: c.confidence)
        if best.confidence >= self.config.confidence_threshold:
            return BallFrameObservation(
                video_id=frame.video_id,
                frame_index=frame.frame_index,
                pts=frame.pts,
                image_width=frame.image_width,
                image_height=frame.image_height,
                status=BallObservationStatus.DETECTED,
                selected_bbox=best.bbox,
                confidence=best.confidence,
                candidates=tuple(candidates),
                metadata=self.metadata,
            )

        if best.confidence >= self.config.uncertain_threshold:
            return BallFrameObservation(
                video_id=frame.video_id,
                frame_index=frame.frame_index,
                pts=frame.pts,
                image_width=frame.image_width,
                image_height=frame.image_height,
                status=BallObservationStatus.UNCERTAIN,
                candidates=tuple(candidates),
                reason="below_confidence_threshold",
                metadata=self.metadata,
            )

        return BallFrameObservation(
            video_id=frame.video_id,
            frame_index=frame.frame_index,
            pts=frame.pts,
            image_width=frame.image_width,
            image_height=frame.image_height,
            status=BallObservationStatus.NOT_DETECTED,
            candidates=tuple(candidates),
            metadata=self.metadata,
        )

    def process_frames(self, frames: Iterable[FrameInput]) -> list[BallFrameObservation]:
        """Process a stream of frames, returning one observation per frame."""
        return [self.process_frame(frame) for frame in frames]
