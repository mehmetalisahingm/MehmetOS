$ErrorActionPreference = "Stop"
$Backend = Join-Path (Split-Path -Parent $PSScriptRoot) "backend"
Set-Location $Backend
if (-not (Test-Path ".venv\Scripts\python.exe")) { throw "Run scripts/setup.ps1 first." }
& ".venv\Scripts\python.exe" -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000

