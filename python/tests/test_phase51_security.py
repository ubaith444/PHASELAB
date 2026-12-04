"""Phase 5.1 Security, RBAC, Tenant Isolation (IDOR), and Rate-Limiting tests."""

from fastapi.testclient import TestClient

from phaselab.delivery.api import create_app
from phaselab.delivery.security import Role, create_access_token, hash_password, verify_password


def test_password_hashing_and_verification() -> None:
    hashed = hash_password("S3cur3P@ss!")
    assert verify_password("S3cur3P@ss!", hashed) is True
    assert verify_password("wrong", hashed) is False


def test_rbac_tenant_isolation_revocation_and_health() -> None:
    app = create_app(jwt_secret="test-secret-key", rate_limit_per_min=100)
    client = TestClient(app)

    assert client.get("/health").json() == {"status": "ok"}
    assert client.get("/ready").json()["status"] == "ready"

    t_org_a_analyst = create_access_token("u1", "org_a", Role.ANALYST, "test-secret-key")
    t_org_a_viewer = create_access_token("u2", "org_a", Role.VIEWER, "test-secret-key")
    t_org_b_analyst = create_access_token("u3", "org_b", Role.ANALYST, "test-secret-key")

    # Viewer cannot write -> 403
    rv_deny = client.post(
        "/api/v1/videos",
        headers={"Authorization": f"Bearer {t_org_a_viewer}"},
        json={"video_id": "v1", "sha256": "a" * 64, "storage_uri": "/v1.mp4", "fps": 25.0, "width": 1280, "height": 720, "frame_count": 10},
    )
    assert rv_deny.status_code == 403

    # Analyst in org_a registers video and submits job
    rv_ok = client.post(
        "/api/v1/videos",
        headers={"Authorization": f"Bearer {t_org_a_analyst}"},
        json={"video_id": "v1", "sha256": "a" * 64, "storage_uri": "/v1.mp4", "fps": 25.0, "width": 1280, "height": 720, "frame_count": 10},
    )
    assert rv_ok.status_code == 201
    rj = client.post(
        "/api/v1/processing-jobs",
        headers={"Authorization": f"Bearer {t_org_a_analyst}"},
        json={"video_id": "v1"},
    )
    assert rj.status_code == 202
    jid = rj.json()["job_id"]

    # Cross-tenant IDOR attempt by org_b -> 403
    assert client.get(f"/api/v1/videos/v1", headers={"Authorization": f"Bearer {t_org_b_analyst}"}).status_code == 403
    assert client.get(f"/api/v1/processing-jobs/{jid}", headers={"Authorization": f"Bearer {t_org_b_analyst}"}).status_code == 403

    # Token revocation -> 401
    assert client.post("/api/v1/auth/revoke", headers={"Authorization": f"Bearer {t_org_a_analyst}"}).status_code == 200
    assert client.get("/api/v1/videos/v1", headers={"Authorization": f"Bearer {t_org_a_analyst}"}).status_code == 401


def test_rate_limiting() -> None:
    app = create_app(jwt_secret="test-secret-key", rate_limit_per_min=3)
    client = TestClient(app)
    assert client.get("/health").status_code == 200
    assert client.get("/health").status_code == 200
    assert client.get("/health").status_code == 200
    assert client.get("/health").status_code == 429
