# run_frontend.ps1
# Starts the React/Vite frontend dev server.
# Run from the "Threat Detector" folder:  .\run_frontend.ps1

$FrontendDir = ".\frontend"

if (-not (Test-Path "$FrontendDir\node_modules")) {
    Write-Host "==> node_modules not found. Running npm install ..." -ForegroundColor Cyan
    Set-Location $FrontendDir
    npm install
    Set-Location ..
}

Write-Host "==> Starting Vite dev server on http://localhost:5173 ..." -ForegroundColor Cyan
Write-Host "    (Press Ctrl+C to stop)" -ForegroundColor DarkGray
Write-Host ""

Set-Location $FrontendDir
npm run dev
