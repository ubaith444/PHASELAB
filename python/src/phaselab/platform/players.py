"""Phase 7.4: Longitudinal Player Profiles, Registrations, and Per-90 Metrics."""

from __future__ import annotations

import uuid
from datetime import date

from pydantic import BaseModel, Field


class PlayerIdentity(BaseModel):
    player_id: str
    full_name: str = Field(min_length=1)
    primary_position: str = "UNKNOWN"


class PlayerRegistration(BaseModel):
    registration_id: str
    player_id: str
    team_id: str
    season: str
    start_date: date
    end_date: date | None = None


class PlayerAppearance(BaseModel):
    appearance_id: str
    player_id: str
    match_id: str
    team_id: str
    minutes_played: float = Field(gt=0.0, le=130.0)
    distance_m: float = Field(ge=0.0)


def per_90(value: float, minutes_played: float) -> float:
    if minutes_played <= 0.0:
        return 0.0
    return (value / minutes_played) * 90.0


class PlayerRegistry:
    def __init__(self) -> None:
        self.players: dict[str, PlayerIdentity] = {}
        self.registrations: list[PlayerRegistration] = []
        self.appearances: list[PlayerAppearance] = []

    def register_player(self, full_name: str, primary_position: str = "UNKNOWN") -> PlayerIdentity:
        pid = f"ply_{uuid.uuid4().hex[:10]}"
        p = PlayerIdentity(player_id=pid, full_name=full_name, primary_position=primary_position)
        self.players[pid] = p
        return p

    def transfer_player(self, player_id: str, new_team_id: str, season: str, transfer_date: date) -> PlayerRegistration:
        """Close previous active registration without overwriting history and add new one."""
        for reg in self.registrations:
            if reg.player_id == player_id and reg.end_date is None:
                reg.end_date = transfer_date
        new_reg = PlayerRegistration(
            registration_id=f"reg_{uuid.uuid4().hex[:10]}",
            player_id=player_id,
            team_id=new_team_id,
            season=season,
            start_date=transfer_date,
        )
        self.registrations.append(new_reg)
        return new_reg
