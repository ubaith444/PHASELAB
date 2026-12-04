"""1.7.6 Data Integrity and Quality Validation."""

from __future__ import annotations

from phaselab.data.contracts import (
    ArtifactMetadataContract,
    BallDetectionContract,
    FrameRecordContract,
    PlayerDetectionContract,
    TrackingObservationContract,
)
from phaselab.data.artifacts import ArtifactManager


def validate_frame_ordering(frames: list[FrameRecordContract]) -> None:
    """Validate strictly increasing frame_index and non-decreasing PTS."""
    seen: set[int] = set()
    prev_idx = -1
    prev_pts = -1.0
    for f in frames:
        if f.frame_index in seen:
            raise ValueError(f"Duplicate frame_index: {f.frame_index}")
        if f.frame_index <= prev_idx:
            raise ValueError(f"Out-of-order frame_index: {f.frame_index} after {prev_idx}")
        if f.pts < prev_pts:
            raise ValueError(f"Decreasing PTS: {f.pts} after {prev_pts}")
        seen.add(f.frame_index)
        prev_idx = f.frame_index
        prev_pts = f.pts


def validate_player_detections(detections: list[PlayerDetectionContract]) -> None:
    """Validate unique detection_ids."""
    seen: set[str] = set()
    for d in detections:
        if d.detection_id in seen:
            raise ValueError(f"Duplicate detection_id: {d.detection_id}")
        seen.add(d.detection_id)


def validate_ball_observations(observations: list[BallDetectionContract]) -> None:
    """Validate ball observations while preserving MISSING status."""
    for obs in observations:
        if obs.status == "MISSING" and obs.x1 is not None:
            raise ValueError(f"Frame {obs.frame_index}: MISSING ball must not have bbox")
        if obs.status == "DETECTED" and (obs.x1 is None or obs.confidence is None):
            raise ValueError(f"Frame {obs.frame_index}: DETECTED ball must have bbox and confidence")


def validate_tracking_consistency(observations: list[TrackingObservationContract]) -> None:
    """Validate no duplicate (track_id, frame_index) while allowing occlusion gaps."""
    seen: set[tuple[str, int]] = set()
    for obs in observations:
        key = (obs.track_id, obs.frame_index)
        if key in seen:
            raise ValueError(f"Duplicate tracking observation for {key}")
        seen.add(key)


def validate_artifact_integrity(artifact: ArtifactMetadataContract, manager: ArtifactManager | None = None) -> None:
    mgr = manager or ArtifactManager()
    if not mgr.verify_artifact(artifact):
        raise ValueError(f"Artifact checksum verification failed: {artifact.artifact_id}")
