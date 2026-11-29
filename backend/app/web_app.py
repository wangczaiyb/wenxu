"""Same-origin production entrypoint; development continues to use app.main."""
import os
from pathlib import Path

from fastapi import Response

from app.hosting import StudioStaticFiles
from app.main import app, health


@app.get("/ready", include_in_schema=False)
def ready(response: Response):
    state = health()
    if state["database"] != "ok" or state["storage"] != "ok":
        response.status_code = 503
    return state


frontend = Path(os.environ.get("WENXU_FRONTEND_DIR", Path(__file__).resolve().parents[2] / "frontend" / "dist"))
if not (frontend / "index.html").is_file():
    raise RuntimeError("Frontend build missing: build frontend/dist before starting the hosted application")
app.mount("/", StudioStaticFiles(directory=frontend, html=True), name="studio")
