"""Phase 7.1 Multi-Match Management tests."""

from datetime import date

import pytest

from phaselab.platform.matches import MatchCreate, MatchRegistry


def test_multimatch_crud_isolation_and_pagination() -> None:
    reg = MatchRegistry()
    m1 = reg.create_match(
        "org_a",
        MatchCreate(competition="ISL", season="2025-26", matchday=1, home_team_id="t1", away_team_id="t2", match_date=date(2025, 10, 1)),
    )
    m2 = reg.create_match(
        "org_a",
        MatchCreate(competition="ISL", season="2025-26", matchday=2, home_team_id="t1", away_team_id="t3", match_date=date(2025, 10, 8)),
    )
    reg.attach_video("org_a", m1.match_id, "vid_1")
    reg.attach_video("org_a", m1.match_id, "vid_2")
    reg.attach_job("org_a", m1.match_id, "job_1")

    assert len(reg.get_match("org_a", m1.match_id).video_ids) == 2
    assert len(reg.list_matches("org_a", competition="ISL", offset=0, limit=1)) == 1
    assert reg.list_matches("org_a")[0].match_id == m2.match_id

    # Cross-tenant isolation
    with pytest.raises(PermissionError):
        reg.get_match("org_b", m1.match_id)
