"""Phase 7.2-7.6 Platform tests."""

from datetime import date

from phaselab.platform.analytics_hub import aggregate_team_season
from phaselab.platform.integrations import import_fixtures_csv
from phaselab.platform.organizations import AgeGroup, OrganizationManager
from phaselab.platform.players import PlayerRegistry, per_90
from phaselab.platform.reviews import AnalystReviewRecord, ReviewStatus, submit_correction_and_approve


def test_phase7_platform_workstreams() -> None:
    # 7.2 Team & Season aggregation
    summary = aggregate_team_season(
        "t1",
        "2025-26",
        [
            {"team_id": "t1", "season": "2025-26", "is_home": True, "distance_m": 10000.0},
            {"team_id": "t1", "season": "2025-26", "is_home": False, "distance_m": 11000.0},
        ],
    )
    assert summary.matches_played == 2 and summary.avg_distance_m == 10500.0

    # 7.3 Org -> Club -> Team (U19)
    mgr = OrganizationManager()
    org = mgr.create_org("Chennaiyin FC")
    club = mgr.create_club(org.org_id, "CFC Academy", is_academy=True)
    u19 = mgr.create_team(club.club_id, "CFC U19", age_group=AgeGroup.U19)
    assert u19.org_id == org.org_id and u19.age_group == AgeGroup.U19

    # 7.4 Longitudinal player transfer preserves history + per-90
    ply_reg = PlayerRegistry()
    p = ply_reg.register_player("Player One", "MF")
    ply_reg.transfer_player(p.player_id, "t1", "2024-25", date(2024, 7, 1))
    ply_reg.transfer_player(p.player_id, "t2", "2025-26", date(2025, 7, 1))
    assert len(ply_reg.registrations) == 2
    assert ply_reg.registrations[0].end_date == date(2025, 7, 1)
    assert abs(per_90(4500.0, 45.0) - 9000.0) < 1e-6

    # 7.5 Analyst review preserves original AI output
    rev = AnalystReviewRecord(review_id="r1", match_id="m1", org_id="o1", original_ai_output={"passes": 10})
    approved = submit_correction_and_approve(rev, "analyst_1", {"passes": 11}, "Corrected 1 pass")
    assert approved.status == ReviewStatus.APPROVED
    assert approved.original_ai_output["passes"] == 10
    assert approved.corrected_output == {"passes": 11}

    # 7.6 CSV fixture import with deduplication
    csv_data = "match_date,home_team,away_team\n2025-10-01,A,B\n2025-10-01,A,B\n2025-10-08,C,D\n"
    imp = import_fixtures_csv(csv_data)
    assert imp.imported_count == 2 and imp.duplicate_count == 1
