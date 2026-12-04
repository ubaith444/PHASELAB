"""Tests for Phase 1.3.9 ball observation persistence and Parquet export."""

from __future__ import annotations

from pathlib import Path

import pytest
from sqlalchemy import create_engine
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from phaselab.core.detection.ball.contracts import (
    BallBoundingBox,
    BallFrameObservation,
    BallInferenceMetadata,
    BallObservationStatus,
)
from phaselab.core.detection.ball.parquet_export import export_run_to_parquet
from phaselab.core.detection.ball.persistence import (
    BallObservationRepository,
    BallPersistenceBase,
)


def _meta() -> BallInferenceMetadata:
    return BallInferenceMetadata(
        model_name="yolo11n",
        model_version="11.0.0",
        configuration_id="ball_inference_1_3_4",
    )


def _sample_observations() -> list[BallFrameObservation]:
    return [
        BallFrameObservation(
            video_id="v1",
            frame_index=0,
            pts=0.0,
            image_width=1920,
            image_height=1080,
            status=BallObservationStatus.DETECTED,
            selected_bbox=BallBoundingBox(x1=100, y1=100, x2=120, y2=120, centre_x=110, centre_y=110),
            confidence=0.9,
            metadata=_meta(),
        ),
        BallFrameObservation(
            video_id="v1",
            frame_index=1,
            pts=0.04,
            image_width=1920,
            image_height=1080,
            status=BallObservationStatus.NOT_DETECTED,
            metadata=_meta(),
        ),
        BallFrameObservation(
            video_id="v1",
            frame_index=2,
            pts=0.08,
            image_width=1920,
            image_height=1080,
            status=BallObservationStatus.INVALID_FRAME,
            reason="corrupted",
            metadata=_meta(),
        ),
    ]


def test_persist_retrieve_duplicate_prevention_and_rollback() -> None:
    engine = create_engine("sqlite:///:memory:")
    BallPersistenceBase.metadata.create_all(engine)
    obs = _sample_observations()

    with Session(engine) as session:
        count = BallObservationRepository.persist_observations(session, "run_1", "m1", "job_1", obs)
        session.commit()
        assert count == 3

        rows = BallObservationRepository.get_run_observations(session, "run_1")
        assert [r.frame_index for r in rows] == [0, 1, 2]
        assert rows[0].bbox_x1 == 100.0
        assert rows[1].bbox_x1 is None
        assert rows[2].status == "INVALID_FRAME"

        # Duplicate (run_id + frame_index) raises IntegrityError and rolls back
        with pytest.raises(IntegrityError):
            BallObservationRepository.persist_observations(session, "run_1", "m1", "job_1", [obs[0]])
        session.rollback()


def test_parquet_export_raises_clear_error_without_pyarrow(tmp_path: Path) -> None:
    obs = _sample_observations()
    out = tmp_path / "run_1.parquet"
    try:
        import pyarrow  # noqa: F401
    except ImportError:
        with pytest.raises(RuntimeError, match="pyarrow is required"):
            export_run_to_parquet(obs, out, "run_1")
    else:
        exported = export_run_to_parquet(obs, out, "run_1")
        assert exported.exists()
