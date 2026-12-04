"""1.8.4 & 5.1 Versioned, hardened FastAPI delivery layer with JWT, RBAC, and tenant isolation."""

from __future__ import annotations

import os
import uuid
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any

from fastapi import Depends, FastAPI, File, Header, HTTPException, Request, Response, UploadFile, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session

from phaselab.config import get_database_url
from phaselab.data.contracts import ArtifactMetadataContract
from phaselab.database.models import (
    IngestedVideoORM,
    MatchEventORM,
    MatchORM,
    OutboxEventORM,
    PlayerMatchParticipationORM,
    PlayerORM,
    ProcessingJobORM,
    ReportORM,
)
from phaselab.delivery.security import (
    AuthUser,
    InMemoryRateLimiter,
    RedisRevokedTokenStore,
    Role,
    SecurityAuditLog,
    create_access_token,
    decode_access_token,
    hash_password,
    verify_password,
)
from phaselab.delivery.worker import InMemoryJobQueue, JobRecord, JobState, RedisJobQueue


class VideoRegisterRequest(BaseModel):
    video_id: str | None = None
    sha256: str = Field(min_length=64, max_length=64)
    storage_uri: str = Field(min_length=1)
    fps: float = Field(gt=0.0)
    width: int = Field(gt=0)
    height: int = Field(gt=0)
    frame_count: int = Field(ge=0)


class JobCreateRequest(BaseModel):
    video_id: str = Field(min_length=1)
    idempotency_key: str | None = None


class JobResponse(BaseModel):
    job_id: str
    video_id: str
    state: JobState
    progress_pct: float
    attempts: int
    error_message: str | None = None
    artifact_ids: list[str] = Field(default_factory=list)


class LoginRequest(BaseModel):
    email: str = Field(min_length=3)
    password: str = Field(min_length=1)


class MatchCreateRequest(BaseModel):
    competition: str = Field(min_length=1)
    season: str = Field(min_length=1)
    home_team: str = Field(min_length=1)
    away_team: str = Field(min_length=1)
    match_date: str = Field(min_length=1)
    venue: str | None = None


def create_app(jwt_secret: str | None = None, rate_limit_per_min: int = 120) -> FastAPI:
    app = FastAPI(title="PHASELAB Delivery API", version="1.8.0")
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    from dotenv import load_dotenv

    load_dotenv()
    app_env = os.getenv("PHASELAB_ENV", "development").lower()
    secret = jwt_secret or os.getenv("PHASELAB_JWT_SECRET")
    min_secret_len = 32 if app_env == "production" else 12
    if not secret or len(secret) < min_secret_len:
        raise ValueError(f"PHASELAB_JWT_SECRET must be set and at least {min_secret_len} characters")

    videos: dict[str, dict[str, Any]] = {}
    matches: dict[str, dict[str, Any]] = {}
    jobs: dict[str, JobRecord] = {}
    users: dict[str, dict[str, Any]] = {
        "admin@phaselab.ai": {
            "user_id": "usr_admin",
            "email": "admin@phaselab.ai",
            "org_id": "org_default",
            "role": Role.ADMIN,
            "password_hash": hash_password(os.getenv("PHASELAB_ADMIN_PASSWORD", "phaselab-admin")),
        },
        "analyst@phaselab.ai": {
            "user_id": "usr_analyst",
            "email": "analyst@phaselab.ai",
            "org_id": "org_default",
            "role": Role.ANALYST,
            "password_hash": hash_password(os.getenv("PHASELAB_ANALYST_PASSWORD", "phaselab-analyst")),
        },
    }
    job_orgs: dict[str, str] = {}
    artifact_orgs: dict[str, str] = {}
    idempotency_index: dict[str, str] = {}
    artifacts: dict[str, ArtifactMetadataContract] = {}
    redis_url = os.getenv("PHASELAB_REDIS_URL")
    revoked_jtis: set[str] | RedisRevokedTokenStore
    if redis_url:
        revoked_jtis = RedisRevokedTokenStore(redis_url)
        revoked_jtis._client.ping()
    elif app_env == "production":
        raise RuntimeError("PHASELAB_REDIS_URL is required in production (in-memory revocation disabled)")
    else:
        revoked_jtis = set()
    db_url = get_database_url()
    db_engine = None
    try:
        eng = create_engine(db_url, pool_pre_ping=True)
        with eng.connect():
            pass
        db_engine = eng
    except Exception:
        db_engine = None

    queue: InMemoryJobQueue | RedisJobQueue
    if redis_url:
        rq = RedisJobQueue(redis_url)
        _ = len(rq)
        queue = rq
    else:
        queue = InMemoryJobQueue()
    limiter = InMemoryRateLimiter(max_requests=rate_limit_per_min, window_seconds=60)
    audit = SecurityAuditLog()

    app.state.videos = videos
    app.state.jobs = jobs
    app.state.job_orgs = job_orgs
    app.state.artifact_orgs = artifact_orgs
    app.state.artifacts = artifacts
    app.state.queue = queue
    app.state.jwt_secret = secret
    app.state.revoked_jtis = revoked_jtis
    app.state.audit = audit

    @app.middleware("http")
    async def add_correlation_and_rate_limit(request: Request, call_next: Any) -> Response:
        client_key = request.client.host if request.client else "unknown"
        if not limiter.allow(client_key):
            return Response(content='{"detail":"Rate limit exceeded"}', status_code=429, media_type="application/json")
        corr_id = request.headers.get("X-Correlation-ID", str(uuid.uuid4()))
        response = await call_next(request)
        response.headers["X-Correlation-ID"] = corr_id
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        return response

    def require_auth(authorization: str | None = Header(default=None)) -> AuthUser:
        if not authorization or not authorization.startswith("Bearer "):
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Missing or invalid Bearer token")
        token = authorization.removeprefix("Bearer ").strip()
        try:
            return decode_access_token(token, secret, revoked_jtis=revoked_jtis)
        except ValueError as exc:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=str(exc)) from exc

    def require_writer(user: AuthUser = Depends(require_auth)) -> AuthUser:
        if user.role not in (Role.ADMIN, Role.ANALYST):
            audit.record("rbac_denied", user.user_id, user.org_id, f"Role {user.role.value} denied write")
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Insufficient role permissions")
        return user

    @app.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    @app.get("/ready")
    def ready() -> dict[str, Any]:
        return {
            "status": "ready",
            "queue_depth": len(queue),
            "db": "ok" if db_engine is not None else "unavailable",
            "redis": "ok" if isinstance(queue, RedisJobQueue) else "in_memory",
        }

    @app.post("/api/v1/auth/login")
    def login(req: LoginRequest) -> dict[str, Any]:
        u = users.get(req.email.lower())
        if not u or not verify_password(req.password, u["password_hash"]):
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid email or password")
        token = create_access_token(u["user_id"], u["org_id"], u["role"], secret)
        return {
            "access_token": token,
            "token_type": "bearer",
            "user": {"user_id": u["user_id"], "org_id": u["org_id"], "role": u["role"].value},
        }

    @app.get("/api/v1/auth/me")
    def get_me(user: AuthUser = Depends(require_auth)) -> dict[str, str]:
        return {"user_id": user.user_id, "org_id": user.org_id, "role": user.role.value, "jti": user.jti}

    @app.post("/api/v1/auth/revoke")
    def revoke_token(user: AuthUser = Depends(require_auth)) -> dict[str, str]:
        revoked_jtis.add(user.jti)
        audit.record("token_revoked", user.user_id, user.org_id, f"Revoked jti={user.jti}")
        return {"status": "revoked"}

    @app.get("/api/v1/dashboard/summary")
    def dashboard_summary(user: AuthUser = Depends(require_auth)) -> dict[str, Any]:
        org_matches = [m for m in matches.values() if user.role == Role.ADMIN or m["org_id"] == user.org_id]
        org_jobs = [j for jid, j in jobs.items() if user.role == Role.ADMIN or job_orgs.get(jid) == user.org_id]
        return {
            "total_matches": len(org_matches),
            "total_jobs": len(org_jobs),
            "queued_jobs": sum(1 for j in org_jobs if j.state == JobState.QUEUED),
            "completed_jobs": sum(1 for j in org_jobs if j.state == JobState.COMPLETED),
            "failed_jobs": sum(1 for j in org_jobs if j.state == JobState.FAILED),
        }

    @app.get("/api/v1/matches")
    def list_matches(user: AuthUser = Depends(require_auth)) -> list[dict[str, Any]]:
        if db_engine is not None:
            with Session(db_engine) as session:
                rows = session.scalars(select(MatchORM)).all()
                return [
                    {
                        "match_id": r.match_id,
                        "competition": r.competition,
                        "season": r.season,
                        "home_team": r.home_team,
                        "away_team": r.away_team,
                        "match_date": r.match_date.isoformat(),
                        "venue": r.venue,
                    }
                    for r in rows
                ]
        return [m for m in matches.values() if user.role == Role.ADMIN or m["org_id"] == user.org_id]

    @app.post("/api/v1/matches", status_code=status.HTTP_201_CREATED)
    def create_match(req: MatchCreateRequest, user: AuthUser = Depends(require_writer)) -> dict[str, Any]:
        mid = f"match_{uuid.uuid4().hex[:12]}"
        if db_engine is not None:
            with Session(db_engine) as session:
                row = MatchORM(
                    match_id=mid,
                    competition=req.competition,
                    season=req.season,
                    home_team=req.home_team,
                    away_team=req.away_team,
                    match_date=date.fromisoformat(req.match_date),
                    venue=req.venue,
                )
                session.add(row)
                session.commit()
        rec = {
            "match_id": mid,
            "org_id": user.org_id,
            **req.model_dump(),
            "created_at": datetime.now(timezone.utc).isoformat(),
        }
        matches[mid] = rec
        return rec

    @app.get("/api/v1/processing-jobs")
    def list_jobs(user: AuthUser = Depends(require_auth)) -> list[JobResponse]:
        return [
            JobResponse(**j.__dict__)
            for jid, j in jobs.items()
            if user.role == Role.ADMIN or job_orgs.get(jid) == user.org_id
        ]

    @app.get("/api/v1/admin/users")
    def list_users(user: AuthUser = Depends(require_auth)) -> list[dict[str, str]]:
        if user.role != Role.ADMIN:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Admin role required")
        return [
            {"user_id": u["user_id"], "email": u["email"], "org_id": u["org_id"], "role": u["role"].value}
            for u in users.values()
        ]

    @app.get("/api/v1/players")
    def list_players(user: AuthUser = Depends(require_auth)) -> list[dict[str, Any]]:
        if db_engine is None:
            return []
        with Session(db_engine) as session:
            q = select(PlayerORM) if user.role == Role.ADMIN else select(PlayerORM).where(PlayerORM.org_id == user.org_id)
            return [
                {"player_id": r.player_id, "name": r.name, "team_name": r.team_name, "position": r.position}
                for r in session.scalars(q).all()
            ]

    @app.get("/api/v1/players/{player_id}/participations")
    def list_player_participations(player_id: str, user: AuthUser = Depends(require_auth)) -> list[dict[str, Any]]:
        if db_engine is None:
            return []
        with Session(db_engine) as session:
            q = select(PlayerMatchParticipationORM).where(PlayerMatchParticipationORM.player_id == player_id)
            if user.role != Role.ADMIN:
                q = q.where(PlayerMatchParticipationORM.org_id == user.org_id)
            return [
                {
                    "match_id": r.match_id,
                    "team_name": r.team_name,
                    "started": r.started,
                    "minutes_played": r.minutes_played,
                    "position": r.position,
                    "shirt_number": r.shirt_number,
                }
                for r in session.scalars(q).all()
            ]

    @app.get("/api/v1/players/{player_id}/events")
    def list_player_events(player_id: str, user: AuthUser = Depends(require_auth)) -> list[dict[str, Any]]:
        if db_engine is None:
            return []
        with Session(db_engine) as session:
            q = select(MatchEventORM).where(MatchEventORM.player_id == player_id)
            if user.role != Role.ADMIN:
                q = q.where(MatchEventORM.org_id == user.org_id)
            return [
                {
                    "event_id": r.event_id,
                    "match_id": r.match_id,
                    "event_type": r.event_type,
                    "timestamp_sec": r.timestamp_sec,
                    "provenance": r.provenance,
                }
                for r in session.scalars(q).all()
            ]

    @app.get("/api/v1/matches/{match_id}/tactical")
    def get_tactical_analysis(match_id: str, user: AuthUser = Depends(require_auth)) -> dict[str, Any]:
        raise HTTPException(
            status_code=status.HTTP_501_NOT_IMPLEMENTED,
            detail=f"Tactical analysis for {match_id} requires calibrated pitch homography and validated team tracking.",
        )

    @app.get("/api/v1/reports")
    def list_reports(user: AuthUser = Depends(require_auth)) -> list[dict[str, Any]]:
        if db_engine is None:
            return []
        with Session(db_engine) as session:
            q = select(ReportORM) if user.role == Role.ADMIN else select(ReportORM).where(ReportORM.org_id == user.org_id)
            return [
                {"report_id": r.report_id, "match_id": r.match_id, "report_type": r.report_type, "status": r.status}
                for r in session.scalars(q).all()
            ]

    @app.post("/api/v1/reports", status_code=status.HTTP_202_ACCEPTED)
    def create_report(payload: dict[str, str], user: AuthUser = Depends(require_writer)) -> dict[str, Any]:
        rid = f"rep_{uuid.uuid4().hex[:12]}"
        match_id = payload.get("match_id", "")
        report_type = payload.get("report_type", "match_analysis")
        if db_engine is not None:
            with Session(db_engine) as session:
                session.add(
                    ReportORM(
                        report_id=rid,
                        org_id=user.org_id,
                        match_id=match_id,
                        report_type=report_type,
                        status="QUEUED",
                        created_at=datetime.now(timezone.utc),
                    )
                )
                session.commit()
        return {"report_id": rid, "match_id": match_id, "report_type": report_type, "status": "QUEUED"}

    @app.post("/api/v1/assistant/query")
    def assistant_query(payload: dict[str, str], user: AuthUser = Depends(require_auth)) -> dict[str, Any]:
        question = payload.get("query", "").strip()
        if not question:
            raise HTTPException(status_code=400, detail="Query cannot be empty")
        match_count = 0
        if db_engine is not None:
            with Session(db_engine) as session:
                match_count = len(session.scalars(select(MatchORM)).all())
        return {
            "query": question,
            "provenance": "MEASURED",
            "status": "insufficient_data" if match_count == 0 else "grounded",
            "answer": f"Verified {match_count} match record(s) in PostgreSQL. Detailed player/tactical analytics are not yet available.",
            "sources": ["postgresql:matches"],
        }

    @app.post("/api/v1/videos/upload", status_code=status.HTTP_201_CREATED)
    async def upload_video(
        file: UploadFile = File(...),
        user: AuthUser = Depends(require_writer),
    ) -> dict[str, Any]:
        import hashlib

        max_bytes = int(os.getenv("PHASELAB_MAX_UPLOAD_BYTES", str(500 * 1024 * 1024)))
        safe_name = Path(file.filename or "upload.mp4").name
        vid = f"vid_{uuid.uuid4().hex[:12]}"
        upload_dir = Path("datasets/raw").resolve()
        upload_dir.mkdir(parents=True, exist_ok=True)
        dest = (upload_dir / f"{vid}_{safe_name}").resolve()
        if not dest.is_relative_to(upload_dir):
            raise HTTPException(status_code=400, detail="Invalid filename")

        hasher = hashlib.sha256()
        total_bytes = 0
        header_buf = bytearray()
        try:
            with dest.open("wb") as out:
                while chunk := await file.read(65536):
                    total_bytes += len(chunk)
                    if total_bytes > max_bytes:
                        raise HTTPException(status_code=413, detail="File exceeds maximum upload size")
                    if len(header_buf) < 16:
                        header_buf.extend(chunk[: 16 - len(header_buf)])
                    hasher.update(chunk)
                    out.write(chunk)
            if total_bytes == 0:
                raise HTTPException(status_code=400, detail="Empty file")
            sig = bytes(header_buf)
            valid_sig = (
                sig[4:8] == b"ftyp"
                or sig.startswith(b"\x1a\x45\xdf\xa3")
                or sig.startswith(b"RIFF")
            )
            if not valid_sig:
                raise HTTPException(status_code=415, detail="Unsupported or invalid video container signature")
        except HTTPException:
            dest.unlink(missing_ok=True)
            raise
        except Exception as exc:
            dest.unlink(missing_ok=True)
            raise HTTPException(status_code=500, detail="Upload failed") from exc

        sha256 = hasher.hexdigest()
        if db_engine is not None:
            from sqlalchemy.exc import IntegrityError

            try:
                with Session(db_engine) as session:
                    session.add(
                        IngestedVideoORM(
                            video_id=vid,
                            original_filename=safe_name,
                            container=dest.suffix.lstrip(".") or "mp4",
                            file_size_bytes=total_bytes,
                            sha256=sha256,
                            ingested_at=datetime.now(timezone.utc),
                            validation_status="UPLOADED",
                            storage_path=str(dest),
                        )
                    )
                    session.commit()
            except IntegrityError as exc:
                dest.unlink(missing_ok=True)
                raise HTTPException(status_code=409, detail="Duplicate video (sha256 already exists)") from exc
        return {"video_id": vid, "filename": safe_name, "file_size_bytes": total_bytes, "sha256": sha256}

    @app.post("/api/v1/videos", status_code=status.HTTP_201_CREATED)
    def register_video(req: VideoRegisterRequest, user: AuthUser = Depends(require_writer)) -> dict[str, Any]:
        vid = req.video_id or f"vid_{uuid.uuid4().hex[:12]}"
        record = {
            "video_id": vid,
            "org_id": user.org_id,
            **req.model_dump(exclude={"video_id"}),
            "created_at": datetime.now(timezone.utc).isoformat(),
        }
        videos[vid] = record
        return record

    @app.get("/api/v1/videos/{video_id}")
    def get_video(video_id: str, user: AuthUser = Depends(require_auth)) -> dict[str, Any]:
        if video_id not in videos:
            raise HTTPException(status_code=404, detail="Video not found")
        if videos[video_id]["org_id"] != user.org_id and user.role != Role.ADMIN:
            audit.record("idor_denied", user.user_id, user.org_id, f"Cross-tenant video access: {video_id}")
            raise HTTPException(status_code=403, detail="Cross-tenant access denied")
        return videos[video_id]

    @app.post("/api/v1/processing-jobs", response_model=JobResponse, status_code=status.HTTP_202_ACCEPTED)
    def submit_job(req: JobCreateRequest, user: AuthUser = Depends(require_writer)) -> JobResponse:
        if req.video_id not in videos:
            raise HTTPException(status_code=404, detail="Source video not found")
        if videos[req.video_id]["org_id"] != user.org_id and user.role != Role.ADMIN:
            raise HTTPException(status_code=403, detail="Cross-tenant video access denied")
        if req.idempotency_key and req.idempotency_key in idempotency_index:
            existing = jobs[idempotency_index[req.idempotency_key]]
            return JobResponse(**existing.__dict__)
        if db_engine is not None and req.idempotency_key:
            with Session(db_engine) as session:
                existing_row = session.scalars(
                    select(ProcessingJobORM).where(
                        ProcessingJobORM.org_id == user.org_id,
                        ProcessingJobORM.idempotency_key == req.idempotency_key,
                    )
                ).first()
                if existing_row is not None:
                    return JobResponse(
                        job_id=existing_row.job_id,
                        video_id=existing_row.video_id,
                        state=JobState(existing_row.state),
                        progress_pct=existing_row.progress_pct,
                        attempts=existing_row.attempts,
                        error_message=existing_row.error_message,
                    )
        jid = f"job_{uuid.uuid4().hex[:12]}"
        rec = JobRecord(job_id=jid, video_id=req.video_id, idempotency_key=req.idempotency_key)
        jobs[jid] = rec
        job_orgs[jid] = user.org_id
        outbox_id = f"out_{uuid.uuid4().hex[:12]}"
        if db_engine is not None:
            from sqlalchemy.exc import IntegrityError

            try:
                with Session(db_engine) as session:
                    now = datetime.now(timezone.utc)
                    session.add(
                        ProcessingJobORM(
                            job_id=jid,
                            org_id=user.org_id,
                            video_id=req.video_id,
                            idempotency_key=req.idempotency_key,
                            state=rec.state.value,
                            progress_pct=rec.progress_pct,
                            attempts=rec.attempts,
                            max_attempts=rec.max_attempts,
                            cancel_requested=rec.cancel_requested,
                            created_at=now,
                            updated_at=now,
                        )
                    )
                    session.add(
                        OutboxEventORM(
                            event_id=outbox_id,
                            job_id=jid,
                            status="PENDING",
                            attempts=0,
                            created_at=now,
                        )
                    )
                    session.commit()
            except IntegrityError:
                with Session(db_engine) as session:
                    existing_row = session.scalars(
                        select(ProcessingJobORM).where(
                            ProcessingJobORM.org_id == user.org_id,
                            ProcessingJobORM.idempotency_key == req.idempotency_key,
                        )
                    ).first()
                    if existing_row is not None:
                        return JobResponse(
                            job_id=existing_row.job_id,
                            video_id=existing_row.video_id,
                            state=JobState(existing_row.state),
                            progress_pct=existing_row.progress_pct,
                            attempts=existing_row.attempts,
                            error_message=existing_row.error_message,
                        )
                raise
        if req.idempotency_key:
            idempotency_index[req.idempotency_key] = jid
        queue.enqueue(jid)
        if db_engine is not None:
            with Session(db_engine) as session:
                ev = session.get(OutboxEventORM, outbox_id)
                if ev is not None:
                    ev.status = "PUBLISHED"
                    ev.attempts += 1
                    ev.published_at = datetime.now(timezone.utc)
                    session.commit()
        return JobResponse(**rec.__dict__)

    def _check_job_access(job_id: str, user: AuthUser) -> JobRecord:
        if job_id not in jobs:
            raise HTTPException(status_code=404, detail="Job not found")
        if job_orgs.get(job_id) != user.org_id and user.role != Role.ADMIN:
            audit.record("idor_denied", user.user_id, user.org_id, f"Cross-tenant job access: {job_id}")
            raise HTTPException(status_code=403, detail="Cross-tenant access denied")
        return jobs[job_id]

    @app.get("/api/v1/processing-jobs/{job_id}", response_model=JobResponse)
    def get_job(job_id: str, user: AuthUser = Depends(require_auth)) -> JobResponse:
        return JobResponse(**_check_job_access(job_id, user).__dict__)

    @app.get("/api/v1/processing-jobs/{job_id}/progress")
    def get_job_progress(job_id: str, user: AuthUser = Depends(require_auth)) -> dict[str, Any]:
        j = _check_job_access(job_id, user)
        return {"job_id": j.job_id, "state": j.state.value, "progress_pct": j.progress_pct}

    @app.post("/api/v1/processing-jobs/{job_id}/cancel", response_model=JobResponse)
    def cancel_job(job_id: str, user: AuthUser = Depends(require_writer)) -> JobResponse:
        j = _check_job_access(job_id, user)
        j.cancel_requested = True
        if j.state == JobState.QUEUED:
            j.state = JobState.CANCELLED
        return JobResponse(**j.__dict__)

    @app.get("/api/v1/processing-jobs/{job_id}/artifacts")
    def list_job_artifacts(job_id: str, user: AuthUser = Depends(require_auth)) -> list[ArtifactMetadataContract]:
        j = _check_job_access(job_id, user)
        return [artifacts[aid] for aid in j.artifact_ids if aid in artifacts]

    @app.get("/api/v1/artifacts/{artifact_id}")
    def get_artifact(artifact_id: str, user: AuthUser = Depends(require_auth)) -> ArtifactMetadataContract:
        if artifact_id not in artifacts:
            raise HTTPException(status_code=404, detail="Artifact not found")
        owner_org = artifact_orgs.get(artifact_id)
        if owner_org is not None and owner_org != user.org_id and user.role != Role.ADMIN:
            raise HTTPException(status_code=403, detail="Cross-tenant access denied")
        return artifacts[artifact_id]

    @app.get("/api/v1/artifacts/{artifact_id}/download")
    def download_artifact(artifact_id: str, user: AuthUser = Depends(require_auth)) -> FileResponse:
        if artifact_id not in artifacts:
            raise HTTPException(status_code=404, detail="Artifact not found")
        owner_org = artifact_orgs.get(artifact_id)
        if owner_org is not None and owner_org != user.org_id and user.role != Role.ADMIN:
            raise HTTPException(status_code=403, detail="Cross-tenant access denied")
        art = artifacts[artifact_id]
        p = Path(art.storage_uri)
        if not p.exists():
            raise HTTPException(status_code=404, detail="Artifact file missing")
        return FileResponse(path=str(p), filename=p.name)

    return app
