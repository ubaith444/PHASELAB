# R3.11 Upload Security Remediation

- `/api/v1/videos/upload` now streams in 64KB chunks, enforces `PHASELAB_MAX_UPLOAD_BYTES` (`413` on exceed), validates container magic bytes (`ftyp`, `\x1a\x45\xdf\xa3`, `RIFF`; `415` on invalid), sanitizes filenames, and unlinks partial files on failure.
- Verified: `bad_sig_415: 415`, `oversize_413: 413`, `valid_201: 201`.
