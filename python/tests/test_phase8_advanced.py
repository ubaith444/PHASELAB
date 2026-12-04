"""Phase 8 (8.1-8.7) Advanced Intelligence tests."""

import numpy as np

from phaselab.advanced.ball_tracker import MotionAwareBallTracker
from phaselab.advanced.reid import ReIDCandidate, match_team_aware_reid
from phaselab.advanced.scouting import ScoutingProfile, rank_similar_players
from phaselab.advanced.tactical_ai import build_opponent_profile, detect_channel_overload
from phaselab.advanced.temporal_and_multicam import (
    classify_match_phase_sequence,
    fuse_multicamera_positions,
)


def test_phase8_modules() -> None:
    # 8.1 Team-aware Re-ID
    c1 = ReIDCandidate(track_id="t1", team_affiliation="HOME", embedding=[1.0, 0.0], last_xy=(10.0, 10.0))
    c2 = ReIDCandidate(track_id="t2", team_affiliation="AWAY", embedding=[1.0, 0.0], last_xy=(11.0, 10.0))
    assert match_team_aware_reid(c1, c2).same_team is False

    # 8.2 Ball tracker occlusion prediction
    bt = MotionAwareBallTracker(max_predict_frames=2)
    bt.update(0, (10.0, 10.0), 0.9)
    bt.update(1, (12.0, 10.0), 0.9)
    s2 = bt.update(2, None, 0.0)
    assert s2.is_interpolated is True and s2.xy == (14.0, 10.0)

    # 8.3 & 8.4 Overloads & Opponent profile
    att = np.array([[50.0, 30.0], [52.0, 32.0], [54.0, 35.0]])
    defn = np.array([[55.0, 31.0]])
    overloads = detect_channel_overload(att, defn)
    assert any(o.zone == "CENTRAL" and o.is_overload for o in overloads)
    prof = build_opponent_profile("opp_1", [45.0, 44.0, 46.0], [38.0, 40.0, 39.0])
    assert prof.predicted_pressing_style == "HIGH_PRESS"

    # 8.5 Scouting
    t = ScoutingProfile(player_id="p1", position="CM", metrics_per_90={"distance_m": 11000.0, "hsr_m": 900.0})
    c = ScoutingProfile(player_id="p2", position="CM", metrics_per_90={"distance_m": 10800.0, "hsr_m": 880.0})
    recs = rank_similar_players(t, [c])
    assert len(recs) == 1 and recs[0].similarity_score > 0.99

    # 8.6 & 8.7 Temporal & Multi-cam
    assert classify_match_phase_sequence([40.0, 44.0, 48.0]) == "ATTACKING_TRANSITION"
    pos_sc, mode_sc = fuse_multicamera_positions([("cam1", (20.0, 30.0), 0.9)])
    assert mode_sc == "SINGLE_CAMERA_FALLBACK" and pos_sc == (20.0, 30.0)
    pos_mc, mode_mc = fuse_multicamera_positions([("cam1", (20.0, 30.0), 0.8), ("cam2", (22.0, 30.0), 0.8)])
    assert mode_mc == "MULTI_CAMERA_FUSED" and pos_mc == (21.0, 30.0)
