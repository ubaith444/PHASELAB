# R3.4 Concurrency Report

- `ProcessingWorker` uses `active_locks` per process; multi-worker distributed locking via Redis `SET NX` is recommended for multi-container scaling.
