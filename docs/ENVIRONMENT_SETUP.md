# PHASELAB — Windows 11 Development Environment Setup (Phase 0.1)

## 1. Windows 11 Prerequisites
- **OS**: Windows 11 (64-bit)
- **Shell**: PowerShell 5.1+
- **Git**: Git for Windows (`git --version`)
- **Python**: Python **3.11.x** (64-bit) accessible via the Windows Python Launcher (`py -3.11`)

## 2. Python 3.11 Installation
Verify whether Python 3.11 is already installed:

```powershell
py --list
py -3.11 --version
```

If Python 3.11 is not installed, install the official 64-bit distribution without removing other Python versions:

```powershell
winget install --id Python.Python.3.11 --exact --accept-package-agreements --accept-source-agreements
```

Verify the installation:

```powershell
py -3.11 --version
py -3.11 -c "import sys; print(sys.executable)"
py -3.11 -c "import platform; print(platform.architecture())"
```

## 3. Virtual Environment Creation & Activation
From the `PHASELAB` project root:

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
```

Verify the active environment:

```powershell
python --version
python -c "import sys; print(sys.executable)"
python -m pip --version
```

Expected:
- `Python 3.11.x`
- `sys.executable` points to `...\PHASELAB\.venv\Scripts\python.exe`
- `pip` points to `...\PHASELAB\.venv\Lib\site-packages\pip`

## 4. pip Configuration
Upgrade `pip` inside `.venv`:

```powershell
python -m pip install --upgrade pip
python -m pip --version
python -m pip list
```

## 5. Verification
Run the standard library check and the verification script:

```powershell
python -c "import os, sys, pathlib, json, logging, sqlite3, unittest; print('Standard library verification: PASS')"
python scripts\verify_env.py
```

## 6. Common PowerShell Errors & Troubleshooting

| Issue | Cause | Resolution |
|---|---|---|
| `Activate.ps1 cannot be loaded because running scripts is disabled` | PowerShell execution policy (`Restricted`) | Use a session-scoped bypass: `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass` then `.\.venv\Scripts\Activate.ps1`, or invoke `.\.venv\Scripts\python.exe` directly. |
| `py -3.11` not found after `winget install` | Current shell `PATH` or launcher cache not refreshed | Open a new PowerShell session and re-run `py --list`. |
| `python` resolves to Python 3.12+ instead of 3.11 | `.venv` is not activated | Run `.\.venv\Scripts\Activate.ps1` or use `.\.venv\Scripts\python.exe`. |
