"""Tests for Phase 1.3.0 dataset readiness validation."""

from __future__ import annotations

import json
from pathlib import Path
from unittest.mock import patch

from phaselab.datasets.readiness import (
    MANIFEST_FIELDS,
    compute_sha256,
    discover_videos,
    validate_dataset_readiness,
    write_manifests,
)


def test_empty_datasets_is_blocked(tmp_path: Path) -> None:
    datasets_root = tmp_path / "datasets"
    datasets_root.mkdir()

    result = validate_dataset_readiness(datasets_root, repo_root=tmp_path)
    assert result["status"] == "BLOCKED"
    assert result["total_discovered"] == 0
    assert result["eligible_count"] == 0
    assert "No video files found in datasets/." in result["blockers"]

    videos_jsonl = tmp_path / "videos.jsonl"
    versions_json = tmp_path / "dataset_versions.json"
    write_manifests(result, videos_jsonl, versions_json)

    assert videos_jsonl.read_text(encoding="utf-8") == ""
    versions = json.loads(versions_json.read_text(encoding="utf-8"))
    assert versions["versions"][0]["status"] == "BLOCKED"


def test_discover_and_validate_videos_handles_verified_duplicate_corrupted_and_unverified(
    tmp_path: Path,
) -> None:
    datasets_root = tmp_path / "datasets"
    raw_dir = datasets_root / "ball_detection" / "raw" / "chennaiyin_fc"
    raw_dir.mkdir(parents=True)

    valid_v1 = raw_dir / "cfc_match_01.mp4"
    valid_v1.write_bytes(b"valid-video-bytes-1")
    dup_v1 = raw_dir / "cfc_match_01_copy.mp4"
    dup_v1.write_bytes(b"valid-video-bytes-1")
    unverified_v2 = raw_dir / "cfc_match_02.mkv"
    unverified_v2.write_bytes(b"valid-video-bytes-2")
    corrupted_v3 = raw_dir / "corrupted.avi"
    corrupted_v3.write_bytes(b"bad-bytes")
    ignored_txt = raw_dir / "notes.txt"
    ignored_txt.write_text("not a video", encoding="utf-8")

    discovered = discover_videos(datasets_root)
    assert [p.name for p in discovered] == [
        "cfc_match_01.mp4",
        "cfc_match_01_copy.mp4",
        "cfc_match_02.mkv",
        "corrupted.avi",
    ]

    def fake_probe(path: Path) -> dict[str, object]:
        if path.name == "corrupted.avi":
            return {"readable": False, "error": "Invalid data found"}
        return {
            "readable": True,
            "duration": 90.5,
            "width": 1920,
            "height": 1080,
            "codec": "h264",
            "fps": 25.0,
            "timebase": "1/90000",
            "timestamp_status": "available",
        }

    overrides = {
        "datasets/ball_detection/raw/chennaiyin_fc/cfc_match_01.mp4": {
            "match_id": "isl_2023_24_cfc_m01",
            "season": "2023-24",
            "home_team": "Chennaiyin FC",
            "away_team": "Bengaluru FC",
            "match_date": "2023-12-13",
            "source": "FSDL Official Archive",
            "licence": "FSDL_ML_RESEARCH_2026",
            "usage_permission": "ml_training_permitted",
        }
    }

    with patch("phaselab.datasets.readiness.probe_video_ffprobe", side_effect=fake_probe):
        result = validate_dataset_readiness(
            datasets_root, repo_root=tmp_path, metadata_overrides=overrides
        )

    assert result["status"] == "READY"
    assert result["total_discovered"] == 4
    assert result["eligible_count"] == 2
    assert result["duplicate_count"] == 1
    assert result["corrupted_count"] == 1
    assert result["unverified_license_count"] == 1

    statuses = {r.file_path.split("/")[-1]: r.validation_status for r in result["records"]}
    assert statuses == {
        "cfc_match_01.mp4": "verified",
        "cfc_match_01_copy.mp4": "duplicate",
        "cfc_match_02.mkv": "verified",
        "corrupted.avi": "corrupted",
    }

    videos_jsonl = tmp_path / "videos.jsonl"
    versions_json = tmp_path / "dataset_versions.json"
    write_manifests(result, videos_jsonl, versions_json)

    lines = [json.loads(line) for line in videos_jsonl.read_text(encoding="utf-8").splitlines()]
    assert len(lines) == 4
    for entry in lines:
        assert list(entry.keys()) == MANIFEST_FIELDS
        assert entry["sha256"] == compute_sha256(tmp_path / entry["file_path"])
