"""Phase 1.3.7: Configurable candidate filtering, NMS, and confidence policy."""

from __future__ import annotations

import logging
import math
from dataclasses import dataclass
from typing import Any

from pydantic import BaseModel, Field

from phaselab.core.detection.ball.contracts import (
    BallBoundingBox,
    BallCandidate,
    BallFrameObservation,
    BallInferenceMetadata,
    BallObservationStatus,
)
from phaselab.core.detection.ball.small_object_experiments import compute_iou

logger = logging.getLogger(__name__)


class ConfidencePolicyConfig(BaseModel):
    """Versioned confidence filtering and duplicate suppression policy."""

    policy_version: str = Field(default="1.3.7", min_length=1)
    detected_threshold: float = Field(default=0.35, ge=0.0, le=1.0)
    uncertain_threshold: float = Field(default=0.15, ge=0.0, le=1.0)
    nms_iou_threshold: float = Field(default=0.5, ge=0.0, le=1.0)
    ambiguous_margin: float = Field(default=0.05, ge=0.0, le=1.0)
    min_box_size_px: float = Field(default=2.0, gt=0.0)
    max_box_size_px: float = Field(default=300.0, gt=0.0)


@dataclass(frozen=True)
class RejectedCandidateRecord:
    """Auditable record of a rejected raw candidate."""

    candidate_id: str
    reason: str
    raw_data: dict[str, Any]


@dataclass(frozen=True)
class CandidateFilterResult:
    """Complete auditable output of candidate filtering for one frame."""

    observation: BallFrameObservation
    total_candidates: int
    accepted_candidates: tuple[BallCandidate, ...]
    rejected_candidates: tuple[RejectedCandidateRecord, ...]


def filter_and_select_candidates(
    video_id: str,
    frame_index: int,
    pts: float,
    image_width: int,
    image_height: int,
    raw_candidates: list[dict[str, Any]],
    metadata: BallInferenceMetadata,
    policy: ConfidencePolicyConfig,
    is_corrupted: bool = False,
    error_reason: str | None = None,
) -> CandidateFilterResult:
    """Validate, filter, suppress duplicates, and convert raw candidates to one observation."""
    if is_corrupted:
        obs = BallFrameObservation(
            video_id=video_id,
            frame_index=frame_index,
            pts=pts,
            image_width=image_width,
            image_height=image_height,
            status=BallObservationStatus.INVALID_FRAME,
            reason=error_reason or "corrupted_frame",
            metadata=metadata,
        )
        return CandidateFilterResult(obs, len(raw_candidates), (), ())

    valid: list[BallCandidate] = []
    rejected: list[RejectedCandidateRecord] = []

    for idx, raw in enumerate(raw_candidates):
        cid = str(raw.get("candidate_id") or f"{video_id}_{frame_index}_c{idx}")
        try:
            x1 = float(raw["x1"])
            y1 = float(raw["y1"])
            x2 = float(raw["x2"])
            y2 = float(raw["y2"])
            conf = float(raw["confidence"])
        except (KeyError, TypeError, ValueError):
            rejected.append(RejectedCandidateRecord(cid, "malformed_fields", raw))
            continue

        if not all(math.isfinite(v) for v in (x1, y1, x2, y2, conf)):
            rejected.append(RejectedCandidateRecord(cid, "non_finite_value", raw))
            continue

        if not (0.0 <= conf <= 1.0):
            rejected.append(RejectedCandidateRecord(cid, "confidence_out_of_range", raw))
            continue

        if x2 <= x1 or y2 <= y1:
            rejected.append(RejectedCandidateRecord(cid, "invalid_bbox_geometry", raw))
            continue

        if x1 < 0.0 or y1 < 0.0 or x2 > image_width or y2 > image_height:
            rejected.append(RejectedCandidateRecord(cid, "out_of_frame_coordinates", raw))
            continue

        w, h = x2 - x1, y2 - y1
        if w < policy.min_box_size_px or h < policy.min_box_size_px or w > policy.max_box_size_px or h > policy.max_box_size_px:
            rejected.append(RejectedCandidateRecord(cid, "box_size_out_of_bounds", raw))
            continue

        if conf < policy.uncertain_threshold:
            rejected.append(RejectedCandidateRecord(cid, "below_uncertain_threshold", raw))
            continue

        bbox = BallBoundingBox(
            x1=x1,
            y1=y1,
            x2=x2,
            y2=y2,
            centre_x=(x1 + x2) / 2.0,
            centre_y=(y1 + y2) / 2.0,
        )
        valid.append(
            BallCandidate(
                candidate_id=cid,
                bbox=bbox,
                confidence=conf,
                class_label=str(raw.get("class_label", "football")),
            )
        )

    # Deterministic NMS
    ordered = sorted(valid, key=lambda c: (-c.confidence, c.candidate_id))
    kept: list[BallCandidate] = []
    for cand in ordered:
        if any(compute_iou(cand.bbox, prev.bbox) >= policy.nms_iou_threshold for prev in kept):
            rejected.append(RejectedCandidateRecord(cand.candidate_id, "nms_suppressed", cand.model_dump()))
        else:
            kept.append(cand)

    if not kept:
        obs = BallFrameObservation(
            video_id=video_id,
            frame_index=frame_index,
            pts=pts,
            image_width=image_width,
            image_height=image_height,
            status=BallObservationStatus.NOT_DETECTED,
            metadata=metadata,
        )
        return CandidateFilterResult(obs, len(raw_candidates), (), tuple(rejected))

    top = kept[0]
    competing = len(kept) > 1 and (top.confidence - kept[1].confidence) <= policy.ambiguous_margin

    if top.confidence >= policy.detected_threshold and not competing:
        obs = BallFrameObservation(
            video_id=video_id,
            frame_index=frame_index,
            pts=pts,
            image_width=image_width,
            image_height=image_height,
            status=BallObservationStatus.DETECTED,
            selected_bbox=top.bbox,
            confidence=top.confidence,
            candidates=tuple(kept),
            metadata=metadata,
        )
    else:
        reason = "multiple_plausible_candidates" if competing else "below_detected_threshold"
        obs = BallFrameObservation(
            video_id=video_id,
            frame_index=frame_index,
            pts=pts,
            image_width=image_width,
            image_height=image_height,
            status=BallObservationStatus.UNCERTAIN,
            candidates=tuple(kept),
            reason=reason,
            metadata=metadata,
        )

    logger.debug(
        "Frame %s[%d]: status=%s total=%d accepted=%d rejected=%d",
        video_id,
        frame_index,
        obs.status.value,
        len(raw_candidates),
        len(kept),
        len(rejected),
    )
    return CandidateFilterResult(obs, len(raw_candidates), tuple(kept), tuple(rejected))
