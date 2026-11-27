import asyncio
import logging
import uuid
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import text

from app.core.config import settings
from app.core.errors import AppError
from app.core.response import error_envelope
from app.infrastructure.database.session import engine
from app.infrastructure.storage import local as storage
from app.workers.runner import WorkerThread

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("doculab")


@asynccontextmanager
async def lifespan(app: FastAPI):
    storage.ensure_dirs()
    from app.infrastructure.database.session import SessionLocal
    from app.services.seed import seed_builtin

    db = SessionLocal()
    try:
        seed_builtin(db)
    except Exception:
        logger.warning("seed skipped (database not migrated yet?)", exc_info=True)
    finally:
        db.close()
    worker = None
    if settings.worker_in_process:
        worker = WorkerThread()
        worker.start()
    yield
    if worker:
        worker.stop()
        await asyncio.to_thread(worker.join, timeout=settings.chart_render_timeout_seconds + 5)


app = FastAPI(title="文序 API", version="1.0.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[o.strip() for o in settings.cors_origins.split(",") if o.strip()],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def request_id_middleware(request: Request, call_next):
    request.state.request_id = f"req_{uuid.uuid4().hex[:12]}"
    response = await call_next(request)
    response.headers["X-Request-ID"] = request.state.request_id
    return response


@app.exception_handler(AppError)
async def app_error_handler(request: Request, exc: AppError):
    return JSONResponse(
        status_code=exc.http_status,
        content=error_envelope(exc.message, exc.code, getattr(request.state, "request_id", None)),
    )


@app.exception_handler(RequestValidationError)
async def validation_handler(request: Request, exc: RequestValidationError):
    first = exc.errors()[0] if exc.errors() else {}
    loc = ".".join(str(x) for x in first.get("loc", []) if x != "body")
    msg = f"参数校验失败: {loc} {first.get('msg', '')}".strip()
    return JSONResponse(
        status_code=422,
        content=error_envelope(msg, 422, getattr(request.state, "request_id", None)),
    )


@app.exception_handler(Exception)
async def unhandled_handler(request: Request, exc: Exception):
    logger.exception("unhandled error")
    return JSONResponse(
        status_code=500,
        content=error_envelope("服务器内部错误，请稍后重试", 500, getattr(request.state, "request_id", None)),
    )


@app.get("/health")
def health():
    db_ok = True
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
    except Exception:
        db_ok = False
    return {
        "status": "ok" if db_ok else "degraded",
        "app": settings.app_name,
        "version": "1.0.0",
        "database": "ok" if db_ok else "error",
        "storage": "ok" if settings.storage_path.exists() else "error",
        "llm_configured": settings.llm_configured,
        "mail_configured": settings.mail_configured,
        "worker": "in-process" if settings.worker_in_process else "external",
        "demo_mode": settings.demo_mode,
    }


from app.api.v1 import agents, audits, auth, charts, dashboard, diagrams, documents, files, figures, jobs, projects, settings as settings_api, templates, tables  # noqa: E402

for module in (auth, projects, files, documents, templates, charts, tables, agents, audits, jobs, diagrams, figures, dashboard, settings_api):
    app.include_router(module.router, prefix="/api/v1")
