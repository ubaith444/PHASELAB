"""Phase 6.1-6.10 Production Validation & Reliability tests."""

from pathlib import Path

import cv2
import numpy as np
from fastapi.testclient import TestClient

from phaselab.data.artifacts import ArtifactManager
from phaselab.data.contracts import FrameRecordContract
from phaselab.delivery.api import create_app
from phaselab.delivery.security import Role, create_access_token
from phaselab.validation.accuracy_audit import compute_spatial_errors
from phaselab.validation.pipeline_validator import validate_pipeline_outputs


def test_pipeline_validator_and_spatial_errors(tmp_path: Path) -> None:
    f = tmp_path / "test.json"
    f.write_text('{"ok": true}', encoding="utf-8")
    mgr = ArtifactManager()
    art = mgr.register_artifact("j1", "manifest", "json", str(f))
    frames = [
        FrameRecordContract(job_id="j1", video_id="v1", frame_index=0, pts=0.0, timestamp_ms=0.0),
        FrameRecordContract(job_id="j1", video_id="v1", frame_index=1, pts=0.04, timestamp_ms=40.0),
    ]
    res = validate_pipeline_outputs(frames, [art], mgr)
    assert res.passed is True and res.artifacts_verified == 1

    pred = np.array([[10.0, 20.0], [30.0, 40.0]])
    gt = np.array([[10.3, 20.4], [30.0, 40.0]])
    err = compute_spatial_errors(pred, gt)
    assert err is not None and abs(err.mae_m - 0.25) < 1e-6


def test_reliability_corrupted_video_and_duplicate_jobs(tmp_path: Path) -> None:
    bad_mp4 = tmp_path / "corrupt.mp4"
    bad_mp4.write_bytes(b"not_a_valid_mp4_stream")
    cap = cv2.VideoCapture(str(bad_mp4))
    ok, _ = cap.read()
    cap.release()
    assert ok is False

    app = create_app(jwt_secret="val-secret")
    client = TestClient(app)
    tok = create_access_token("u1", "org_1", Role.ANALYST, "val-secret")
    hdr = {"Authorization": f"Bearer {tok}"}
    client.post("/api/v1/videos", headers=hdr, json={"video_id": "v1", "sha256": "a" * 64, "storage_uri": "/v1.mp4", "fps": 25.0, "width": 1280, "height": 720, "frame_count": 10})
    r1 = client.post("/api/v1/processing-jobs", headers=hdr, json={"video_id": "v1", "idempotency_key": "k1"})
    r2 = client.post("/api/v1/processing-jobs", headers=hdr, json={"video_id": "v1", "idempotency_key": "k1"})
    assert r1.json()["job_id"] == r2.json()["job_id"]
