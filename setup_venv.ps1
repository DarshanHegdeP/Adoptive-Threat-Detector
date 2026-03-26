# setup_venv.ps1
# Creates a dedicated Python virtual environment for ThreatSight and installs dependencies.
# Run ONCE from the "Threat Detector" folder:  .\setup_venv.ps1

$VenvDir = ".\venv"

Write-Host "==> Creating virtual environment at $VenvDir ..." -ForegroundColor Cyan
python -m venv $VenvDir

if (-not $?) {
    Write-Host "ERROR: 'python' not found. Make sure Python 3.10+ is on your PATH." -ForegroundColor Red
    exit 1
}

Write-Host "==> Upgrading pip inside venv ..." -ForegroundColor Cyan
& "$VenvDir\Scripts\python.exe" -m pip install --upgrade pip

Write-Host "==> Installing backend dependencies ..." -ForegroundColor Cyan
& "$VenvDir\Scripts\pip.exe" install -r .\backend\requirements.txt

Write-Host ""
Write-Host "✅  Setup complete!" -ForegroundColor Green
Write-Host "   To start the backend, run:  .\run_backend.ps1" -ForegroundColor Yellow
