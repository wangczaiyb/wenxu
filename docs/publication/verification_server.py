"""Documentation capture against an isolated database; never use business data."""
import os
import sys
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2]
RUNTIME=ROOT/"docs/publication/runtime"
RUNTIME.mkdir(parents=True,exist_ok=True)
os.environ.update(DATABASE_URL="sqlite:///"+(RUNTIME/"manual.db").as_posix(),STORAGE_ROOT=str(RUNTIME/"storage"),
                  SECRET_KEY="documentation-only-isolated-secret-at-least-32",APP_ENV="development",DEMO_MODE="false",
                  WORKER_IN_PROCESS="true",CORS_ORIGINS="http://127.0.0.1:5192",LLM_API_KEY="",LLM_BASE_URL="",LLM_MODEL="",
                  SMTP_HOST="",SMTP_FROM_EMAIL="",SMTP_USERNAME="",SMTP_PASSWORD="",PYTHONDONTWRITEBYTECODE="1")
sys.path.insert(0,str(ROOT/"backend"));sys.dont_write_bytecode=True

if __name__ == "__main__":
    from app.infrastructure.database.session import Base,engine
    from app import models
    Base.metadata.create_all(engine)
    import uvicorn
    uvicorn.run("app.main:app",host="127.0.0.1",port=8025,log_level="warning")
