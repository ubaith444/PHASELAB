# R3.2 Security Report
- `submit_job` enforces `require_writer` (`ADMIN` / `ANALYST`) and `org_id` tenant isolation on `video_id`.
