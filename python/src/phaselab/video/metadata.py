"""Match, camera, and video metadata schemas with relational integrity (M2)."""

from __future__ import annotations

from datetime import date, datetime
from enum import Enum
from pathlib import Path

from pydantic import BaseModel, Field, field_validator


class CameraType(str, Enum):
    """Physical camera placement / rig category."""

    BROADCAST = "BROADCAST"
    TACTICAL_WIDE = "TACTICAL_WIDE"
    BEHIND_GOAL = "BEHIND_GOAL"
    TOUCHLINE = "TOUCHLINE"
    DRONE = "DRONE"
    OTHER = "OTHER"
    UNKNOWN = "UNKNOWN"


class ViewType(str, Enum):
    """Framing / editorial view category."""

    MAIN_WIDE = "MAIN_WIDE"
    CLOSE_UP = "CLOSE_UP"
    REPLAY = "REPLAY"
    TACTICAL_HIGH = "TACTICAL_HIGH"
    ENDZONE = "ENDZONE"
    UNKNOWN = "UNKNOWN"


class CameraMovement(str, Enum):
    """Camera motion behavior."""

    STATIC = "STATIC"
    PAN_TILT_ZOOM = "PAN_TILT_ZOOM"
    HANDHELD = "HANDHELD"
    RAIL = "RAIL"
    UNKNOWN = "UNKNOWN"


class ViewContinuity(str, Enum):
    """Temporal continuity of the video stream."""

    CONTINUOUS = "CONTINUOUS"
    CUT_EDITED = "CUT_EDITED"
    HIGHLIGHT_CLIP = "HIGHLIGHT_CLIP"
    UNKNOWN = "UNKNOWN"


class MatchMetadata(BaseModel):
    """Canonical metadata for a single football match."""

    match_id: str = Field(min_length=1)
    competition: str = Field(min_length=1)
    season: str = Field(min_length=1)
    home_team: str = Field(min_length=1)
    away_team: str = Field(min_length=1)
    match_date: date
    venue: str | None = None
    notes: str | None = None

    @field_validator("away_team")
    @classmethod
    def _validate_distinct_teams(cls, away: str, info) -> str:
        home = info.data.get("home_team")
        if home and away.strip().lower() == home.strip().lower():
            raise ValueError("home_team and away_team must be distinct.")
        return away


class CameraMetadata(BaseModel):
    """Camera configuration metadata (independent of nominal vs actual PTS)."""

    camera_id: str = Field(min_length=1)
    camera_type: CameraType = CameraType.UNKNOWN
    view_type: ViewType = ViewType.UNKNOWN
    nominal_width: int | None = Field(default=None, gt=0)
    nominal_height: int | None = Field(default=None, gt=0)
    nominal_fps: float | None = Field(default=None, gt=0.0)
    movement: CameraMovement = CameraMovement.UNKNOWN
    view_continuity: ViewContinuity = ViewContinuity.UNKNOWN
    calibration_ref: str | None = None


class VideoMetadata(BaseModel):
    """Links a video asset to exactly one match, one camera, and one source."""

    video_id: str = Field(min_length=1)
    match_id: str = Field(min_length=1)
    camera_id: str = Field(min_length=1)
    source_id: str = Field(min_length=1)
    footage_id: str | None = None
    dataset_version: str = Field(min_length=1)
    recorded_at: datetime | None = None
    nominal_vs_actual_fps_note: str | None = None


class MatchVideoRegistry(BaseModel):
    """Relational registry: 1 match -> N videos, 1 video -> 1 camera."""

    schema_version: str = "1.0.0"
    matches: dict[str, MatchMetadata] = Field(default_factory=dict)
    cameras: dict[str, CameraMetadata] = Field(default_factory=dict)
    videos: dict[str, VideoMetadata] = Field(default_factory=dict)

    def add_match(self, match: MatchMetadata) -> None:
        if match.match_id in self.matches:
            raise ValueError(f"Duplicate match_id: {match.match_id}")
        self.matches[match.match_id] = match

    def add_camera(self, camera: CameraMetadata) -> None:
        if camera.camera_id in self.cameras:
            raise ValueError(f"Duplicate camera_id: {camera.camera_id}")
        self.cameras[camera.camera_id] = camera

    def add_video(self, video: VideoMetadata) -> None:
        if video.video_id in self.videos:
            raise ValueError(f"Duplicate video_id: {video.video_id}")
        if video.match_id not in self.matches:
            raise ValueError(f"Unknown match_id '{video.match_id}' for video '{video.video_id}'")
        if video.camera_id not in self.cameras:
            raise ValueError(f"Unknown camera_id '{video.camera_id}' for video '{video.video_id}'")
        self.videos[video.video_id] = video

    def videos_for_match(self, match_id: str) -> list[VideoMetadata]:
        return [v for v in self.videos.values() if v.match_id == match_id]

    def save_json(self, path: str | Path) -> None:
        target = Path(path)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(self.model_dump_json(indent=2), encoding="utf-8")

    @classmethod
    def load_json(cls, path: str | Path) -> MatchVideoRegistry:
        return cls.model_validate_json(Path(path).read_text(encoding="utf-8"))
