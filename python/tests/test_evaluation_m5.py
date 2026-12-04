"""Tests for Phase 1.0 M5: Task-specific evaluation datasets, splitting, and leakage QC."""

from __future__ import annotations

from pathlib import Path

import pytest

from phaselab.datasets import (
    TASK_DATASET_IDS,
    DatasetEntryRecord,
    EvaluationDatasetManifest,
    EvaluationEntryRecord,
    SplitRatios,
    SplitType,
    TaskProtocol,
    check_match_leakage,
    generate_match_splits,
)
from phaselab.video import ApprovalStatus


def _make_entry(match_id: str, video_id: str, camera_id: str, split: SplitType = SplitType.UNASSIGNED) -> DatasetEntryRecord:
    return DatasetEntryRecord(
        dataset_id="ds_core",
        dataset_version="1.0.0",
        match_id=match_id,
        video_id=video_id,
        camera_id=camera_id,
        source_id="src_01",
        filename=f"{video_id}.mp4",
        format="mp4",
        codec="h264",
        width=1920,
        height=1080,
        fps=25.0,
        duration_sec=60.0,
        vfr_status="CFR",
        sha256="a" * 64,
        licensing_status=ApprovalStatus.APPROVED,
        split=split,
    )


def test_deterministic_match_level_split_and_test_lock() -> None:
    entries = [
        _make_entry("m_01", "v_01a", "cam_wide"),
        _make_entry("m_01", "v_01b", "cam_goal"),
        _make_entry("m_02", "v_02a", "cam_wide"),
        _make_entry("m_03", "v_03a", "cam_wide"),
        _make_entry("m_04", "v_04a", "cam_wide"),
    ]
    ratios = SplitRatios(train=0.5, val=0.25, test=0.25)
    splits_1 = generate_match_splits(entries, ratios=ratios, seed=42, locked_test_matches={"m_04"})
    splits_2 = generate_match_splits(entries, ratios=ratios, seed=42, locked_test_matches={"m_04"})
    assert splits_1 == splits_2
    assert splits_1["m_04"] == SplitType.TEST

    assigned = [_make_entry(e.match_id, e.video_id, e.camera_id, split=splits_1[e.match_id]) for e in entries]
    assert check_match_leakage(assigned) == []


def test_match_leakage_detected() -> None:
    leaked = [
        _make_entry("m_01", "v_01a", "cam_wide", split=SplitType.TRAIN),
        _make_entry("m_01", "v_01b", "cam_goal", split=SplitType.TEST),
    ]
    errors = check_match_leakage(leaked)
    assert len(errors) == 1
    assert "m_01" in errors[0]


def test_four_task_evaluation_manifests_and_immutability(tmp_path: Path) -> None:
    assert len(TASK_DATASET_IDS) == 4
    manifest = EvaluationDatasetManifest(
        dataset_id=TASK_DATASET_IDS[TaskProtocol.PLAYER_DETECTION],
        dataset_version="1.0.0",
        task_type=TaskProtocol.PLAYER_DETECTION,
        locked_test_matches=["m_02"],
        audit_log=["Initial v1.0.0 evaluation manifest"],
        entries=[
            EvaluationEntryRecord(
                dataset_id=TASK_DATASET_IDS[TaskProtocol.PLAYER_DETECTION],
                dataset_version="1.0.0",
                task_type=TaskProtocol.PLAYER_DETECTION,
                split=SplitType.TRAIN,
                match_id="m_01",
                video_id="v_01",
                camera_id="cam_wide",
                source_video_sha256="a" * 64,
                annotation_version="1.0.0",
                annotation_sha256="b" * 64,
            ),
            EvaluationEntryRecord(
                dataset_id=TASK_DATASET_IDS[TaskProtocol.PLAYER_DETECTION],
                dataset_version="1.0.0",
                task_type=TaskProtocol.PLAYER_DETECTION,
                split=SplitType.TEST,
                match_id="m_02",
                video_id="v_02",
                camera_id="cam_wide",
                source_video_sha256="c" * 64,
                annotation_version="1.0.0",
                annotation_sha256="d" * 64,
            ),
        ],
    )
    qc = manifest.validate_qc()
    assert qc.passed is True

    out = tmp_path / "eval_v1.0.0.json"
    manifest.save_json(out)
    with pytest.raises(FileExistsError):
        manifest.save_json(out)
