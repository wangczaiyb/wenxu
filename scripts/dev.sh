#!/usr/bin/env bash
# DocuLab one-command dev launcher (Git Bash / Linux / macOS)
# Checks environment, config, ports, database; then starts backend + frontend.
# It never overwrites existing data files.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
BACKEND="$ROOT/backend"
FRONTEND="$ROOT/frontend"
LOGS="$ROOT/logs"
mkdir -p "$LOGS"

fail() { echo "[ERROR] $*" >&2; exit 1; }
info() { echo "[INFO] $*"; }

echo "== DocuLab dev launcher =="

# 1. Python
if [ -x "$BACKEND/.venv/Scripts/python.exe" ]; then
  PY="$BACKEND/.venv/Scripts/python.exe"
elif [ -x "$BACKEND/.venv/bin/python" ]; then
  PY="$BACKEND/.venv/bin/python"
else
  fail "Python virtualenv not found. Create it first:
  cd backend
  python -m venv .venv
  .venv/Scripts/python.exe -m pip install -r requirements.txt   # Windows
  .venv/bin/python -m pip install -r requirements.txt           # macOS/Linux"
fi
"$PY" -c "import fastapi, docx, matplotlib, pandas" >/dev/null 2>&1 \
  || fail "Backend dependencies incomplete. Run: $PY -m pip install -r backend/requirements.txt"

# 2. Node
command -v node >/dev/null 2>&1 || fail "Node.js is not installed or not on PATH."
command -v npm >/dev/null 2>&1 || fail "npm is not installed or not on PATH."
[ -d "$FRONTEND/node_modules" ] || fail "frontend/node_modules missing. Run: cd frontend && npm install"

# 3. Config
if [ ! -f "$ROOT/.env" ]; then
  cp "$ROOT/.env.example" "$ROOT/.env"
  SECRET="$("$PY" -c 'import secrets; print(secrets.token_hex(32))')"
  printf '\nSECRET_KEY=%s\n' "$SECRET" >> "$ROOT/.env"
  info ".env created from .env.example with a generated SECRET_KEY."
fi

# 4. Ports (portable check via python socket)
port_busy() { "$PY" - "$1" <<'EOF'
import socket, sys
s = socket.socket()
s.settimeout(0.3)
try:
    s.connect(("127.0.0.1", int(sys.argv[1])))
    print("busy")
except OSError:
    print("free")
finally:
    s.close()
EOF
}
[ "$(port_busy 8000)" = "free" ] || fail "Port 8000 is already in use."
[ "$(port_busy 5173)" = "free" ] || fail "Port 5173 is already in use."

# 5. Database (migrate + seed only; never deletes user data)
info "Initializing database (alembic upgrade head)..."
"$PY" "$ROOT/scripts/init_db.py"

# 6. Backend
info "Starting backend at http://127.0.0.1:8000 ..."
( cd "$BACKEND" && nohup "$PY" -m uvicorn app.main:app --host 127.0.0.1 --port 8000 \
    > "$LOGS/backend.out.log" 2> "$LOGS/backend.err.log" & echo $! > "$LOGS/backend.pid" )
sleep 1
BACKEND_PID="$(cat "$LOGS/backend.pid")"

stop_all() {
  [ -f "$LOGS/backend.pid" ] && kill "$(cat "$LOGS/backend.pid")" 2>/dev/null || true
  [ -f "$LOGS/frontend.pid" ] && kill "$(cat "$LOGS/frontend.pid")" 2>/dev/null || true
}
trap 'echo; info "Stopping services..."; stop_all; exit 0' INT TERM

HEALTH=""
for _ in $(seq 1 30); do
  sleep 1
  HEALTH="$(curl -s --max-time 2 http://127.0.0.1:8000/health || true)"
  [ -n "$HEALTH" ] && break
done
if [ -z "$HEALTH" ]; then
  stop_all
  fail "Backend did not become healthy in 30s. See logs/backend.err.log"
fi
echo "$HEALTH" | grep -q '"database":"ok"' || { stop_all; fail "Database health check failed: $HEALTH"; }
echo "$HEALTH" | grep -q '"storage":"ok"' || { stop_all; fail "Storage health check failed: $HEALTH"; }

# 7. Frontend
info "Starting frontend at http://localhost:5173 ..."
( cd "$FRONTEND" && nohup npm run dev -- --port 5173 \
    > "$LOGS/frontend.out.log" 2> "$LOGS/frontend.err.log" & echo $! > "$LOGS/frontend.pid" )
FRONTEND_PID="$(cat "$LOGS/frontend.pid")"

FRONT_OK=0
for _ in $(seq 1 40); do
  sleep 1
  if curl -s --max-time 2 -o /dev/null http://localhost:5173/; then FRONT_OK=1; break; fi
done
if [ "$FRONT_OK" -ne 1 ]; then
  stop_all
  fail "Frontend did not start in 40s. See logs/frontend.err.log"
fi

echo ""
echo "DocuLab is running:"
echo "  Web     : http://localhost:5173"
echo "  API     : http://127.0.0.1:8000/docs"
echo "  Health  : http://127.0.0.1:8000/health"
echo "  Backend PID : $BACKEND_PID"
echo "  Frontend PID: $FRONTEND_PID"
echo ""
echo "Press Ctrl+C to stop both services, or run: bash scripts/stop.sh"
wait