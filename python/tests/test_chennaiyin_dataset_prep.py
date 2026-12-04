"""Tests for Phase 1.3.V.1 Chennaiyin FC ISL Dataset Preparation."""

from __future__ import annotations

from pathlib import Path

import cv2
import numpy as np
import pytest

from phaselab.datasets.ball_detection import (
    CameraType,
    ChennaiyinMatchRecord,
    HomeAway,
    PermissionStatus,
    ingest_chennaiyin_video,
)


def _make_vid(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fourcc = cv2.VideoWriter_fourcc(*"mp4v")
    writer = cv2.VideoWriter(str(path), fourcc, 4.0, (160, 120))
    for _ in range(4):
        writer.write(np.zeros((120, 160, 3), dtype=np.uint8))
    writer.release()


def test_reject_unauthorized_footage(tmp_path: Path) -> None:
    vid = tmp_path / "raw" / "cfc_match.mp4"
    _make_vid(vid)
    manifest = tmp_path / "manifests" / "chennaiyin.jsonl"

    meta = ChennaiyinMatchRecord(
        match_id="isl_2023_24_cfc_mbfc",
        season="2023-24",
        match_date="2024-02-15",
        opponent="Mohun Bagan SG",
        home_away=HomeAway.HOME,
        camera_type=CameraType.BROADCAST,
        source_url="https://www.indiansuperleague.com/",
        copyright_owner="FSDL",
        license_name="pending",
        permission_status=PermissionStatus.PENDING_AUTHORIZATION,
        ml_training_permitted=False,
    )
    with pytest.raises(PermissionError):
        ingest_chennaiyin_video(vid, meta, manifest)


def test_authorized_ingestion_and_duplicate_rejection(tmp_path: Path) -> None:
    vid = tmp_path / "raw" / "cfc_match.mp4"
    _make_vid(vid)
    manifest = tmp_path / "manifests" / "chennaiyin.jsonl"

    meta = ChennaiyinMatchRecord(
        match_id="isl_2023_24_cfc_bfc",
        season="2023-24",
        match_date="2024-03-01",
        opponent="Bengaluru FC",
        home_away=HomeAway.HOME,
        camera_type=CameraType.TACTICAL,
        source_url="https://chennaiyinfc.com/",
        copyright_owner="Chennaiyin FC",
        license_name="written_research_license",
        permission_status=PermissionStatus.AUTHORIZED,
        ml_training_permitted=True,
    )
    rec = ingest_chennaiyin_video(vid, meta, manifest)
    assert rec.match.match_id == "isl_2023_24_cfc_bfc"
    assert rec.video.width == 160
    assert rec.video.height == 120
    assert manifest.exists()

    # Duplicate SHA-256 must be rejected
    with pytest.raises(ValueError, match="Duplicate video detected"):
        ingest_chennaiyin_video(vid, meta, manifest)
