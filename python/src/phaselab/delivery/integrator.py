"""1.8.1 CV Output Integration: join detections, tracks, and team classifications by frame."""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass, field

from phaselab.data.contracts import (
    BallDetectionContract,
    PlayerDetectionContract,
    TeamClassificationContract,
    TrackingObservationContract,
)


@dataclass
class SynchronizedFrameBundle:
    """Validated, annotation-ready observations for a single frame."""

    frame_index: int
    timestamp_ms: float
    tracks: list[TrackingObservationContract] = field(default_factory=list)
    classifications: dict[str, TeamClassificationContract] = field(default_factory=dict)
    ball: BallDetectionContract | None = None


def integrate_cv_outputs(
    player_detections: list[PlayerDetectionContract],
    tracking_observations: list[TrackingObservationContract],
    team_classifications: list[TeamClassificationContract],
    ball_detections: list[BallDetectionContract],
) -> dict[int, SynchronizedFrameBundle]:
    """Join CV outputs by frame_index and track_id without fabricating records."""
    det_ids = {d.detection_id for d in player_detections}
    cls_by_track = {c.track_id: c for c in team_classifications}

    ball_by_frame: dict[int, BallDetectionContract] = {}
    for b in ball_detections:
        if b.frame_index in ball_by_frame:
            raise ValueError(f"Duplicate ball observation at frame {b.frame_index}")
        ball_by_frame[b.frame_index] = b

    tracks_by_frame: dict[int, list[TrackingObservationContract]] = defaultdict(list)
    seen_track_frame: set[tuple[str, int]] = set()
    for trk in tracking_observations:
        if trk.detection_id not in det_ids:
            raise ValueError(f"Unmatched detection_id {trk.detection_id} in track {trk.track_id}")
        key = (trk.track_id, trk.frame_index)
        if key in seen_track_frame:
            raise ValueError(f"Duplicate track observation {key}")
        seen_track_frame.add(key)
        tracks_by_frame[trk.frame_index].append(trk)

    all_frames = sorted(set(tracks_by_frame.keys()) | set(ball_by_frame.keys()))
    bundles: dict[int, SynchronizedFrameBundle] = {}
    for f_idx in all_frames:
        trks = tracks_by_frame.get(f_idx, [])
        ball = ball_by_frame.get(f_idx)
        ts = trks[0].timestamp_ms if trks else (ball.timestamp_ms if ball else 0.0)
        cls_map = {t.track_id: cls_by_track[t.track_id] for t in trks if t.track_id in cls_by_track}
        bundles[f_idx] = SynchronizedFrameBundle(
            frame_index=f_idx,
            timestamp_ms=ts,
            tracks=trks,
            classifications=cls_map,
            ball=ball,
        )
    return bundles
