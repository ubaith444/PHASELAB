# R3.4 Outbox Reliability Report
- `submit_job` persists `ProcessingJobORM` and `OutboxEventORM(status='PENDING')` in one PostgreSQL transaction, then marks `PUBLISHED` after `queue.enqueue()`.
- `dispatch_pending_outbox()` uses `with_for_update(skip_locked=True)` to safely recover `PENDING` events.
