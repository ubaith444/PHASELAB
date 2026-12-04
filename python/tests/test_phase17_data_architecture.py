"""1.7.8 Comprehensive tests for Phase 1.7 Data Architecture."""

from datetime import date, datetime, timezone
from pathlib import Path

import numpy as np
import pytest
from pydantic import ValidationError
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from phaselab.data.artifacts import ArtifactManager
from phaselab.data.contracts import (
    BallDetectionContract,
    FrameRecordContract,
    PlayerDetectionContract,
    TeamClassificationContract,
    TrackingObservationContract,
)
from phaselab.data.db_models import MatchORM, Phase17Base, ProcessingJobORM, VideoORM
from phaselab.data.exporter import (
    export_and_verify_parquet,
    export_annotated_mp4,
    export_csv,
    export_json_manifest,
)
from phaselab.data.provenance import build_provenance
from phaselab.data.validation import (
    validate_artifact_integrity,
    validate_ball_observations,
    validate_frame_ordering,
    validate_player_detections,
    validate_tracking_consistency,
)


def test_db_models_sqlite_lifecycle() -> None:
    engine = create_engine("sqlite:///:memory:")
    Phase17Base.metadata.create_all(engine)
    now = datetime.now(timezone.utc)
    with Session(engine) as session:
        session.add(MatchORM(match_id="m1", competition="ISL", season="2025", match_date=date(2025, 11, 1)))
        session.add(VideoORM(video_id="v1", match_id="m1", sha256="a" * 64, storage_uri="/v1.mp4", fps=25.0, width=1920, height=1080, frame_count=100))
        session.add(ProcessingJobORM(job_id="j1", video_id="v1", match_id="m1", status="COMPLETED", config_json="{}", provenance_json="{}", started_at=now, ended_at=now))
        session.commit()
        assert session.get(ProcessingJobORM, "j1") is not None


def test_contracts_and_validation() -> None:
    with pytest.raises(ValidationError):
        PlayerDetectionContract(
            detection_id="d1", job_id="j1", video_id="v1", frame_index=0, timestamp_ms=0.0,
            x1=50, y1=10, x2=10, y2=50, confidence=0.9,
        )

    frames = [
        FrameRecordContract(job_id="j1", video_id="v1", frame_index=0, pts=0.0, timestamp_ms=0.0),
        FrameRecordContract(job_id="j1", video_id="v1", frame_index=1, pts=0.04, timestamp_ms=40.0),
    ]
    validate_frame_ordering(frames)

    ball = [BallDetectionContract(job_id="j1", video_id="v1", frame_index=0, timestamp_ms=0.0, status="MISSING")]
    validate_ball_observations(ball)


def test_parquet_csv_json_mp4_export_and_integrity(tmp_path: Path) -> None:
    dets = [
        PlayerDetectionContract(
            detection_id=f"d_{i}", job_id="j1", video_id="v1", match_id="m1",
            frame_index=i, timestamp_ms=i * 40.0, x1=10.0, y1=20.0, x2=50.0, y2=120.0, confidence=0.95,
        )
        for i in range(5)
    ]
    validate_player_detections(dets)

    pq_path = tmp_path / "dets.parquet"
    artifact, read_back = export_and_verify_parquet(dets, PlayerDetectionContract, pq_path, "j1", "player_detections")
    assert len(read_back) == 5
    validate_artifact_integrity(artifact)

    # Never overwrite
    with pytest.raises(FileExistsError):
        export_and_verify_parquet(dets, PlayerDetectionContract, pq_path, "j1", "player_detections")

    csv_path = export_csv(dets, tmp_path / "dets.csv")
    assert csv_path.exists()

    prov = build_provenance("j1", "v1", "a" * 64, "yolo11n", "1.0", "b" * 64)
    json_path = export_json_manifest(prov.model_dump(mode="json"), tmp_path / "manifest.json")
    assert json_path.exists()

    frames_bgr = [np.zeros((64, 64, 3), dtype=np.uint8) for _ in range(3)]
    mp4_path = export_annotated_mp4(frames_bgr, tmp_path / "out.mp4")
    assert mp4_path.exists() and mp4_path.stat().st_size > 0
