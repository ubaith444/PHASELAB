"""PHASELAB Phase 8: Advanced Intelligence."""

from phaselab.advanced.ball_tracker import BallState, MotionAwareBallTracker
from phaselab.advanced.reid import ReIDCandidate, ReIDMatchResult, match_team_aware_reid
from phaselab.advanced.scouting import ScoutingProfile, ScoutingRecommendation, rank_similar_players
from phaselab.advanced.tactical_ai import (
    OpponentTendencyProfile,
    OverloadDetection,
    build_opponent_profile,
    detect_channel_overload,
)
from phaselab.advanced.temporal_and_multicam import (
    classify_match_phase_sequence,
    fuse_multicamera_positions,
)

__all__ = [
    "BallState",
    "MotionAwareBallTracker",
    "OpponentTendencyProfile",
    "OverloadDetection",
    "ReIDCandidate",
    "ReIDMatchResult",
    "ScoutingProfile",
    "ScoutingRecommendation",
    "build_opponent_profile",
    "classify_match_phase_sequence",
    "detect_channel_overload",
    "fuse_multicamera_positions",
    "match_team_aware_reid",
    "rank_similar_players",
]
