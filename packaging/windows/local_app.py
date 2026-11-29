"""Local Windows launcher. All durable data lives outside the extracted application."""
from __future__ import annotations

import argparse
import contextlib
import hmac
import json
import os
import secrets
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.request
import webbrowser
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HTTP = urllib.request.build_opener(urllib.request.ProxyHandler({}))


def data_directory():
    override = os.environ.get("WENXU_DATA_DIR")
    base = Path(override) if override else Path(os.environ["LOCALAPPDATA"]) / "Wenxu"
    result = base.expanduser().resolve()
    result.mkdir(parents=True, exist_ok=True)
    return result


@contextlib.contextmanager
def launcher_lock(data):
    import msvcrt

    with (data / "launcher.lock").open("a+b") as handle:
        if handle.tell() == 0:
            handle.write(b"0")
            handle.flush()
        deadline = time.monotonic() + 120
        while True:
            try:
                handle.seek(0)
                msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
                break
            except OSError:
                if time.monotonic() >= deadline:
                    raise RuntimeError("Another Wenxu launcher is busy. Please try again.")
                time.sleep(.2)
        try:
            yield
        finally:
            handle.seek(0)
            msvcrt.locking(handle.fileno(), msvcrt.LK_UNLCK, 1)


def read_state(data):
    try:
        return json.loads((data / "running.json").read_text(encoding="utf-8"))
    except (FileNotFoundError, ValueError):
        return None


def request(url, *, token=None, post=False):
    headers = {"X-Wenxu-Control": token} if token else {}
    req = urllib.request.Request(url, data=b"" if post else None, headers=headers)
    with HTTP.open(req, timeout=2) as response:
        return json.load(response)


def running(state):
    if not isinstance(state, dict):
        return False
    port = state.get("port")
    if not isinstance(port, int) or not 1024 <= port <= 65535:
        return False
    try:
        return request(f"http://127.0.0.1:{port}/_local/status").get("instance") == state.get("instance")
    except (OSError, ValueError, urllib.error.URLError):
        return False


def configure(data, port):
    env_file = data / "settings.env"
    if not env_file.exists():
        try:
            with env_file.open("x", encoding="utf-8") as handle:
                handle.write("# Wenxu private local settings. Keep this file when upgrading.\n")
                handle.write("SECRET_KEY=" + secrets.token_hex(32) + "\n")
        except FileExistsError:
            pass
    # Vendored dependencies are available through the embedded interpreter's _pth.
    from dotenv import dotenv_values

    preferences = dotenv_values(env_file)
    if len(preferences.get("SECRET_KEY") or "") < 32:
        raise RuntimeError("settings.env needs a strong SECRET_KEY (at least 32 characters).")
    for key in ("LLM_PROVIDER", "LLM_API_KEY", "LLM_BASE_URL", "LLM_MODEL", "SMTP_HOST", "SMTP_PORT",
                "SMTP_USERNAME", "SMTP_PASSWORD", "SMTP_FROM_EMAIL", "SMTP_USE_TLS"):
        # Use application-local preferences, not another Python project's settings.
        if preferences.get(key) is not None:
            os.environ[key] = preferences[key]
        elif key in {"LLM_PROVIDER", "LLM_API_KEY", "LLM_BASE_URL", "LLM_MODEL", "SMTP_HOST", "SMTP_USERNAME", "SMTP_PASSWORD", "SMTP_FROM_EMAIL"}:
            os.environ[key] = ""
    os.environ.update({
        "APP_ENV": "development", "DEMO_MODE": "false", "WORKER_IN_PROCESS": "true",
        "SECRET_KEY": preferences["SECRET_KEY"],
        "DATABASE_URL": "sqlite:///" + (data / "wenxu.db").as_posix(),
        "STORAGE_ROOT": str(data / "storage"),
        "CORS_ORIGINS": f"http://127.0.0.1:{port},http://localhost:{port}",
        "MPLCONFIGDIR": str(data / "cache" / "matplotlib"),
        "MPLBACKEND": "Agg", "OPENBLAS_NUM_THREADS": "1", "OMP_NUM_THREADS": "1",
        "PYTHONUTF8": "1", "PYTHONDONTWRITEBYTECODE": "1",
    })
    sys.path.insert(0, str(ROOT / "backend"))
    return env_file


def setup(data, port):
    configure(data, port)
    from importlib import import_module

    for module in ("fastapi", "uvicorn", "sqlalchemy", "docx", "matplotlib", "pandas", "scipy", "reportlab"):
        import_module(module)
    if not (ROOT / "frontend/dist/index.html").is_file():
        raise RuntimeError("The frontend build is missing. Extract the complete release ZIP first.")
    result = subprocess.run([sys.executable, str(ROOT / "scripts/init_db.py")], cwd=ROOT)
    if result.returncode:
        raise RuntimeError("Database migration failed; existing user data was not reset.")
    print("Setup complete. User data: " + str(data), flush=True)


def available_port():
    for port in range(8765, 8776):
        with socket.socket() as probe:
            if hasattr(socket, "SO_EXCLUSIVEADDRUSE"):
                probe.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
            try:
                probe.bind(("127.0.0.1", port))
                return port
            except OSError:
                continue
    raise RuntimeError("Ports 8765-8775 are busy. No other program has been stopped.")


def start(data, no_browser):
    with launcher_lock(data):
        state = read_state(data)
        if running(state):
            url = f"http://127.0.0.1:{state['port']}"
            print("Wenxu is already running: " + url)
            if not no_browser:
                webbrowser.open(url)
            return
        port = available_port()
        setup(data, port)
        log_dir = data / "logs"
        log_dir.mkdir(exist_ok=True)
        instance = secrets.token_hex(16)
        token = secrets.token_urlsafe(32)
        child_env = dict(os.environ, WENXU_INSTANCE=instance, WENXU_CONTROL_TOKEN=token)
        with (log_dir / "server.log").open("ab", buffering=0) as log:
            process = subprocess.Popen(
                [sys.executable, str(Path(__file__).resolve()), "serve", "--port", str(port)],
                cwd=ROOT, env=child_env, stdin=subprocess.DEVNULL, stdout=log, stderr=log,
                creationflags=subprocess.CREATE_NO_WINDOW | subprocess.CREATE_NEW_PROCESS_GROUP,
            )
        state = {"port": port, "instance": instance, "token": token, "pid": process.pid}
        temporary = data / "running.json.tmp"
        temporary.write_text(json.dumps(state), encoding="utf-8")
        os.replace(temporary, data / "running.json")
        deadline = time.monotonic() + 90
        while time.monotonic() < deadline:
            if process.poll() is not None:
                raise RuntimeError("Wenxu exited during startup. See " + str(log_dir / "server.log"))
            try:
                if running(state) and request(f"http://127.0.0.1:{port}/ready")["status"] == "ok":
                    url = f"http://127.0.0.1:{port}"
                    print("Wenxu is running: " + url, flush=True)
                    if not no_browser:
                        webbrowser.open(url)
                    return
            except (OSError, ValueError, urllib.error.URLError):
                pass
            time.sleep(.5)
        # The handle is the exact child just created here, never a PID from a stale file.
        if process.poll() is None:
            process.terminate()
            process.wait(timeout=10)
        raise RuntimeError("Startup timed out. See " + str(log_dir / "server.log"))


def stop(data):
    with launcher_lock(data):
        state = read_state(data)
        if not running(state):
            print("Wenxu is not running. User data has been kept.")
            return
        port = state["port"]
        request(f"http://127.0.0.1:{port}/_local/shutdown", token=state["token"], post=True)
        print("Finishing active work and stopping Wenxu...", flush=True)
        deadline = time.monotonic() + 135
        while time.monotonic() < deadline:
            with socket.socket() as probe:
                if probe.connect_ex(("127.0.0.1", port)) != 0:
                    (data / "running.json").unlink(missing_ok=True)
                    print("Wenxu stopped. User data has been kept.", flush=True)
                    return
            time.sleep(.3)
        raise RuntimeError("Shutdown is still pending. No unrelated process has been killed.")


def serve(data, port):
    configure(data, port)
    instance = os.environ.get("WENXU_INSTANCE")
    token = os.environ.get("WENXU_CONTROL_TOKEN")
    if not instance or not token:
        raise RuntimeError("Use start.bat to start the local server.")
    from fastapi import Header, HTTPException
    from app.main import app

    @app.get("/_local/status", include_in_schema=False)
    def status():
        return {"instance": instance}

    @app.post("/_local/shutdown", include_in_schema=False)
    def shutdown(x_wenxu_control: str = Header(default="")):
        if not hmac.compare_digest(x_wenxu_control, token):
            raise HTTPException(status_code=403)
        server.should_exit = True
        return {"stopping": True}

    from app.web_app import app  # Mount the SPA after the local control routes.
    import uvicorn

    server = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=port, workers=1, proxy_headers=False))
    server.run()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("command", choices=["setup", "start", "stop", "status", "serve"])
    parser.add_argument("--no-browser", action="store_true")
    parser.add_argument("--port", type=int, default=8765)
    args = parser.parse_args()
    data = data_directory()
    if args.command == "setup":
        with launcher_lock(data):
            setup(data, args.port)
    elif args.command == "start":
        start(data, args.no_browser)
    elif args.command == "stop":
        stop(data)
    elif args.command == "serve":
        serve(data, args.port)
    else:
        state = read_state(data)
        active = running(state)
        print(json.dumps({"running": active, "url": f"http://127.0.0.1:{state['port']}" if active else None}))


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        print("[ERROR] " + str(error), file=sys.stderr, flush=True)
        raise SystemExit(1)
