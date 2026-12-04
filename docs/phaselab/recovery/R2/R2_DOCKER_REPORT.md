# R2 Docker Report

- **Docker Desktop Process:** Not running (`Get-Process "Docker Desktop"` returned empty).
- **Docker Engine Pipe:** `npipe:////./pipe/dockerDesktopLinuxEngine` not found.
- **Action Required:** Start Docker Desktop on Windows, then run `docker compose up -d postgres redis`.
