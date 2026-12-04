"""Unit tests for 1.5.1 Dataset, 1.5.2 Crop Extraction, and 1.5.3 Quality Assessment."""

from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pytest

from phaselab.core.team_classification.contracts import (
    BoundingBox,
    CropAnnotation,
    CropQualityTier,
    DatasetSplit,
    PlayerRole,
    TeamAffiliation,
)
from phaselab.core.team_classification.crop_extractor import extract_torso_crop
from phaselab.core.team_classification.dataset import (
    assign_match_splits,
    build_manifest,
    load_annotations_jsonl,
    save_annotations_jsonl,
    validate_no_match_leakage,
)
from phaselab.core.team_classification.quality import assess_crop_quality


def test_match_level_splits_prevent_leakage(tmp_path: Path) -> None:
    splits = assign_match_splits(["m1", "m2", "m3", "m4", "m5"])
    assert len(set(splits.keys())) == 5
    assert set(splits.values()) == {DatasetSplit.TRAIN, DatasetSplit.DEV, DatasetSplit.EVAL}

    now = datetime.now(timezone.utc)
    anns = [
        CropAnnotation(
            crop_id=f"c_{i}",
            match_id=f"m{(i % 5) + 1}",
            video_id="v1",
            frame_index=i,
            track_id="t1",
            split=splits[f"m{(i % 5) + 1}"],
            affiliation=TeamAffiliation.HOME,
            role=PlayerRole.OUTFIELD_PLAYER,
            annotator_id="a1",
            annotated_at=now,
        )
        for i in range(10)
    ]
    out_file = tmp_path / "anns.jsonl"
    save_annotations_jsonl(anns, out_file)
    loaded = load_annotations_jsonl(out_file)
    assert len(loaded) == 10
    manifest = build_manifest("ds_test", "1.0", loaded)
    assert manifest.total_crops == 10

    # Introduce leakage
    anns[0].split = DatasetSplit.EVAL if anns[0].split != DatasetSplit.EVAL else DatasetSplit.TRAIN
    with pytest.raises(ValueError, match="leakage"):
        validate_no_match_leakage(anns)


def test_extract_torso_crop_provenance() -> None:
    frame = np.zeros((720, 1280, 3), dtype=np.uint8)
    frame[220:320, 510:550] = [200, 30, 30]  # red jersey
    extracted = extract_torso_crop(
        frame_rgb=frame,
        match_id="m1",
        video_id="v1",
        frame_index=42,
        timestamp_ms=1680.0,
        track_id="trk_9",
        source_bbox=BoundingBox(x1=500, y1=200, x2=560, y2=360),
    )
    assert extracted.provenance.frame_index == 42
    assert extracted.provenance.timestamp_ms == 1680.0
    assert extracted.provenance.track_id == "trk_9"
    assert extracted.image_rgb.shape[0] > 0 and extracted.image_rgb.shape[1] > 0


def test_quality_assessment_tiers() -> None:
    # High quality textured red jersey crop
    rng = np.random.default_rng(42)
    good = np.zeros((60, 40, 3), dtype=np.uint8)
    good[:, :] = [190, 40, 40]
    good[::2, ::2] = [220, 60, 60]  # texture for Laplacian
    q_good = assess_crop_quality(good)
    assert q_good.is_usable is True
    assert q_good.quality_tier in {CropQualityTier.HIGH, CropQualityTier.MEDIUM}

    # Tiny blurry dark crop -> REJECTED
    bad = np.zeros((8, 6, 3), dtype=np.uint8)
    q_bad = assess_crop_quality(bad)
    assert q_bad.is_usable is False
    assert q_bad.quality_tier == CropQualityTier.REJECTED
    assert "low_resolution" in q_bad.rejection_reasons
