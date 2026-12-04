# CI Diagnostic Report

- **File Inspected:** `.github/workflows/ci.yml` (26 lines)
- **Runner:** `ubuntu-latest`
- **Action References:** `actions/checkout@v4`, `actions/setup-python@v5`, `dtolnay/rust-toolchain@stable`
- **Root Cause:** The action references and YAML syntax in `.github/workflows/ci.yml` are valid. Resolution failures for `actions/checkout@v4`, `actions/setup-python@v5`, and `dtolnay/rust-toolchain@stable` indicate either an offline/air-gapped runner, local IDE/linter without GitHub API access, or a GitHub organization/enterprise action allowlist policy.
