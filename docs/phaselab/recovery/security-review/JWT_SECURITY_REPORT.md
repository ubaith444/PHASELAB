# JWT Security Report
- `create_access_token()` embeds `sub`, `org_id`, `role`, `jti`, `iss`, `aud`, `typ`, `iat`, `exp`.
- `decode_access_token()` enforces `alg == "HS256"`, `exp`, and `jti` revocation.
- **Finding (`MEDIUM`):** `iss` and `aud` are embedded on encode but not yet asserted in `decode_access_token()`.
