#!/usr/bin/env bash
# DocuLab one-command stop (Git Bash / Linux / macOS)
# Stops the backend and frontend started by scripts/dev.sh or scripts/dev.ps1.
# Only touches processes belonging to this project.
set -u

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
LOGS="$ROOT/logs"
STOPPED=0

echo "== DocuLab stop =="

# 1. PID files
for NAME in backend frontend; do
  PIDFILE="$LOGS/$NAME.pid"
  if [ -f "$PIDFILE" ]; then
    PID="$(head -n1 "$PIDFILE" | tr -d '[:space:]')"
    if [ -n "$PID" ] && kill -0 "$PID" 2>/dev/null; then
      kill "$PID" 2>/dev/null || true
      sleep 1
      kill -9 "$PID" 2>/dev/null || true
      echo "[INFO] Stopped $NAME (PID $PID)"
      STOPPED=$((STOPPED + 1))
    fi
    rm -f "$PIDFILE"
  fi
done

# 2. Fallback
case "$(uname -s)" in
  MINGW*|MSYS*|CYGWIN*)
    powershell -NoProfile -Command '
      $targets = Get-CimInstance Win32_Process | Where-Object {
        $_.Name -in @("python.exe","node.exe") -and $_.CommandLine -and (
          ($_.CommandLine -like "*DocuLab\backend*uvicorn*") -or
          ($_.CommandLine -like "*DocuLab\frontend*vite*")
        )
      }
      foreach ($t in $targets) {
        if (Get-Process -Id $t.ProcessId -ErrorAction SilentlyContinue) {
          taskkill /PID $t.ProcessId /T /F 2>$null | Out-Null
          Write-Host ("[INFO] Stopped " + $t.Name + " (PID " + $t.ProcessId + ")")
        }
      }
    ' || true
    ;;
  *)
    for PATTERN in "$ROOT/backend.*uvicorn" "$ROOT/frontend.*vite"; do
      PIDS="$(pgrep -f "$PATTERN" 2>/dev/null || true)"
      for PID in $PIDS; do
        kill -9 "$PID" 2>/dev/null || true
        echo "[INFO] Stopped PID $PID"
        STOPPED=$((STOPPED + 1))
      done
    done
    ;;
esac

sleep 1

# 3. Verify
PY=""
if [ -x "$ROOT/backend/.venv/Scripts/python.exe" ]; then PY="$ROOT/backend/.venv/Scripts/python.exe";
elif [ -x "$ROOT/backend/.venv/bin/python" ]; then PY="$ROOT/backend/.venv/bin/python"; fi

port_busy() {
  if [ -z "$PY" ]; then return 1; fi
  "$PY" - "$1" <<'EOF'
import socket, sys
s = socket.socket()
s.settimeout(0.3)
try:
    s.connect(("127.0.0.1", int(sys.argv[1])))
    sys.exit(0)
except OSError:
    sys.exit(1)
finally:
    s.close()
EOF
}

B=0; F=0
port_busy 8000 && B=1
port_busy 5173 && F=1

echo ""
if [ "$B" -eq 0 ] && [ "$F" -eq 0 ]; then
  echo "DocuLab stopped. Ports 8000 / 5173 are free."
else
  echo "[WARN] Some ports are still in use:"
  [ "$B" -eq 1 ] && echo "  port 8000 is still occupied"
  [ "$F" -eq 1 ] && echo "  port 5173 is still occupied"
  echo "If these are other programs, stop them manually."
fi