# PHASELAB

Production-oriented football video intelligence and analytics platform.

## Core Objectives
- Player & ball detection, multi-object tracking, team classification, and player identity association.
- Pitch detection, calibration, 2D-to-3D player representation, spatial analysis, and offside visualization.

## Technology Stack (Verified)
- **Python**: `3.11.9` (`>=3.11,<3.12` in [python/pyproject.toml](python/pyproject.toml))
- **Configuration & Validation**: `pydantic>=2.6.0`, `pydantic-settings>=2.2.0`, `pyyaml>=6.0.1`, `python-dotenv>=1.0.1`
- **Testing**: `pytest>=8.0.0`, `cargo test`
- **Rust**: `rustc 1.100.0`, `cargo 1.100.0`, `pyo3 = "0.22"` ([rust/phaselab_core/Cargo.toml](rust/phaselab_core/Cargo.toml))
- **Infrastructure**: Docker Compose (`postgres:16-alpine`, `redis:7-alpine` in [docker-compose.yml](docker-compose.yml))
- **Planned (Not Yet Installed)**: PyTorch, OpenCV, FFmpeg, Maturin

## Repository Structure
```text
PHASELAB/
├── apps/                  # [PROPOSED] api/, web/
├── configs/               # [IMPLEMENTED] hardware.yaml, processing.yaml, development.yaml
├── database/              # [PROPOSED] migrations/, schemas/
├── datasets/              # [PROPOSED] raw/, processed/, annotations/ (git-ignored)
├── docs/                  # [IMPLEMENTED] Architecture, setup, evaluation, data, licenses, log
├── models/                # [PROPOSED] pretrained/, checkpoints/ (git-ignored)
├── python/
│   ├── src/phaselab/      # [IMPLEMENTED] config/; [STUB] core, video, vision, models, tracking, analytics, database
│   ├── tests/             # [IMPLEMENTED] test_config.py, test_imports.py
│   └── pyproject.toml
├── rust/phaselab_core/    # [IMPLEMENTED] Minimal PyO3 crate (lib, geometry, tracking, performance)
├── scripts/               # [IMPLEMENTED] verify_env.py
├── tests/                 # [PROPOSED] integration/, performance/
├── .env.example
├── .gitignore
└── docker-compose.yml
```

## Setup & Commands
1. **Environment**: Follow [docs/ENVIRONMENT_SETUP.md](docs/ENVIRONMENT_SETUP.md) to create `.venv` with Python 3.11 and install `phaselab[dev]`:
   ```powershell
   .\.venv\Scripts\Activate.ps1
   python -m pip install -e ./python[dev]
   python scripts\verify_env.py
   ```
2. **Configuration**: Copy `.env.example` to `.env` and set `PHASELAB_DATABASE_USER` / `PHASELAB_DATABASE_PASSWORD`.
   ```powershell
   python -c "from phaselab.config import load_config; print(load_config().environment)"
   ```
3. **Database (Docker)**:
   ```powershell
   docker compose up -d postgres redis
   ```
4. **Tests**:
   ```powershell
   .\.venv\Scripts\python.exe -m pytest python/tests -v
   cd rust\phaselab_core; cargo test
   ```

## Current Status & Limitations
- **Implemented**: Phase 0.1 (Windows `.venv`), Phase 0.2 (monorepo & Rust crate stub), Phase 0.3 (YAML + env config loader), Phase 0.4 (documentation).
- **Limitations**: No AI/ML, video, tracking, or database schemas implemented yet; `ffmpeg` is not installed on `PATH`.

## Roadmap
- **Phase 0.x**: Foundation, environment, configuration, documentation.
- **Phase 1+**: Video ingestion, detection, tracking, team classification, pitch calibration, 3D representation, analytics.

## Repository Structure
```text
PHASELAB/
├── apps/                  # [PROPOSED] api/, web/
├── configs/               # [IMPLEMENTED] hardware.yaml, processing.yaml, development.yaml
├── database/              # [PROPOSED] migrations/, schemas/
├── datasets/              # [PROPOSED] raw/, processed/, annotations/ (git-ignored)
├── docs/                  # [IMPLEMENTED] Architecture, setup, evaluation, data, licenses, log
├── models/                # [PROPOSED] pretrained/, checkpoints/ (git-ignored)
├── python/
│   ├── src/phaselab/      # [IMPLEMENTED] config/; [STUB] core, video, vision, models, tracking, analytics, database
│   ├── tests/             # [IMPLEMENTED] test_config.py, test_imports.py
│   └── pyproject.toml
├── rust/phaselab_core/    # [IMPLEMENTED] Minimal PyO3 crate (lib, geometry, tracking, performance)
├── scripts/               # [IMPLEMENTED] verify_env.py
├── tests/                 # [PROPOSED] integration/, performance/
├── .env.example
├── .gitignore
└── docker-compose.yml
```

## Setup & Commands
1. **Environment**: Follow [docs/ENVIRONMENT_SETUP.md](docs/ENVIRONMENT_SETUP.md) to create `.venv` with Python 3.11 and install `phaselab[dev]`:
   ```powershell
   .\.venv\Scripts\Activate.ps1
   python -m pip install -e ./python[dev]
   python scripts\verify_env.py
   ```
2. **Configuration**: Copy `.env.example` to `.env` and set `PHASELAB_DATABASE_USER` / `PHASELAB_DATABASE_PASSWORD`.
   ```powershell
   python -c "from phaselab.config import load_config; print(load_config().environment)"
   ```
3. **Database (Docker)**:
   ```powershell
   docker compose up -d postgres redis
   ```
4. **Tests**:
   ```powershell
   .\.venv\Scripts\python.exe -m pytest python/tests -v
   cd rust\phaselab_core; cargo test
   ```

## Current Status & Limitations
- **Implemented**: Phase 0.1 (Windows `.venv`), Phase 0.2 (monorepo & Rust crate stub), Phase 0.3 (YAML + env config loader), Phase 0.4 (documentation).
- **Limitations**: No AI/ML, video, tracking, or database schemas implemented yet; `ffmpeg` is not installed on `PATH`.

## Roadmap
- **Phase 0.x**: Foundation, environment, configuration, documentation.
- **Phase 1+**: Video ingestion, detection, tracking, team classification, pitch calibration, 3D representation, analytics.
