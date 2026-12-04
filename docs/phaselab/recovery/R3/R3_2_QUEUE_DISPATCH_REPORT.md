# R3.2 Queue Dispatch Report
- **Exactly-once job creation:** Enforced by PostgreSQL `UNIQUE` constraint + `IntegrityError` handler.
- **At-least-once queue delivery:** `queue.enqueue(jid)` runs only for the winning `INSERT`.
