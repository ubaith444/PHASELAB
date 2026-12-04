"""Phase 1.4: ByteTrack multi-object tracker using Rust-accelerated pairwise_iou."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

import numpy as np

from phaselab.core.geometry_ops import pairwise_iou


class TrackState(str, Enum):
    ACTIVE = "ACTIVE"
    LOST = "LOST"
    REMOVED = "REMOVED"


@dataclass
class DetectionInput:
    detection_id: str
    bbox_xyxy: tuple[float, float, float, float]
    confidence: float


@dataclass
class TrackOutput:
    track_id: str
    detection_id: str
    bbox_xyxy: tuple[float, float, float, float]
    confidence: float
    frame_index: int
    state: TrackState


@dataclass
class _InternalTrack:
    track_id: str
    bbox_xyxy: tuple[float, float, float, float]
    confidence: float
    state: TrackState
    last_frame: int
    lost_frames: int = 0
    hits: int = 1


def _greedy_match(iou_matrix: np.ndarray, iou_thresh: float) -> tuple[list[tuple[int, int]], list[int], list[int]]:
    """Greedy IoU bipartite matching returning (matches, unmatched_rows, unmatched_cols)."""
    n, m = iou_matrix.shape
    if n == 0 or m == 0:
        return [], list(range(n)), list(range(m))

    matches: list[tuple[int, int]] = []
    used_r: set[int] = set()
    used_c: set[int] = set()

    # Sort all candidate pairs by descending IoU
    flat_order = np.argsort(-iou_matrix.ravel())
    for flat_idx in flat_order:
        r = int(flat_idx // m)
        c = int(flat_idx % m)
        if r in used_r or c in used_c:
            continue
        if iou_matrix[r, c] < iou_thresh:
            break
        matches.append((r, c))
        used_r.add(r)
        used_c.add(c)

    unmatched_r = [r for r in range(n) if r not in used_r]
    unmatched_c = [c for c in range(m) if c not in used_c]
    return matches, unmatched_r, unmatched_c


class ByteTracker:
    """Two-stage ByteTrack multi-object tracker."""

    def __init__(
        self,
        high_thresh: float = 0.50,
        low_thresh: float = 0.15,
        match_iou_thresh: float = 0.25,
        second_iou_thresh: float = 0.15,
        max_lost_frames: int = 30,
    ) -> None:
        self.high_thresh = high_thresh
        self.low_thresh = low_thresh
        self.match_iou_thresh = match_iou_thresh
        self.second_iou_thresh = second_iou_thresh
        self.max_lost_frames = max_lost_frames
        self._next_id = 1
        self._tracks: list[_InternalTrack] = []

    def _allocate_track_id(self) -> str:
        tid = f"trk_{self._next_id}"
        self._next_id += 1
        return tid

    def update(self, frame_index: int, detections: list[DetectionInput]) -> list[TrackOutput]:
        """Update tracker with chronological frame detections."""
        high_dets = [d for d in detections if d.confidence >= self.high_thresh]
        low_dets = [d for d in detections if self.low_thresh <= d.confidence < self.high_thresh]

        pool = [t for t in self._tracks if t.state in (TrackState.ACTIVE, TrackState.LOST)]
        outputs: list[TrackOutput] = []

        # Stage 1: High-confidence detections vs active+lost tracks
        if pool and high_dets:
            t_boxes = np.array([t.bbox_xyxy for t in pool], dtype=np.float64)
            d_boxes = np.array([d.bbox_xyxy for d in high_dets], dtype=np.float64)
            iou_mat = pairwise_iou(t_boxes, d_boxes)
            matches, un_t, un_d = _greedy_match(iou_mat, self.match_iou_thresh)
        else:
            matches, un_t, un_d = [], list(range(len(pool))), list(range(len(high_dets)))

        matched_track_ids: set[str] = set()
        for t_idx, d_idx in matches:
            trk = pool[t_idx]
            det = high_dets[d_idx]
            trk.bbox_xyxy = det.bbox_xyxy
            trk.confidence = det.confidence
            trk.state = TrackState.ACTIVE
            trk.last_frame = frame_index
            trk.lost_frames = 0
            trk.hits += 1
            matched_track_ids.add(trk.track_id)
            outputs.append(
                TrackOutput(
                    track_id=trk.track_id,
                    detection_id=det.detection_id,
                    bbox_xyxy=det.bbox_xyxy,
                    confidence=det.confidence,
                    frame_index=frame_index,
                    state=TrackState.ACTIVE,
                )
            )

        # Stage 2: Low-confidence detections vs remaining active tracks
        rem_active = [pool[i] for i in un_t if pool[i].state == TrackState.ACTIVE]
        if rem_active and low_dets:
            t_boxes2 = np.array([t.bbox_xyxy for t in rem_active], dtype=np.float64)
            d_boxes2 = np.array([d.bbox_xyxy for d in low_dets], dtype=np.float64)
            iou_mat2 = pairwise_iou(t_boxes2, d_boxes2)
            matches2, _, _ = _greedy_match(iou_mat2, self.second_iou_thresh)
            for t_idx, d_idx in matches2:
                trk = rem_active[t_idx]
                det = low_dets[d_idx]
                trk.bbox_xyxy = det.bbox_xyxy
                trk.confidence = det.confidence
                trk.state = TrackState.ACTIVE
                trk.last_frame = frame_index
                trk.lost_frames = 0
                trk.hits += 1
                matched_track_ids.add(trk.track_id)
                outputs.append(
                    TrackOutput(
                        track_id=trk.track_id,
                        detection_id=det.detection_id,
                        bbox_xyxy=det.bbox_xyxy,
                        confidence=det.confidence,
                        frame_index=frame_index,
                        state=TrackState.ACTIVE,
                    )
                )

        # Age unmatched tracks
        for trk in pool:
            if trk.track_id not in matched_track_ids:
                trk.lost_frames += 1
                trk.state = TrackState.REMOVED if trk.lost_frames > self.max_lost_frames else TrackState.LOST

        self._tracks = [t for t in self._tracks if t.state != TrackState.REMOVED]

        # Initialize new tracks for unmatched high-confidence detections
        for d_idx in un_d:
            det = high_dets[d_idx]
            new_trk = _InternalTrack(
                track_id=self._allocate_track_id(),
                bbox_xyxy=det.bbox_xyxy,
                confidence=det.confidence,
                state=TrackState.ACTIVE,
                last_frame=frame_index,
            )
            self._tracks.append(new_trk)
            outputs.append(
                TrackOutput(
                    track_id=new_trk.track_id,
                    detection_id=det.detection_id,
                    bbox_xyxy=det.bbox_xyxy,
                    confidence=det.confidence,
                    frame_index=frame_index,
                    state=TrackState.ACTIVE,
                )
            )

        return outputs
