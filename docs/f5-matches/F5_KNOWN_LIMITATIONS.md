# F5 Known Limitations

1. **[P0] Missing Match CRUD Router:** `delivery/api.py` has no `/api/v1/matches` endpoints.
2. **[P1] Missing Multipart Video Upload:** `POST /api/v1/videos` only accepts JSON metadata (`VideoRegisterRequest`).
3. **[P1] Missing Dataset Management Endpoints:** No `/api/v1/datasets` or match-dataset association endpoints exist.
