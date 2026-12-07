$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $MyInvocation.MyCommand.Path

Write-Host "Starting DrainVision AI..." -ForegroundColor Cyan

$BackendPython = Join-Path $Root "backend\.venv\Scripts\python.exe"
if (-not (Test-Path $BackendPython)) {
    Write-Error "Backend virtual environment not found at $BackendPython. Create it and run pip install -r backend/requirements.txt first."
    exit 1
}

Write-Host "1. Launching FastAPI backend on http://127.0.0.1:8000 (Swagger: http://127.0.0.1:8000/docs)" -ForegroundColor Green
$backendProc = Start-Process -FilePath $BackendPython -ArgumentList "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", "8000" -WorkingDirectory (Join-Path $Root "backend") -PassThru

Write-Host "2. Launching React + Vite frontend on http://127.0.0.1:5173" -ForegroundColor Green
$frontendDir = Join-Path $Root "frontend"
$frontendProc = Start-Process -FilePath "npm.cmd" -ArgumentList "run", "dev", "--", "--host", "127.0.0.1", "--port", "5173" -WorkingDirectory $frontendDir -PassThru

Write-Host ""
Write-Host "DrainVision AI is running!" -ForegroundColor Cyan
Write-Host "  Frontend UI : http://127.0.0.1:5173"
Write-Host "  Backend API : http://127.0.0.1:8000/api/health"
Write-Host "  Swagger Docs: http://127.0.0.1:8000/docs"
Write-Host "  Demo Login  : demo / drainvision2026 (or click 'One-Click Judge Demo Mode')"
Write-Host ""
Write-Host "Press Enter to stop both servers..."
Read-Host | Out-Null

if ($backendProc -and !$backendProc.HasExited) { Stop-Process -Id $backendProc.Id -Force }
if ($frontendProc -and !$frontendProc.HasExited) { Stop-Process -Id $frontendProc.Id -Force }
Write-Host "Stopped DrainVision AI servers." -ForegroundColor Yellow
