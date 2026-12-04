# PHASELAB Development Standards

## 1. Git Workflow & Conventions
- **Branch Naming**: `feat/<scope>-<short-desc>`, `fix/<scope>-<short-desc>`, `docs/<short-desc>`, `chore/<short-desc>`.
- **Commit Format** (Conventional Commits): `<type>(<scope>): <summary>`
  - Examples: `feat(tracking): add player tracking module`, `fix(config): reject invalid port`, `docs(setup): update windows guide`.
- **Safety**: Never commit `.env`, credentials, API keys, raw video footage, model weights, or build artifacts. No force-push or destructive history rewrites without explicit approval.

## 2. `.gitignore` Policy
- **Ignored**: `.env`, `.env.*` (except `.env.example`), `.venv/`, `__pycache__/`, `*.pyc`, `rust/**/target/`, `datasets/{raw,processed,annotations}/*` (except `.gitkeep`), `models/{pretrained,checkpoints}/*` (except `.gitkeep`), `*.mp4/*.pt/*.onnx/*.safetensors`, `*.log`, `.coverage`.
- **Tracked**: `.env.example`, source code, `configs/*.yaml`, `python/pyproject.toml`, `rust/phaselab_core/Cargo.toml`, `rust/phaselab_core/Cargo.lock`, `docs/`, and small synthetic test fixtures.

## 3. Python Dependency Management
- **Manifest**: [python/pyproject.toml](../python/pyproject.toml) (`requires-python = ">=3.11,<3.12"`).
- **Runtime vs Dev**: Runtime dependencies in `[project.dependencies]`; test/dev tools in `[project.optional-dependencies].dev`.
- **Install**:
  ```powershell
  .\.venv\Scripts\Activate.ps1
  python -m pip install -e ./python[dev]
  python -m pip check
  ```

## 4. Rust Dependency Management
- **Manifest & Lock**: [rust/phaselab_core/Cargo.toml](../rust/phaselab_core/Cargo.toml) and `rust/phaselab_core/Cargo.lock` (committed for reproducible builds).
- **Verification**:
  ```powershell
  cd rust\phaselab_core
  cargo check --locked
  cargo test --locked
  ```
- **PyO3 + Maturin**:
  ```powershell
  maturin develop --manifest-path rust/phaselab_core/Cargo.toml --features extension-module
  ```

## 5. Dataset & Model-Weight Handling
- Never commit raw footage or model weights to Git.
- Record all external datasets and pretrained weights in [DATASET_LICENSES.md](DATASET_LICENSES.md) before integration.
