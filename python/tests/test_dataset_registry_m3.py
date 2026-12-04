"""Tests for Phase 1.0 M3: Versioned dataset registry, JSONL, checksums, and CLI."""

from __future__ import annotations

from pathlib import Path

import pytest
from pydantic import ValidationError

from phaselab.datasets import (
    AnnotationStatus,
    DatasetEntryRecord,
    DatasetManifest,
    SplitType,
)
from phaselab.datasets.cli import main as cli_main
from phaselab.video import ApprovalStatus, compute_sha256


def _sample_entry(
    video_id: str = "vid_001",
    sha256: str = "a" * 64,
    filename: str = "match01.mp4",
    licensing_status: ApprovalStatus = ApprovalStatus.APPROVED,
    dataset_version: str = "1.0.0",
) -> DatasetEntryRecord:
    return DatasetEntryRecord(
        dataset_id="ds_player_det",
        dataset_version=dataset_version,
        match_id="m_001",
        video_id=video_id,
        camera_id="cam_01",
        source_id="src_01",
        filename=filename,
        format="mp4",
        codec="h264",
        width=1920,
        height=1080,
        fps=25.0,
        duration_sec=120.0,
        vfr_status="CFR",
        sha256=sha256,
        licensing_status=licensing_status,
        annotation_status=AnnotationStatus.ANNOTATED,
        split=SplitType.TRAIN,
    )


def test_entry_validation_and_semver() -> None:
    with pytest.raises(ValidationError):
        _sample_entry(dataset_version="v1")
    with pytest.raises(ValidationError):
        _sample_entry(sha256="not-hex")


def test_manifest_duplicate_ids_and_version_overwrite(tmp_path: Path) -> None:
    manifest = DatasetManifest(dataset_id="ds_player_det", dataset_version="1.0.0")
    manifest.add_entry(_sample_entry("vid_001"))

    with pytest.raises(ValueError, match="Duplicate video_id"):
        manifest.add_entry(_sample_entry("vid_001"))

    out = tmp_path / "manifest_v1.0.0.json"
    manifest.save_json(out)
    with pytest.raises(FileExistsError, match="Refusing to overwrite"):
        manifest.save_json(out)


def test_manifest_checksum_and_licensing_validation(tmp_path: Path) -> None:
    raw_file = tmp_path / "match01.mp4"
    raw_file.write_bytes(b"synthetic-video-bytes")
    actual_sha = compute_sha256(raw_file)

    manifest = DatasetManifest(dataset_id="ds_player_det", dataset_version="1.0.0")
    manifest.add_entry(_sample_entry("vid_ok", sha256=actual_sha))
    assert manifest.validate_entries(root_dir=tmp_path) == []

    manifest_bad = DatasetManifest(dataset_id="ds_player_det", dataset_version="1.0.0")
    manifest_bad.add_entry(
        _sample_entry("vid_bad", sha256="0" * 64, licensing_status=ApprovalStatus.PENDING_REVIEW)
    )
    errors = manifest_bad.validate_entries(root_dir=tmp_path)
    assert len(errors) == 2
    assert any("PENDING_REVIEW" in e for e in errors)
    assert any("checksum mismatch" in e for e in errors)


def test_jsonl_roundtrip_and_cli(tmp_path: Path) -> None:
    raw_file = tmp_path / "match01.mp4"
    raw_file.write_bytes(b"video-content")
    sha = compute_sha256(raw_file)

    manifest = DatasetManifest(
        dataset_id="ds_player_det",
        dataset_version="1.0.0",
        description="Test dataset",
        changelog=["Initial"],
    )
    manifest.add_entry(_sample_entry("vid_001", sha256=sha))

    jsonl_path = tmp_path / "entries.jsonl"
    manifest.save_jsonl(jsonl_path)
    loaded_entries = DatasetManifest.load_jsonl_entries(jsonl_path)
    assert len(loaded_entries) == 1
    assert loaded_entries[0].video_id == "vid_001"

    reg_out = tmp_path / "cli_manifest.json"
    assert cli_main(
        [
            "register",
            "--dataset-id",
            "ds_cli",
            "--version",
            "1.0.0",
            "--output",
            str(reg_out),
        ]
    ) == 0
    assert cli_main(["validate", "--manifest", str(reg_out)]) == 0
    assert cli_main(["list", "--dir", str(tmp_path)]) == 0
    assert cli_main(["inspect", "--manifest", str(reg_out)]) == 0
