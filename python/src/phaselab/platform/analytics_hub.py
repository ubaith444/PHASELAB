"""Phase 7.2: Multi-Team and Multi-Season Analytics."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass
class TeamSeasonSummary:
    team_id: str
    season: str
    matches_played: int
    avg_distance_m: float
    home_avg_distance_m: float
    away_avg_distance_m: float


def aggregate_team_season(
    team_id: str,
    season: str,
    match_records: list[dict],
) -> TeamSeasonSummary:
    """Aggregate match-level metrics for a team and season with home/away split."""
    relevant = [m for m in match_records if m.get("team_id") == team_id and m.get("season") == season]
    if not relevant:
        return TeamSeasonSummary(team_id, season, 0, 0.0, 0.0, 0.0)

    dists = [float(m["distance_m"]) for m in relevant]
    home = [float(m["distance_m"]) for m in relevant if m.get("is_home")]
    away = [float(m["distance_m"]) for m in relevant if not m.get("is_home")]
    return TeamSeasonSummary(
        team_id=team_id,
        season=season,
        matches_played=len(relevant),
        avg_distance_m=sum(dists) / len(dists),
        home_avg_distance_m=sum(home) / len(home) if home else 0.0,
        away_avg_distance_m=sum(away) / len(away) if away else 0.0,
    )
