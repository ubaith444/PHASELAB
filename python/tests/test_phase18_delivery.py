"""1.8.6 End-to-end integration, API, worker, rendering, and artifact tests."""

from pathlib import Path

import cv2
import numpy as np
from fastapi.testclient import TestClient

from phaselab.data.artifacts import ArtifactManager
from phaselab.data.contracts import (
    BallDetectionContract,
    PlayerDetectionContract,
    TeamClassificationContract,
    TrackingObservationContract,
)
from phaselab.delivery.api import create_app
from phaselab.delivery.integrator import integrate_cv_outputs
from phaselab.delivery.renderer import render_annotated_video
from phaselab.delivery.security import Role, create_access_token
from phaselab.delivery.worker import JobState, ProcessingWorker


def test_cv_integration_and_annotated_video_rendering(tmp_path: Path) -> None:
    p_dets = [
        PlayerDetectionContract(
            detection_id=f"d_{i}", job_id="j1", video_id="v1", frame_index=i,
            timestamp_ms=i * 40.0, x1=20, y1=20, x2=60, y2=100, confidence=0.9,
        )
        for i in range(5)
    ]
    trks = [
        TrackingObservationContract(
            observation_id=f"o_{i}", job_id="j1", video_id="v1", frame_index=i,
            timestamp_ms=i * 40.0, detection_id=f"d_{i}", track_id="trk_1",
            x1=20, y1=20, x2=60, y2=100, confidence=0.9,
        )
        for i in range(5)
    ]
    clss = [
        TeamClassificationContract(
            job_id="j1", track_id="trk_1", predicted_affiliation="HOME",
            predicted_role="OUTFIELD_PLAYER", final_affiliation="HOME",
            final_role="OUTFIELD_PLAYER", is_verified=True, confidence=0.95,
        )
    ]
    balls = [
        BallDetectionContract(
            job_id="j1", video_id="v1", frame_index=0, timestamp_ms=0.0,
            status="DETECTED", x1=100, y1=100, x2=110, y2=110, confidence=0.8,
        ),
        BallDetectionContract(
            job_id="j1", video_id="v1", frame_index=1, timestamp_ms=40.0, status="MISSING",
        ),
    ]

    bundles = integrate_cv_outputs(p_dets, trks, clss, balls)
    assert len(bundles) == 5
    assert bundles[1].ball is not None and bundles[1].ball.status == "MISSING"

    frames = [np.zeros((180, 320, 3), dtype=np.uint8) for _ in range(5)]
    out_mp4 = render_annotated_video(frames, bundles, tmp_path / "annotated.mp4", fps=25.0)
    assert out_mp4.exists()

    cap = cv2.VideoCapture(str(out_mp4))
    assert int(cap.get(cv2.CAP_PROP_FRAME_COUNT)) == 5
    assert int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)) == 320
    assert int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT)) == 180
    cap.release()


def test_fastapi_endpoints_worker_and_artifact_download(tmp_path: Path) -> None:
    app = create_app()
    client = TestClient(app)
    token = create_access_token("u_analyst", "org_1", Role.ANALYST, app.state.jwt_secret)
    headers = {"Authorization": f"Bearer {token}"}

    # Auth required
    assert client.post("/api/v1/videos", json={}).status_code == 401

    # Register video
    rv = client.post(
        "/api/v1/videos",
        headers=headers,
        json={
            "video_id": "v_test",
            "sha256": "a" * 64,
            "storage_uri": "/tmp/v_test.mp4",
            "fps": 25.0,
            "width": 320,
            "height": 180,
            "frame_count": 5,
        },
    )
    assert rv.status_code == 201
    assert client.get("/api/v1/videos/v_test", headers=headers).status_code == 200

    # Idempotent job submission
    import uuid
    idem_key = f"idem_{uuid.uuid4().hex[:8]}"
    rj1 = client.post("/api/v1/processing-jobs", headers=headers, json={"video_id": "v_test", "idempotency_key": idem_key})
    rj2 = client.post("/api/v1/processing-jobs", headers=headers, json={"video_id": "v_test", "idempotency_key": idem_key})
    assert rj1.status_code == 202
    assert rj1.json()["job_id"] == rj2.json()["job_id"]
    jid = rj1.json()["job_id"]

    # Worker processes job & publishes artifact
    art_file = tmp_path / "result.json"
    art_file.write_text('{"ok": true}', encoding="utf-8")
    mgr = ArtifactManager()

    def _run_stage(job, stage) -> None:
        if stage == JobState.EXPORTING:
            art = mgr.register_artifact(job.job_id, "manifest", "json", str(art_file))
            app.state.artifacts[art.artifact_id] = art
            job.artifact_ids.append(art.artifact_id)

    worker = ProcessingWorker(app.state.jobs, app.state.queue)
    done_job = worker.process_next(_run_stage)
    assert done_job is not None and done_job.state == JobState.COMPLETED

    # Progress & artifact download
    prog = client.get(f"/api/v1/processing-jobs/{jid}/progress", headers=headers).json()
    assert prog["state"] == "COMPLETED" and prog["progress_pct"] == 100.0

    arts = client.get(f"/api/v1/processing-jobs/{jid}/artifacts", headers=headers).json()
    assert len(arts) == 1
    aid = arts[0]["artifact_id"]
    assert client.get(f"/api/v1/artifacts/{aid}", headers=headers).status_code == 200
    dl = client.get(f"/api/v1/artifacts/{aid}/download", headers=headers)
    assert dl.status_code == 200 and dl.text == '{"ok": true}'

    # Cancel queued job
    rj3 = client.post("/api/v1/processing-jobs", headers=headers, json={"video_id": "v_test"})
    jid3 = rj3.json()["job_id"]
    rc = client.post(f"/api/v1/processing-jobs/{jid3}/cancel", headers=headers)
    assert rc.status_code == 200 and rc.json()["state"] == "CANCELLED"
