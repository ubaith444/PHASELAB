# PHASELAB — Phase 0.5 Initial Testing & Environment Verification Report

## 1. Environment & OS Information
- **OS**: Microsoft Windows 11 Home (`10.0.26300`, 64-bit)
- **PowerShell**: `5.1.26100.9818`
- **Python**: `3.11.9` (`D:\PHASELAB\.venv\Scripts\python.exe`)
- **Rust**: `rustc 1.100.0`, `cargo 1.100.0`
- **Docker**: `docker` CLI available; `phaselab-postgres` (`postgres:16-alpine`, PostgreSQL `16.16`) running

## 2. Python & Dependency Versions
- `torch`: `2.15.0+cpu`
- `numpy`: `2.4.6`
- `opencv-python-headless`: `5.1.0.95`
- `maturin`: `1.16.0`
- `psycopg` / `psycopg-binary`: `3.3.9`
- `pydantic`: `2.14.4`, `pydantic-settings`: `2.16.3`, `PyYAML`: `6.0.4`, `python-dotenv`: `1.2.4`, `pytest`: `9.2.0`

## 3. Verification Results

| Test ID | Component | Verification Performed | Expected Result | Actual Result | Status | Evidence / Summary |
|---|---|---|---|---|---|---|
| `P05-01` | Python 3.11 | `.venv`, imports, NumPy array sum | `3.11.9`, NumPy sum `6` | `3.11.9`, `numpy 2.4.6` sum `6` | **PASS** | `verify_env.py` + inline check |
| `P05-02` | PyTorch CPU | Import, `cpu` device, matmul | `torch.device('cpu')`, sum `8.0` | `2.15.0+cpu`, `8.0` | **PASS** | `(torch.ones(2,2) @ torch.ones(2,2)).sum().item() == 8.0` |
| `P05-03` | OpenCV | Synthetic image, resize, BGR2GRAY, write/read | `32x32` grayscale roundtrip | `OpenCV image ops: PASS` | **PASS** | `cv2 5.1.0` |
| `P05-04` | FFmpeg / FFprobe | `where.exe ffmpeg`, `ffprobe` | Binaries on `PATH`, synthetic video gen/decode | `Could not find files` | **BLOCKED** | `ffmpeg` & `ffprobe` not installed on `PATH` |
| `P05-05` | Rust | `cargo check`, `cargo test` | Compiles, 4 unit tests pass | 4 passed, 0 failed | **PASS** | `rust/phaselab_core` |
| `P05-06` | PyO3 + Maturin | `maturin develop`, Python import & call | `phaselab_core.core_version() == '0.1.0'` | `'0.1.0'` | **PASS** | `maturin 1.16.0`, `pyo3 0.22.6` |
| `P05-07` | PostgreSQL 16 | Connect, `CREATE TEMP TABLE`, `INSERT`, `SELECT`, `SAVEPOINT`/`ROLLBACK`, `DELETE` | All CRUD + rollback pass | `PostgreSQL 16.16` pass | **PASS** | `docker compose up -d postgres --wait` |
| `P05-08` | Config Validation | `load_config()` + `test_config.py` (12 tests) | Valid load, invalid rejected, secrets masked | 12 passed | **PASS** | `pytest python/tests` |
| `P05-09` | Git Hygiene | `git check-ignore -v` on `.venv`, `.env`, `*.mp4`, `*.pt`, `target/` | All ignored | All matched `.gitignore` | **PASS** | Verified in Phase 0.2 |
| `P05-10` | Automated Suite | `pytest python/tests` + `cargo test` | All unit tests pass | 13 pytest + 4 cargo pass | **PASS** | No skipped tests |

## 4. Failures, Fixes & Remaining Blockers
- **Fix**: Installed `torch` (CPU), `numpy`, `opencv-python-headless`, `maturin`, `psycopg[binary]` into `.venv`, built `phaselab_core` with `maturin develop --features extension-module`, and started `postgres` via Docker Compose.
- **Remaining Blocker (`P05-04`)**: `ffmpeg` and `ffprobe` are not installed on `PATH`.
  - **Remediation**: Install FFmpeg (e.g., `winget install --id Gyan.FFmpeg`) and restart the shell so `ffmpeg` and `ffprobe` are on `PATH`, then re-run FFmpeg verification.
