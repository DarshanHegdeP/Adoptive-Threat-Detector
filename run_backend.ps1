# run_backend.ps1
# Activates the project venv and starts the FastAPI backend.
# Run from the "Threat Detector" folder:  .\run_backend.ps1

$VenvActivate = ".\venv\Scripts\Activate.ps1"

if (-not (Test-Path $VenvActivate)) {
    Write-Host "ERROR: venv not found. Run .\setup_venv.ps1 first." -ForegroundColor Red
    exit 1
}

Write-Host "==> Activating project venv ..." -ForegroundColor Cyan
& $VenvActivate

Write-Host "==> Starting FastAPI backend on http://localhost:8000 ..." -ForegroundColor Cyan
Write-Host "    (Press Ctrl+C to stop)" -ForegroundColor DarkGray
Write-Host ""

Set-Location .\backend
uvicorn main:app --reload --port 8000

# .\venv\Scripts\Activate.ps1
