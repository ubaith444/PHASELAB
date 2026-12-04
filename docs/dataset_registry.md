# PHASELAB Dataset Registry (M3)

## Overview
`phaselab.datasets` provides versioned dataset manifests (`DatasetManifest`) and scalable JSONL registry records (`DatasetEntryRecord`) with SHA-256 integrity checks, licensing enforcement, and SemVer version protection.

## PowerShell CLI Examples

### 1. Register a new dataset manifest
```powershell
d:\PHASELAB\.venv\Scripts\python.exe -m phaselab.datasets.cli register `
  --dataset-id phaselab_player_det `
  --version 1.0.0 `
  --output d:\PHASELAB\datasets\processed\phaselab_player_det_v1.0.0.json `
  --description "Player detection dataset" `
  --changelog "Initial v1.0.0 release"
```

### 2. Validate a manifest (and verify SHA-256 checksums on disk)
```powershell
d:\PHASELAB\.venv\Scripts\python.exe -m phaselab.datasets.cli validate `
  --manifest d:\PHASELAB\datasets\processed\phaselab_player_det_v1.0.0.json `
  --root-dir d:\PHASELAB\datasets\raw
```

### 3. List manifests in a directory
```powershell
d:\PHASELAB\.venv\Scripts\python.exe -m phaselab.datasets.cli list --dir d:\PHASELAB\datasets\processed
```

### 4. Inspect a manifest
```powershell
d:\PHASELAB\.venv\Scripts\python.exe -m phaselab.datasets.cli inspect `
  --manifest d:\PHASELAB\datasets\processed\phaselab_player_det_v1.0.0.json
```
