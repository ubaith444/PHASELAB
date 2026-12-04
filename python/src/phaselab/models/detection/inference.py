"""Single-frame YOLO11n inference engine for Phase 1.2 player detection."""

from __future__ import annotations

import logging
import time
import uuid
from dataclasses import dataclass

from phaselab.models.detection.config import DetectionSettings
from phaselab.models.detection.loader import LoadedModel, ModelLoader
from phaselab.models.detection.postprocess import (
    RawDetectionRecord,
    filter_and_restore_detections,
)
from phaselab.models.detection.provenance import build_provenance
from phaselab.models.detection.schemas import FrameDetections, InferenceError
from phaselab.video.preprocessing.config import ColorFormat, PreprocessingSettings
from phaselab.video.preprocessing.contracts import PreprocessedFrame
from phaselab.video.preprocessing.preprocessor import FramePreprocessor
from phaselab.video.decoder import DecodedFrame

logger = logging.getLogger(__name__)


@dataclass(frozen=True, slots=True)
class DetectionTiming:
    """Per-frame latency breakdown in milliseconds."""

    preprocess_ms: float
    inference_ms: float
    postprocess_ms: float
    total_ms: float


class PlayerDetector:
    """Decoupled single-frame person/player-candidate detector using YOLO11n."""

    def __init__(
        self,
        settings: DetectionSettings | None = None,
        preprocessor: FramePreprocessor | None = None,
    ) -> None:
        self.settings = settings or DetectionSettings()
        self._loaded: LoadedModel = ModelLoader.get_model(self.settings)
        self._preprocessor = preprocessor or FramePreprocessor(
            PreprocessingSettings(
                resize_enabled=True,
                preserve_aspect_ratio=True,
                letterbox_enabled=True,
                target_width=self.settings.imgsz,
                target_height=self.settings.imgsz,
                output_color_format=ColorFormat.BGR,
                output_dtype="uint8",
            )
        )
        self.last_timing: DetectionTiming | None = None

    @property
    def loaded_model(self) -> LoadedModel:
        """Return the worker-scoped LoadedModel metadata."""
        return self._loaded

    def detect_frame(
        self,
        frame: DecodedFrame,
        *,
        job_id: str,
        run_id: str | None = None,
    ) -> FrameDetections:
        """Run preprocessing, inference, postprocessing, and coordinate restoration."""
        t_start = time.perf_counter()
        active_run_id = run_id or str(uuid.uuid4())

        # 1. Preprocess (aspect-ratio-preserving letterbox)
        t_prep0 = time.perf_counter()
        preprocessed: PreprocessedFrame = self._preprocessor.process(frame)
        preprocess_ms = (time.perf_counter() - t_prep0) * 1000.0

        # 2. Inference
        t_inf0 = time.perf_counter()
        raw_records = self._run_model_inference(preprocessed)
        inference_ms = (time.perf_counter() - t_inf0) * 1000.0

        # 3. Postprocess + coordinate restoration + validation
        t_post0 = time.perf_counter()
        detections = filter_and_restore_detections(
            raw_records,
            transform=preprocessed.transform,
            target_classes=self.settings.target_classes,
            conf_threshold=self.settings.conf_threshold,
            max_detections=self.settings.max_detections,
            video_id=frame.video_id,
            job_id=job_id,
            frame_index=frame.frame_index,
            timestamp_sec=frame.timestamp_seconds,
        )
        postprocess_ms = (time.perf_counter() - t_post0) * 1000.0

        provenance = build_provenance(
            loaded_model=self._loaded,
            settings=self.settings,
            preprocessing_config=self._preprocessor.settings.model_dump(),
            source_video_id=frame.video_id,
            frame_index=frame.frame_index,
            original_width=preprocessed.transform.orig_width,
            original_height=preprocessed.transform.orig_height,
            inference_width=preprocessed.transform.output_width,
            inference_height=preprocessed.transform.output_height,
            run_id=active_run_id,
        )

        total_ms = (time.perf_counter() - t_start) * 1000.0
        self.last_timing = DetectionTiming(
            preprocess_ms=preprocess_ms,
            inference_ms=inference_ms,
            postprocess_ms=postprocess_ms,
            total_ms=total_ms,
        )
        logger.debug(
            "Detected %d person(s) on video=%s frame=%d (prep=%.2fms inf=%.2fms post=%.2fms)",
            len(detections),
            frame.video_id,
            frame.frame_index,
            preprocess_ms,
            inference_ms,
            postprocess_ms,
        )

        return FrameDetections(
            video_id=frame.video_id,
            job_id=job_id,
            frame_index=frame.frame_index,
            timestamp_sec=frame.timestamp_seconds,
            frame_width=preprocessed.transform.orig_width,
            frame_height=preprocessed.transform.orig_height,
            detections=detections,
            provenance=provenance,
        )

    def _run_model_inference(self, preprocessed: PreprocessedFrame) -> list[RawDetectionRecord]:
        """Execute YOLO11 forward pass on a preprocessed frame."""
        try:
            results = self._loaded.model.predict(
                source=preprocessed.frame,
                imgsz=self.settings.imgsz,
                conf=self.settings.conf_threshold,
                iou=self.settings.iou_threshold,
                max_det=self.settings.max_detections,
                device=self.settings.device,
                verbose=False,
            )
        except Exception as exc:
            logger.exception(
                "Inference failed on video=%s frame=%d",
                preprocessed.video_id,
                preprocessed.frame_index,
            )
            raise InferenceError(
                f"Inference failed on frame {preprocessed.frame_index}: {exc}",
                details={"frame_index": preprocessed.frame_index, "video_id": preprocessed.video_id},
            ) from exc

        if not results:
            return []

        boxes = results[0].boxes
        if boxes is None or len(boxes) == 0:
            return []

        xyxy_list = boxes.xyxy.cpu().tolist()
        conf_list = boxes.conf.cpu().tolist()
        cls_list = boxes.cls.cpu().tolist()

        return [
            RawDetectionRecord(
                x1=float(box[0]),
                y1=float(box[1]),
                x2=float(box[2]),
                y2=float(box[3]),
                confidence=float(conf),
                class_id=int(cls_id),
            )
            for box, conf, cls_id in zip(xyxy_list, conf_list, cls_list)
        ]
