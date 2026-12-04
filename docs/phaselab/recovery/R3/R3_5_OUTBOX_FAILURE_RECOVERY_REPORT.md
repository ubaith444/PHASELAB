# R3.5 Outbox Failure Recovery Report
- Simulated Redis failure (`DownQueue.enqueue` raising `RuntimeError('redis down')`): `OutboxEventORM.status` remained `PENDING` in PostgreSQL.
- On recovery with `RedisJobQueue`: `dispatch_pending_outbox()` published the event and updated `status` to `PUBLISHED` (`recovered_status: PUBLISHED dispatched: 1`, Exit 0).
