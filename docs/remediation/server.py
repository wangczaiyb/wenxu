"""Run the repaired application against a separate verification database."""
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RUNTIME = ROOT / "docs/remediation/runtime"
RUNTIME.mkdir(parents=True, exist_ok=True)
os.environ.update(DATABASE_URL="sqlite:///" + (RUNTIME / "verification.db").as_posix(),
                  STORAGE_ROOT=str(RUNTIME / "storage"),
                  SECRET_KEY="verification-only-secret-at-least-32-characters",
                  WORKER_IN_PROCESS="true", CORS_ORIGINS="http://127.0.0.1:5189",
                  PYTHONDONTWRITEBYTECODE="1", MPLCONFIGDIR=str(RUNTIME / "mpl"),
                  LLM_API_KEY="", LLM_MODEL="", LLM_BASE_URL="")
sys.path.insert(0, str(ROOT / "backend"))
sys.dont_write_bytecode = True

if __name__ == "__main__":
    from app.infrastructure.database.session import Base, engine
    from app import models
    Base.metadata.create_all(engine)
    import uvicorn
    uvicorn.run("app.main:app", host="127.0.0.1", port=8022, log_level="warning")
