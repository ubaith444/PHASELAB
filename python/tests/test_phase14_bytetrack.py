"""Unit and integration tests for Phase 1.4 ByteTrack."""

from phaselab.tracking.bytetrack import ByteTracker, DetectionInput


def test_bytetrack_association_and_occlusion_recovery() -> None:
    tracker = ByteTracker(high_thresh=0.5, low_thresh=0.15, match_iou_thresh=0.3, max_lost_frames=3)

    # Frame 0: 2 players
    out0 = tracker.update(
        0,
        [
            DetectionInput("d0_0", (100, 100, 140, 200), 0.9),
            DetectionInput("d0_1", (300, 100, 340, 200), 0.85),
        ],
    )
    assert len(out0) == 2
    tids0 = {o.detection_id: o.track_id for o in out0}
    assert tids0["d0_0"] != tids0["d0_1"]

    # Frame 1: Player 0 occluded (missing), Player 1 low-confidence detection
    out1 = tracker.update(1, [DetectionInput("d1_1", (304, 100, 344, 200), 0.25)])
    assert len(out1) == 1
    assert out1[0].track_id == tids0["d0_1"]

    # Frame 2: Player 0 reappears -> recovers same track_id
    out2 = tracker.update(
        2,
        [
            DetectionInput("d2_0", (104, 100, 144, 200), 0.88),
            DetectionInput("d2_1", (308, 100, 348, 200), 0.90),
        ],
    )
    tids2 = {o.detection_id: o.track_id for o in out2}
    assert tids2["d2_0"] == tids0["d0_0"]
    assert tids2["d2_1"] == tids0["d0_1"]
