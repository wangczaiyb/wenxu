"""Initialize the mounted data directory, migrate, then replace this process with Uvicorn."""
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def prepare_environment():
    os.environ.setdefault("APP_ENV", "production")
    if os.environ["APP_ENV"] != "production":
        raise RuntimeError("The Render entrypoint requires APP_ENV=production")
    if len(os.environ.get("SECRET_KEY", "")) < 32 or os.environ.get("SECRET_KEY") == "dev-insecure-secret-change-me":
        raise RuntimeError("Configure SECRET_KEY with a strong random value in Render")
    if os.environ.get("DEMO_MODE", "false").lower() not in {"false", "0", "off", "no"}:
        raise RuntimeError("DEMO_MODE must be false in production")
    data = Path(os.environ.get("WENXU_DATA_DIR", "/var/data")).resolve()
    data.mkdir(parents=True, exist_ok=True)
    os.environ.setdefault("DATABASE_URL", "sqlite:///" + (data / "wenxu.db").as_posix())
    os.environ.setdefault("STORAGE_ROOT", str(data / "storage"))
    os.environ.setdefault("WORKER_IN_PROCESS", "true")
    os.environ.setdefault("DEMO_MODE", "false")
    os.environ.setdefault("CORS_ORIGINS", os.environ.get("RENDER_EXTERNAL_URL", "").rstrip("/"))
    Path(os.environ["STORAGE_ROOT"]).mkdir(parents=True, exist_ok=True)
    port = int(os.environ.get("PORT", "10000"))
    if not 1 <= port <= 65535:
        raise RuntimeError("PORT must be between 1 and 65535")
    return port


def main():
    port = prepare_environment()
    # A persistent disk is unavailable during build/pre-deploy: migrate at runtime.
    subprocess.run([sys.executable, str(ROOT / "scripts" / "init_db.py")], cwd=ROOT, check=True)
    os.chdir(ROOT / "backend")
    command = [sys.executable, "-m", "uvicorn", "app.render_app:app", "--host", "0.0.0.0",
               "--port", str(port), "--workers", "1", "--proxy-headers", "--forwarded-allow-ips", "*"]
    os.execv(sys.executable, command)


if __name__ == "__main__":
    main()
