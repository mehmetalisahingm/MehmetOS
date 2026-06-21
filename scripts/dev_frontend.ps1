$ErrorActionPreference = "Stop"
$Frontend = Join-Path (Split-Path -Parent $PSScriptRoot) "frontend"
Set-Location $Frontend
if (-not (Test-Path "node_modules")) { throw "Run scripts/setup.ps1 first." }
npm run dev

