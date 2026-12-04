# F4 Dashboard API Mapping

| Dashboard Component | API Endpoint | HTTP Method | Response Fields | Refresh Strategy | Required Permission | Availability |
|---|---|---|---|---|---|---|
| **System Health (`/health`)** | `/health` | `GET` | `status` | On mount + manual Refresh | Public | **AVAILABLE** |
| **System Health (`/ready`)** | `/ready` | `GET` | `status`, `queue_depth` | On mount + manual Refresh | Public | **AVAILABLE** |
| **Platform Overview** | `/api/v1/dashboard/summary` *(proposed)* | `GET` | — | — | Authenticated | **BLOCKED (Missing)** |
| **Match Intelligence** | `/api/v1/matches` *(proposed)* | `GET` | — | — | Authenticated | **BLOCKED (Missing)** |
| **Video Processing Monitor** | `/api/v1/processing-jobs` *(proposed)* | `GET` | — | — | Authenticated | **BLOCKED (Missing)** |
| **Team & Player Intelligence** | `/api/v1/teams`, `/api/v1/players` *(proposed)* | `GET` | — | — | Authenticated | **BLOCKED (Missing)** |
| **Analytical Insights** | `/api/v1/analytics` *(proposed)* | `GET` | — | — | Authenticated | **BLOCKED (Missing)** |
