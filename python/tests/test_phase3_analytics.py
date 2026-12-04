"""Unit and integration tests for Phase 3.1-3.6."""

import numpy as np

from phaselab.analytics.evidence import EvidenceReference, MeasurementStatus
from phaselab.analytics.formation import estimate_formation
from phaselab.analytics.physical import compute_physical_performance
from phaselab.analytics.possession import PossessionState, estimate_possession_state
from phaselab.analytics.reporting import build_player_report
from phaselab.analytics.tactical import compute_team_shape
from phaselab.spatial.trajectory import ProcessedTrajectory


def test_phase3_physical_tactical_formation_possession_reporting() -> None:
    # 3.1 Physical: 10 frames @ 25fps, 0.28m/frame -> 7.0 m/s (sprint)
    frames = list(range(10))
    xy = np.array([[10.0 + i * 0.28, 30.0] for i in range(10)], dtype=np.float64)
    traj = ProcessedTrajectory("trk_1", frames, xy, xy, [False] * 10)
    ev = EvidenceReference(video_id="v1", job_id="j1", algorithm_version="3.1.0", config_hash="c1")
    phys = compute_physical_performance(traj, ev, fps=25.0)
    assert phys["observed_distance_m"].quality.status == MeasurementStatus.DERIVED
    assert abs(phys["observed_distance_m"].value - 2.52) < 1e-4

    # 3.6 Reporting
    rep = build_player_report("trk_1", phys)
    assert rep.track_id == "trk_1" and not rep.limitations

    # 3.3 Tactical: 10 players
    team_xy = np.array([
        [20, 10], [20, 25], [20, 43], [20, 58],
        [45, 18], [45, 34], [45, 50],
        [70, 15], [70, 34], [70, 53],
    ], dtype=np.float64)
    shape = compute_team_shape(team_xy)
    assert shape.is_valid is True and shape.width_m == 48.0 and shape.length_m == 50.0

    # 3.4 Formation: 4-3-3
    form = estimate_formation(team_xy)
    assert form.formation == "4-3-3"

    # 3.5 Possession
    poss = estimate_possession_state((20.5, 10.5), {"trk_1": (20.0, 10.0), "trk_2": (45.0, 18.0)})
    assert poss.state == PossessionState.CONTROLLED and poss.controlling_track_id == "trk_1"
    poss_unk = estimate_possession_state(None, {"trk_1": (20.0, 10.0)})
    assert poss_unk.state == PossessionState.UNKNOWN
