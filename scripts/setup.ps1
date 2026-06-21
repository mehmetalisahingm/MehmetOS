[CmdletBinding()]
param([string]$PythonVersion = "3.12")

$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
$Backend = Join-Path $Root "backend"
$Frontend = Join-Path $Root "frontend"

Push-Location $Backend
try {
    if (-not (Test-Path ".venv\Scripts\python.exe")) {
        & py "-$PythonVersion" -m venv .venv
    }
    & ".venv\Scripts\python.exe" -m pip install --upgrade pip
    & ".venv\Scripts\python.exe" -m pip install -r requirements.txt
    if (-not (Test-Path ".env")) {
        $content = Get-Content ".env.example" -Raw
        $bytes = [byte[]]::new(48)
        $generator = [Security.Cryptography.RandomNumberGenerator]::Create()
        try { $generator.GetBytes($bytes) }
        finally { $generator.Dispose() }
        $secret = [Convert]::ToBase64String($bytes)
        $content = $content.Replace("JWT_SECRET=change-me", "JWT_SECRET=$secret")
        [IO.File]::WriteAllText((Join-Path $Backend ".env"), $content)
        Write-Host "Created backend/.env with a generated JWT secret."
    }
}
finally { Pop-Location }

Push-Location $Frontend
try { npm install }
finally { Pop-Location }

Write-Host "Setup complete. Run scripts/dev_backend.ps1 and scripts/dev_frontend.ps1 in separate terminals."
