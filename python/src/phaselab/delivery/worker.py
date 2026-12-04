"""1.8.5 Background Processing: queue abstraction, worker lifecycle, and retries."""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Callable


class JobState(str, Enum):
    QUEUED = "QUEUED"
    VALIDATING = "VALIDATING"
    PROCESSING = "PROCESSING"
    RENDERING = "RENDERING"
    EXPORTING = "EXPORTING"
    COMPLETED = "COMPLETED"
    PARTIALLY_COMPLETED = "PARTIALLY_COMPLETED"
    FAILED = "FAILED"
    CANCELLED = "CANCELLED"


@dataclass
class JobRecord:
    job_id: str
    video_id: str
    idempotency_key: str | None
    state: JobState = JobState.QUEUED
    progress_pct: float = 0.0
    attempts: int = 0
    max_attempts: int = 3
    cancel_requested: bool = False
    error_message: str | None = None
    artifact_ids: list[str] = field(default_factory=list)
    updated_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))


class InMemoryJobQueue:
    """Thread-safe/testable queue backend (Redis-compatible interface)."""

    def __init__(self) -> None:
        self._queue: deque[str] = deque()

    def enqueue(self, job_id: str) -> None:
        self._queue.append(job_id)

    def dequeue(self) -> str | None:
        return self._queue.popleft() if self._queue else None

    def __len__(self) -> int:
        return len(self._queue)


class RedisJobQueue:
    """Redis-backed persistent job queue."""

    def __init__(self, redis_url: str = "redis://localhost:6379/0", key: str = "phaselab:jobs:queue") -> None:
        import redis

        self._client = redis.Redis.from_url(redis_url, decode_responses=True)
        self._key = key

    def enqueue(self, job_id: str) -> None:
        self._client.rpush(self._key, job_id)

    def dequeue(self) -> str | None:
        val = self._client.lpop(self._key)
        return str(val) if val is not None else None

    def __len__(self) -> int:
        return int(self._client.llen(self._key))


class ProcessingWorker:
    """Executes queued jobs with locking, dead-letter queue, heartbeat, and retries."""

    def __init__(self, jobs: dict[str, JobRecord], queue: InMemoryJobQueue) -> None:
        self.jobs = jobs
        self.queue = queue
        self.dead_letter_queue: list[str] = []
        self.active_locks: set[str] = set()
        self.last_heartbeat: datetime = datetime.now(timezone.utc)

    def heartbeat(self) -> datetime:
        self.last_heartbeat = datetime.now(timezone.utc)
        return self.last_heartbeat

    def process_next(self, stage_runner: Callable[[JobRecord, JobState], None] | None = None) -> JobRecord | None:
        self.heartbeat()
        job_id = self.queue.dequeue()
        if job_id is None or job_id not in self.jobs or job_id in self.active_locks:
            return None
        job = self.jobs[job_id]
        if job.cancel_requested:
            job.state = JobState.CANCELLED
            job.updated_at = datetime.now(timezone.utc)
            return job

        self.active_locks.add(job_id)
        job.attempts += 1
        try:
            for stage, pct in [
                (JobState.VALIDATING, 20.0),
                (JobState.PROCESSING, 50.0),
                (JobState.RENDERING, 75.0),
                (JobState.EXPORTING, 90.0),
            ]:
                if job.cancel_requested:
                    job.state = JobState.CANCELLED
                    job.updated_at = datetime.now(timezone.utc)
                    return job
                job.state = stage
                job.progress_pct = pct
                job.updated_at = datetime.now(timezone.utc)
                if stage_runner is not None:
                    stage_runner(job, stage)

            job.state = JobState.COMPLETED
            job.progress_pct = 100.0
            job.updated_at = datetime.now(timezone.utc)
        except Exception as exc:
            job.error_message = str(exc)
            if job.attempts < job.max_attempts:
                job.state = JobState.QUEUED
                self.queue.enqueue(job.job_id)
            else:
                job.state = JobState.FAILED
                self.dead_letter_queue.append(job.job_id)
            job.updated_at = datetime.now(timezone.utc)
        finally:
            self.active_locks.discard(job_id)
        return job


def dispatch_pending_outbox(db_engine: object, queue: RedisJobQueue) -> int:
    """Publish PENDING outbox events to Redis and mark them PUBLISHED."""
    from sqlalchemy import select
    from sqlalchemy.orm import Session
    from phaselab.database.models import OutboxEventORM

    published = 0
    with Session(db_engine) as session:  # type: ignore[arg-type]
        pending = session.scalars(
            select(OutboxEventORM).where(OutboxEventORM.status == "PENDING").with_for_update(skip_locked=True)
        ).all()
        for ev in pending:
            queue.enqueue(ev.job_id)
            ev.status = "PUBLISHED"
            ev.attempts += 1
            ev.published_at = datetime.now(timezone.utc)
            published += 1
        session.commit()
    return published


def _persist_job_to_db(db_engine: object, job: JobRecord) -> None:
    """Upsert durable job state into PostgreSQL processing_jobs."""
    from sqlalchemy.orm import Session
    from phaselab.database.models import ProcessingJobORM

    with Session(db_engine) as session:  # type: ignore[arg-type]
        row = session.get(ProcessingJobORM, job.job_id)
        now = datetime.now(timezone.utc)
        if row is None:
            row = ProcessingJobORM(
                job_id=job.job_id,
                video_id=job.video_id,
                idempotency_key=job.idempotency_key,
                state=job.state.value,
                progress_pct=job.progress_pct,
                attempts=job.attempts,
                max_attempts=job.max_attempts,
                cancel_requested=job.cancel_requested,
                error_message=job.error_message,
                created_at=now,
                updated_at=now,
            )
            session.add(row)
        else:
            row.state = job.state.value
            row.progress_pct = job.progress_pct
            row.attempts = job.attempts
            row.error_message = job.error_message
            row.updated_at = now
        session.commit()


def run_worker_loop(
    redis_url: str | None = None,
    poll_interval: float = 0.5,
    max_iterations: int | None = None,
    db_url: str | None = None,
) -> None:
    """Run the persistent PHASELAB background worker loop."""
    import os
    import signal
    import time
    from sqlalchemy import create_engine
    from phaselab.config import get_database_url

    url = redis_url or os.getenv("PHASELAB_REDIS_URL", "redis://localhost:6379/0")
    pg_url = db_url or get_database_url()
    db_engine = None
    try:
        eng = create_engine(pg_url, pool_pre_ping=True)
        with eng.connect():
            pass
        db_engine = eng
    except Exception:
        db_engine = None

    queue = RedisJobQueue(redis_url=url)
    jobs: dict[str, JobRecord] = {}
    worker = ProcessingWorker(jobs=jobs, queue=queue)
    running = True

    def _stop(_signum: int, _frame: object) -> None:
        nonlocal running
        running = False

    signal.signal(signal.SIGINT, _stop)
    signal.signal(signal.SIGTERM, _stop)

    iterations = 0
    while running:
        if max_iterations is not None and iterations >= max_iterations:
            break
        iterations += 1
        if db_engine is not None:
            dispatch_pending_outbox(db_engine, queue)
        job_id = queue.dequeue()
        if job_id is not None:
            if job_id not in jobs:
                jobs[job_id] = JobRecord(job_id=job_id, video_id="unknown", idempotency_key=None)
            queue.enqueue(job_id)
            processed = worker.process_next()
            if processed is not None and db_engine is not None:
                _persist_job_to_db(db_engine, processed)
        else:
            time.sleep(poll_interval)


if __name__ == "__main__":
    run_worker_loop()
