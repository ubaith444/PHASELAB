# R3.4 Failure Injection Report
- Simulated `PENDING` outbox event recovery: `dispatch_pending_outbox(eng, rq)` published to Redis and updated `OutboxEventORM.status` to `PUBLISHED` (`dispatched: 1`, `outbox_status: PUBLISHED`).
