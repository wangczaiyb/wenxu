# DocuLab one-command stop (Windows PowerShell)
# Stops the backend and frontend started by scripts/dev.ps1 or scripts/dev.sh.
# Only touches processes belonging to this project.

$ErrorActionPreference = "SilentlyContinue"
$Root = Split-Path -Parent $PSScriptRoot
$Logs = Join-Path $Root "logs"
$Stopped = 0

Write-Host "== DocuLab stop ==" -ForegroundColor Cyan

function Stop-ProcessTree($pidValue) {
  if (-not $pidValue) { return $false }
  $proc = Get-Process -Id $pidValue -ErrorAction SilentlyContinue
  if (-not $proc) { return $false }
  & taskkill /PID $pidValue /T /F 2>$null | Out-Null
  return $true
}

# 1. PID files written by dev.ps1 / dev.sh
foreach ($name in @("backend", "frontend")) {
  $pidFile = Join-Path $Logs "$name.pid"
  if (Test-Path $pidFile) {
    $value = (Get-Content $pidFile -ErrorAction SilentlyContinue | Select-Object -First 1)
    if ($value -and (Stop-ProcessTree ([int]$value))) {
      Write-Host "[INFO] Stopped $name (PID $value)"
      $Stopped++
    }
    Remove-Item $pidFile -Force -ErrorAction SilentlyContinue
  }
}

# 2. Fallback: match only python/node processes of this project
$targets = Get-CimInstance Win32_Process | Where-Object {
  $_.Name -in @("python.exe", "node.exe") -and $_.CommandLine -and (
    ($_.CommandLine -like "*DocuLab\backend*uvicorn*") -or
    ($_.CommandLine -like "*DocuLab\frontend*vite*")
  )
}
foreach ($t in $targets) {
  if (Get-Process -Id $t.ProcessId -ErrorAction SilentlyContinue) {
    & taskkill /PID $t.ProcessId /T /F 2>$null | Out-Null
    Write-Host "[INFO] Stopped $($t.Name) (PID $($t.ProcessId))"
    $Stopped++
  }
}

Start-Sleep -Milliseconds 800

# 3. Verify ports
function Port-Busy($port) {
  $conn = Get-NetTCPConnection -LocalPort $port -State Listen -ErrorAction SilentlyContinue
  return [bool]$conn
}
$backendBusy = Port-Busy 8000
$frontendBusy = Port-Busy 5173

Write-Host ""
if ($Stopped -eq 0 -and -not $backendBusy -and -not $frontendBusy) {
  Write-Host "DocuLab is not running (ports 8000 / 5173 are free)." -ForegroundColor Yellow
} elseif (-not $backendBusy -and -not $frontendBusy) {
  Write-Host "DocuLab stopped. Ports 8000 / 5173 are free." -ForegroundColor Green
} else {
  Write-Host "[WARN] Some ports are still in use:" -ForegroundColor Yellow
  if ($backendBusy) { Write-Host "  port 8000 is still occupied" }
  if ($frontendBusy) { Write-Host "  port 5173 is still occupied" }
  Write-Host "If these are other programs, stop them manually."
}