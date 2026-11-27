"""Isolated application plus local mock model for configuration UI verification."""
import json
import os
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2]
RUNTIME=ROOT/"docs/model-settings/runtime"
RUNTIME.mkdir(parents=True,exist_ok=True)
os.environ.update(DATABASE_URL="sqlite:///"+(RUNTIME/"verification.db").as_posix(), STORAGE_ROOT=str(RUNTIME/"storage"),
                  SECRET_KEY="isolated-model-settings-verification-secret", WORKER_IN_PROCESS="false",DEMO_MODE="false",
                  CORS_ORIGINS="http://127.0.0.1:5190,http://localhost:5190",LLM_API_KEY="",LLM_BASE_URL="",LLM_MODEL="",PYTHONDONTWRITEBYTECODE="1")
sys.path.insert(0,str(ROOT/"backend"));sys.dont_write_bytecode=True


class MockProvider(BaseHTTPRequestHandler):
    def log_message(self,*args): pass

    def do_POST(self):
        body=json.loads(self.rfile.read(int(self.headers.get("Content-Length","0"))))
        if body.get("model")=="bad-model":
            self.send_response(401);self.end_headers();self.wfile.write(b'{"error":"test denial"}');return
        messages=body.get("messages",[])
        content="OK"
        if messages and "Extract research illustration" in messages[0].get("content",""):
            content=json.dumps({"modules":[{"label":"Input","role":"input"},{"label":"Model","role":"model","emphasis":True},{"label":"Output","role":"output"}],"research_type":"method","connections":[[1,2],[2,3]]})
        response=json.dumps({"choices":[{"message":{"content":content}}]}).encode()
        self.send_response(200);self.send_header("Content-Type","application/json");self.send_header("Content-Length",str(len(response)));self.end_headers();self.wfile.write(response)


if __name__ == "__main__":
    threading.Thread(target=ThreadingHTTPServer(("127.0.0.1",8024),MockProvider).serve_forever,daemon=True).start()
    from app.infrastructure.database.session import Base,engine
    from app import models
    Base.metadata.create_all(engine)
    import uvicorn
    uvicorn.run("app.main:app",host="127.0.0.1",port=8023,log_level="warning")
