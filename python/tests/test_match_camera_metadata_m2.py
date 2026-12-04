"""Tests for Phase 1.0 M2: Match, camera, and video metadata schemas & relationships."""

from __future__ import annotations

from datetime import date, datetime, timezone
from pathlib import Path

import pytest
from pydantic import ValidationError

from phaselab.video import (
    CameraMetadata,
    CameraMovement,
    CameraType,
    MatchMetadata,
    MatchVideoRegistry,
    VideoMetadata,
    ViewContinuity,
    ViewType,
)


def test_match_metadata_validation() -> None:
    match = MatchMetadata(
        match_id="m_2026_001",
        competition="Example League",
        season="2025/2026",
        home_team="Home FC",
        away_team="Away United",
        match_date=date(2026, 3, 15),
        venue=None,
    )
    assert match.venue is None

    with pytest.raises(ValidationError, match="distinct"):
        MatchMetadata(
            match_id="m_bad",
            competition="Example League",
            season="2025/2026",
            home_team="Same FC",
            away_team="Same FC",
            match_date=date(2026, 3, 15),
        )


def test_camera_metadata_defaults_and_bounds() -> None:
    cam = CameraMetadata(camera_id="cam_unknown")
    assert cam.camera_type == CameraType.UNKNOWN
    assert cam.view_type == ViewType.UNKNOWN
    assert cam.movement == CameraMovement.UNKNOWN
    assert cam.view_continuity == ViewContinuity.UNKNOWN
    assert cam.nominal_fps is None

    with pytest.raises(ValidationError):
        CameraMetadata(camera_id="cam_bad", nominal_width=0)


def test_multi_camera_single_match_registry_and_roundtrip(tmp_path: Path) -> None:
    reg = MatchVideoRegistry()
    match = MatchMetadata(
        match_id="m_001",
        competition="Cup",
        season="2025/2026",
        home_team="Alpha FC",
        away_team="Beta FC",
        match_date=date(2026, 4, 1),
    )
    cam_wide = CameraMetadata(
        camera_id="cam_wide_01",
        camera_type=CameraType.TACTICAL_WIDE,
        view_type=ViewType.TACTICAL_HIGH,
        nominal_width=1920,
        nominal_height=1080,
        nominal_fps=25.0,
        movement=CameraMovement.STATIC,
        view_continuity=ViewContinuity.CONTINUOUS,
    )
    cam_goal = CameraMetadata(
        camera_id="cam_goal_01",
        camera_type=CameraType.BEHIND_GOAL,
        view_type=ViewType.ENDZONE,
        nominal_width=1920,
        nominal_height=1080,
        nominal_fps=50.0,
        movement=CameraMovement.STATIC,
        view_continuity=ViewContinuity.CONTINUOUS,
    )
    reg.add_match(match)
    reg.add_camera(cam_wide)
    reg.add_camera(cam_goal)

    reg.add_video(
        VideoMetadata(
            video_id="vid_001",
            match_id="m_001",
            camera_id="cam_wide_01",
            source_id="src_ok",
            footage_id="ft_001",
            dataset_version="1.0.0",
            recorded_at=datetime(2026, 4, 1, 15, 0, tzinfo=timezone.utc),
        )
    )
    reg.add_video(
        VideoMetadata(
            video_id="vid_002",
            match_id="m_001",
            camera_id="cam_goal_01",
            source_id="src_ok",
            footage_id="ft_002",
            dataset_version="1.0.0",
        )
    )

    assert len(reg.matches) == 1
    assert len(reg.videos_for_match("m_001")) == 2

    out = tmp_path / "match_video_registry.json"
    reg.save_json(out)
    loaded = MatchVideoRegistry.load_json(out)
    assert len(loaded.videos_for_match("m_001")) == 2


def test_registry_rejects_orphans_and_duplicates() -> None:
    reg = MatchVideoRegistry()
    reg.add_match(
        MatchMetadata(
            match_id="m_001",
            competition="Cup",
            season="2025/2026",
            home_team="Alpha FC",
            away_team="Beta FC",
            match_date=date(2026, 4, 1),
        )
    )
    reg.add_camera(CameraMetadata(camera_id="cam_01"))

    with pytest.raises(ValueError, match="Duplicate match_id"):
        reg.add_match(reg.matches["m_001"])

    with pytest.raises(ValueError, match="Unknown match_id"):
        reg.add_video(
            VideoMetadata(
                video_id="vid_bad_m",
                match_id="m_missing",
                camera_id="cam_01",
                source_id="src_ok",
                dataset_version="1.0.0",
            )
        )

    with pytest.raises(ValueError, match="Unknown camera_id"):
        reg.add_video(
            VideoMetadata(
                video_id="vid_bad_c",
                match_id="m_001",
                camera_id="cam_missing",
                source_id="src_ok",
                dataset_version="1.0.0",
            )
        )
