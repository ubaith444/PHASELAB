# F6 API Integration Report

| Capability | Endpoint | Status |
|---|---|---|
| Job Details | `GET /api/v1/processing-jobs/{job_id}` | **Integrated** in `ApiClient.getProcessingJob()` |
| Job Progress | `GET /api/v1/processing-jobs/{job_id}/progress` | **Integrated** in `ApiClient.getJobProgress()` |
| Cancel Job | `POST /api/v1/processing-jobs/{job_id}/cancel` | **Integrated** in `ApiClient.cancelProcessingJob()` |
| Job Artifacts | `GET /api/v1/processing-jobs/{job_id}/artifacts` | **Integrated** in `ApiClient.listJobArtifacts()` |
| Job List | `GET /api/v1/processing-jobs` | **BLOCKED (Missing in FastAPI)** |
| Multipart Upload | `POST /api/v1/videos/upload` | **BLOCKED (Missing in FastAPI)** |
