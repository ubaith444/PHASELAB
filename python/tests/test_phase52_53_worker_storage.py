"""Phase 5.2-5.3 tests: worker dead-letter queue, locking, heartbeat, and retries."""

from phaselab.delivery.worker import InMemoryJobQueue, JobRecord, JobState, ProcessingWorker


def test_worker_retries_and_dead_letter_queue() -> None:
    q = InMemoryJobQueue()
    jobs = {"j_fail": JobRecord(job_id="j_fail", video_id="v1", idempotency_key=None, max_attempts=2)}
    q.enqueue("j_fail")
    worker = ProcessingWorker(jobs, q)

    def _always_fail(job, stage) -> None:
        raise RuntimeError("simulated crash")

    # Attempt 1 -> re-queued
    worker.process_next(_always_fail)
    assert jobs["j_fail"].state == JobState.QUEUED
    assert jobs["j_fail"].attempts == 1
    assert len(q) == 1

    # Attempt 2 -> FAILED + dead-letter queue
    worker.process_next(_always_fail)
    assert jobs["j_fail"].state == JobState.FAILED
    assert "j_fail" in worker.dead_letter_queue
    assert len(worker.active_locks) == 0
