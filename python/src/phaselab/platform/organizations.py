"""Phase 7.3: Academy and Club Management hierarchy."""

from __future__ import annotations

import uuid
from enum import Enum

from pydantic import BaseModel, Field


class AgeGroup(str, Enum):
    FIRST_TEAM = "FIRST_TEAM"
    RESERVE = "RESERVE"
    U19 = "U19"
    U17 = "U17"
    U15 = "U15"
    U13 = "U13"


class Organization(BaseModel):
    org_id: str
    name: str = Field(min_length=1)


class ClubOrAcademy(BaseModel):
    club_id: str
    org_id: str
    name: str = Field(min_length=1)
    is_academy: bool = False


class TeamEntity(BaseModel):
    team_id: str
    club_id: str
    org_id: str
    name: str = Field(min_length=1)
    age_group: AgeGroup = AgeGroup.FIRST_TEAM


class OrganizationManager:
    def __init__(self) -> None:
        self.orgs: dict[str, Organization] = {}
        self.clubs: dict[str, ClubOrAcademy] = {}
        self.teams: dict[str, TeamEntity] = {}

    def create_org(self, name: str) -> Organization:
        oid = f"org_{uuid.uuid4().hex[:10]}"
        org = Organization(org_id=oid, name=name)
        self.orgs[oid] = org
        return org

    def create_club(self, org_id: str, name: str, is_academy: bool = False) -> ClubOrAcademy:
        if org_id not in self.orgs:
            raise KeyError(f"Unknown org_id: {org_id}")
        cid = f"clb_{uuid.uuid4().hex[:10]}"
        club = ClubOrAcademy(club_id=cid, org_id=org_id, name=name, is_academy=is_academy)
        self.clubs[cid] = club
        return club

    def create_team(self, club_id: str, name: str, age_group: AgeGroup = AgeGroup.FIRST_TEAM) -> TeamEntity:
        if club_id not in self.clubs:
            raise KeyError(f"Unknown club_id: {club_id}")
        club = self.clubs[club_id]
        tid = f"tm_{uuid.uuid4().hex[:10]}"
        team = TeamEntity(team_id=tid, club_id=club_id, org_id=club.org_id, name=name, age_group=age_group)
        self.teams[tid] = team
        return team
