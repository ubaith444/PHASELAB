"""Tests for Phase 1.0 M1: Licensing, FFprobe inspection, and SHA-256 integrity."""

from __future__ import annotations

import subprocess
from datetime import date, timedelta
from pathlib import Path

import pytest
from pydantic import ValidationError

from phaselab.video import (
    ApprovalStatus,
    FootageInventory,
    FootageInventoryRecord,
    PermissionStatus,
    SourceRightsRecord,
    SourceRightsRegistry,
    VideoProbeError,
    compute_sha256,
    probe_video,
    validate_container,
    verify_sha256,
)


def _create_synthetic_mp4(target: Path) -> None:
    cmd = [
        "ffmpeg",
        "-y",
        "-f",
        "lavfi",
        "-i",
        "testsrc=duration=1:size=320x240:rate=25",
        "-c:v",
        "libx264",
        "-pix_fmt",
        "yuv420p",
        str(target),
    ]
    subprocess.run(cmd, check=True, capture_output=True)


def test_supported_and_unsupported_containers() -> None:
    for ext in ("mp4", "mov", "mkv", "avi"):
        assert validate_container(f"match.{ext}") == ext
    with pytest.raises(ValueError, match="Unsupported video container"):
        validate_container("clip.webm")


def test_sha256_compute_and_verify(tmp_path: Path) -> None:
    sample = tmp_path / "sample.bin"
    sample.write_bytes(b"phaselab-m1-integrity-check")
    digest = compute_sha256(sample)
    assert len(digest) == 64
    assert verify_sha256(sample, digest) is True
    assert verify_sha256(sample, "0" * 64) is False


def test_probe_video_synthetic_mp4(tmp_path: Path) -> None:
    video_path = tmp_path / "synthetic.mp4"
    _create_synthetic_mp4(video_path)

    meta = probe_video(video_path)
    assert meta.container == "mp4"
    assert meta.codec_name == "h264"
    assert meta.width == 320
    assert meta.height == 240
    assert meta.avg_fps == pytest.approx(25.0, abs=0.1)
    assert meta.frame_rate_mode == "CFR"
    assert meta.duration_sec > 0.0


def test_probe_video_missing_or_corrupt(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError):
        probe_video(tmp_path / "missing.mp4")

    corrupt = tmp_path / "corrupt.mp4"
    corrupt.write_bytes(b"not-a-valid-mp4")
    with pytest.raises(VideoProbeError):
        probe_video(corrupt)


def test_source_rights_defaults_and_authorization(tmp_path: Path) -> None:
    pending = SourceRightsRecord(
        source_id="src_pending",
        name="Unverified Public Clip",
        source_url_or_ref="https://example.com/clip",
        rights_holder="Unknown",
        license_type="UNVERIFIED",
        evidence_ref="pending-ticket-001",
    )
    assert pending.approval_status == ApprovalStatus.PENDING_REVIEW
    assert pending.research_permission == PermissionStatus.PENDING_REVIEW
    assert pending.is_authorized_for_research() is False

    with pytest.raises(ValidationError):
        SourceRightsRecord(
            source_id="src_invalid",
            name="Invalid Approved",
            source_url_or_ref="https://example.com",
            rights_holder="Club",
            license_type="Private",
            approval_status=ApprovalStatus.APPROVED,
            research_permission=PermissionStatus.PENDING_REVIEW,
            evidence_ref="contract-1",
        )

    approved = SourceRightsRecord(
        source_id="src_ok",
        name="Licensed Club Footage",
        source_url_or_ref="internal://club/match01",
        rights_holder="Example FC",
        license_type="Research-Only",
        research_permission=PermissionStatus.ALLOWED,
        commercial_permission=PermissionStatus.DENIED,
        approval_status=ApprovalStatus.APPROVED,
        expiry_date=date.today() + timedelta(days=30),
        evidence_ref="signed-mou-2026.pdf",
    )
    assert approved.is_authorized_for_research() is True
    assert approved.is_authorized_for_research(as_of=date.today() + timedelta(days=31)) is False

    registry = SourceRightsRegistry()
    registry.register(pending)
    registry.register(approved)
    reg_path = tmp_path / "registry.json"
    registry.save_json(reg_path)
    loaded = SourceRightsRegistry.load_json(reg_path)
    assert loaded.is_source_authorized("src_ok") is True
    assert loaded.is_source_authorized("src_pending") is False


def test_footage_inventory_jsonl_roundtrip(tmp_path: Path) -> None:
    video_path = tmp_path / "match.mp4"
    _create_synthetic_mp4(video_path)
    meta = probe_video(video_path)
    digest = compute_sha256(video_path)

    record = FootageInventoryRecord(
        footage_id="vid_001",
        source_id="src_ok",
        relative_path="datasets/raw/match.mp4",
        sha256=digest,
        file_size_bytes=video_path.stat().st_size,
        stream_metadata=meta,
    )
    inv = FootageInventory(items=[record])
    inv_path = tmp_path / "inventory.jsonl"
    inv.save_jsonl(inv_path)
    loaded = FootageInventory.load_jsonl(inv_path)
    assert len(loaded.items) == 1
    assert loaded.items[0].sha256 == digest
