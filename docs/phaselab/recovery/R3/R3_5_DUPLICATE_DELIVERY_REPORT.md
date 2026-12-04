# R3.5 Duplicate Delivery Report
- Delivery semantics: **at-least-once** via `RedisJobQueue` + `OutboxEventORM` (`with_for_update(skip_locked=True)`).
- Worker execution is guarded by `active_locks` per process.
