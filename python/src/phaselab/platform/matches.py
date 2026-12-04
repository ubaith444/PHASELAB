"""Phase 7.1: Multi-Match Management with strict tenant isolation."""

from __future__ import annotations

import uuid
from datetime import date, datetime, timezone

from pydantic import BaseModel, Field


class MatchCreate(BaseModel):
    competition: str = Field(min_length=1)
    season: str = Field(min_length=1)
    matchday: int | None = Field(default=None, ge=1)
    home_team_id: str = Field(min_length=1)
    away_team_id: str = Field(min_length=1)
    match_date: date
    venue: str | None = None


class MatchRecord(BaseModel):
    match_id: str
    org_id: str
    competition: str
    season: str
    matchday: int | None = None
    home_team_id: str
    away_team_id: str
    match_date: date
    venue: str | None = None
    video_ids: list[str] = Field(default_factory=list)
    job_ids: list[str] = Field(default_factory=list)
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class MatchRegistry:
    """Tenant-isolated multi-match store with search, filter, and pagination."""

    def __init__(self) -> None:
        self._matches: dict[str, MatchRecord] = {}

    def create_match(self, org_id: str, payload: MatchCreate) -> MatchRecord:
        mid = f"mat_{uuid.uuid4().hex[:12]}"
        rec = MatchRecord(match_id=mid, org_id=org_id, **payload.model_dump())
        self._matches[mid] = rec
        return rec

    def get_match(self, org_id: str, match_id: str) -> MatchRecord:
        if match_id not in self._matches:
            raise KeyError(f"Match not found: {match_id}")
        rec = self._matches[match_id]
        if rec.org_id != org_id:
            raise PermissionError("Cross-tenant match access denied")
        return rec

    def attach_video(self, org_id: str, match_id: str, video_id: str) -> MatchRecord:
        rec = self.get_match(org_id, match_id)
        if video_id not in rec.video_ids:
            rec.video_ids.append(video_id)
        return rec

    def attach_job(self, org_id: str, match_id: str, job_id: str) -> MatchRecord:
        rec = self.get_match(org_id, match_id)
        if job_id not in rec.job_ids:
            rec.job_ids.append(job_id)
        return rec

    def list_matches(
        self,
        org_id: str,
        competition: str | None = None,
        season: str | None = None,
        offset: int = 0,
        limit: int = 20,
    ) -> list[MatchRecord]:
        items = [m for m in self._matches.values() if m.org_id == org_id]
        if competition:
            items = [m for m in items if m.competition == competition]
        if season:
            items = [m for m in items if m.season == season]
        items.sort(key=lambda m: m.match_date, reverse=True)
        return items[offset : offset + limit]
