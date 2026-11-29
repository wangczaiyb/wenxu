# DocuLab one-command dev launcher (Windows PowerShell)
# Checks environment, config, ports, database; then starts backend + frontend.
# It never overwrites existing data files.

$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
$Backend = Join-Path $Root "backend"
$Frontend = Join-Path $Root "frontend"
$Python = Join-Path $Backend ".venv\Scripts\python.exe"
$Logs = Join-Path $Root "logs"
New-Item -ItemType Directory -Force -Path $Logs | Out-Null

function Fail($msg) {
  Write-Host "[ERROR] $msg" -ForegroundColor Red
  exit 1
}

Write-Host "== DocuLab dev launcher ==" -ForegroundColor Cyan

# 1. Python environment
if (-not (Test-Path $Python)) {
  Fail @"
Python virtualenv not found: backend\.venv
Create it first:
  cd backend
  py -3.13 -m venv .venv
  .venv\Scripts\python.exe -m pip install -r requirements.txt
"@
}
& $Python -c "import fastapi, docx, matplotlib, pandas; print('python deps OK')" | Out-Null
if ($LASTEXITCODE -ne 0) { Fail "Backend dependencies are incomplete. Run: .venv\Scripts\python.exe -m pip install -r requirements.txt" }

# 2. Node environment
if (-not (Get-Command node -ErrorAction SilentlyContinue)) { Fail "Node.js is not installed or not on PATH." }
if (-not (Get-Command npm -ErrorAction SilentlyContinue)) { Fail "npm is not installed or not on PATH." }
if (-not (Test-Path (Join-Path $Frontend "node_modules"))) { Fail "frontend\node_modules is missing. Run: cd frontend; npm install" }
Push-Location $Frontend
& node -e "process.exit(0)"
Pop-Location
if ($LASTEXITCODE -ne 0) { Fail "Node.js runtime check failed." }

# 3. Configuration
$EnvFile = Join-Path $Root ".env"
if (-not (Test-Path $EnvFile)) {
  Copy-Item (Join-Path $Root ".env.example") $EnvFile
  $secret = & $Python -c "import secrets; print(secrets.token_hex(32))"
  Add-Content -Path $EnvFile -Value "SECRET_KEY=$secret"
  Write-Host "[INFO] .env created from .env.example with a generated SECRET_KEY."
}

# 4. Ports
function Test-Port($port) {
  $conn = Get-NetTCPConnection -LocalPort $port -State Listen -ErrorAction SilentlyContinue
  return [bool]$conn
}
if (Test-Port 8000) { Fail "Port 8000 is already in use. Stop the existing process or change the backend port." }
if (Test-Port 5173) { Fail "Port 5173 is already in use. Stop the existing process or change the frontend port." }

# 5. Database (migrate + seed only; never deletes user data)
Write-Host "[INFO] Initializing database (alembic upgrade head)..."
& $Python (Join-Path $Root "scripts\init_db.py")
if ($LASTEXITCODE -ne 0) { Fail "Database initialization failed." }

# 6. Start backend
Write-Host "[INFO] Starting backend at http://127.0.0.1:8000 ..."
$backendOut = Join-Path $Logs "backend.out.log"
$backendErr = Join-Path $Logs "backend.err.log"
$backendProc = Start-Process -FilePath $Python -ArgumentList "-m","uvicorn","app.main:app","--host","127.0.0.1","--port","8000" `
  -WorkingDirectory $Backend -WindowStyle Hidden -RedirectStandardOutput $backendOut -RedirectStandardError $backendErr -PassThru
Set-Content -Path (Join-Path $Logs "backend.pid") -Value $backendProc.Id -Encoding ascii
$health = $null
for ($i = 0; $i -lt 30; $i++) {
  Start-Sleep -Seconds 1
  try { $health = Invoke-RestMethod -Uri "http://127.0.0.1:8000/health" -TimeoutSec 2; break } catch { }
}
if (-not $health) {
  Stop-Process -Id $backendProc.Id -Force -ErrorAction SilentlyContinue
  Fail "Backend did not become healthy in 30s. See logs\backend.err.log"
}
if ($health.database -ne "ok" -or $health.storage -ne "ok") {
  Stop-Process -Id $backendProc.Id -Force -ErrorAction SilentlyContinue
  Fail "Health check degraded: database=$($health.database) storage=$($health.storage)"
}

# 7. Start frontend
Write-Host "[INFO] Starting frontend at http://localhost:5173 ..."
$frontOut = Join-Path $Logs "frontend.out.log"
$frontErr = Join-Path $Logs "frontend.err.log"
$npmCmd = (Get-Command npm.cmd -ErrorAction SilentlyContinue)
$frontendProc = Start-Process -FilePath $npmCmd.Source -ArgumentList "run","dev","--","--port","5173" `
  -WorkingDirectory $Frontend -WindowStyle Hidden -RedirectStandardOutput $frontOut -RedirectStandardError $frontErr -PassThru
Set-Content -Path (Join-Path $Logs "frontend.pid") -Value $frontendProc.Id -Encoding ascii
$frontOk = $false
for ($i = 0; $i -lt 40; $i++) {
  Start-Sleep -Seconds 1
  try { Invoke-WebRequest -Uri "http://localhost:5173/" -TimeoutSec 2 -UseBasicParsing | Out-Null; $frontOk = $true; break } catch { }
}
if (-not $frontOk) {
  Stop-Process -Id $frontendProc.Id -Force -ErrorAction SilentlyContinue
  Fail "Frontend did not start in 40s. See logs\frontend.err.log"
}

Write-Host ""
Write-Host "DocuLab is running:" -ForegroundColor Green
Write-Host "  Web     : http://localhost:5173"
Write-Host "  API     : http://127.0.0.1:8000/docs"
Write-Host "  Health  : http://127.0.0.1:8000/health"
Write-Host "  Backend PID : $($backendProc.Id)"
Write-Host "  Frontend PID: $($frontendProc.Id)"
Write-Host ""
Write-Host "Stop with: scripts\stop.ps1  (or double-click stop.bat)"
