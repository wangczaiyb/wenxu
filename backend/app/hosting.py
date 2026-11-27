"""Serve the built Vue application while preserving API errors and asset 404s."""
from pathlib import PurePosixPath

from starlette.exceptions import HTTPException
from starlette.staticfiles import StaticFiles


class StudioStaticFiles(StaticFiles):
    async def get_response(self, path, scope):
        path = path.replace("\\", "/").lstrip("/")
        parts = PurePosixPath(path).parts
        if any(part.startswith(".") for part in parts) or (parts and parts[0] in {"api", "health", "ready"}):
            raise HTTPException(status_code=404)
        try:
            response = await super().get_response(path, scope)
        except HTTPException as error:
            # Missing JS/images must stay 404; only client-side navigation uses index.html.
            if error.status_code != 404 or PurePosixPath(path).suffix or (parts and parts[0] in {"assets", "vendor", "showcase"}):
                raise
            response = await super().get_response("index.html", scope)
        if response.media_type == "text/html":
            response.headers["Cache-Control"] = "no-cache"
        return response
