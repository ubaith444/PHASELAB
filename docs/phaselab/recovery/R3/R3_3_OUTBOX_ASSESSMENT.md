# R3.3 Outbox Assessment
- **Finding:** `submit_job` commits to PostgreSQL before calling `queue.enqueue(jid)`. If Redis is down between commit and enqueue, the job is stranded in `QUEUED`.
- **Smallest Compatible Proposal:** A background reconciler (or `outbox_events` table) that polls `processing_jobs WHERE state = 'QUEUED'` older than N seconds and re-enqueues to Redis.
