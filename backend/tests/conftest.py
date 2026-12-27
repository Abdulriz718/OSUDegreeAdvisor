import json
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest
from fastapi.testclient import TestClient

from app.core.config import settings
from app.main import app


@pytest.fixture(scope="session")
def client():
    with TestClient(app) as c:  # runs startup, which indexes the catalog if needed
        yield c


@pytest.fixture(autouse=True)
def no_real_llm(monkeypatch):
    monkeypatch.setattr(settings, "LLM_API_KEY", "")


@pytest.fixture
def fake_llm(monkeypatch):
    """A local OpenAI-compatible server, so the real client and streaming code run."""
    state = {"tokens": ["CSE 3902 needs ", "CSE 2231 [1]."], "behavior": "ok", "requests": []}

    class Handler(BaseHTTPRequestHandler):
        def do_POST(self):
            state["requests"].append(json.loads(self.rfile.read(int(self.headers["Content-Length"]))))
            if state["behavior"] == "busy" and len(state["requests"]) == 1:
                self.send_error(429)  # rate limited once, then fine
                return
            if state["behavior"] == "error":
                self.send_error(500)
                return
            if state["behavior"] == "slow":
                time.sleep(1.5)
            self.send_response(200)
            self.send_header("Content-Type", "text/event-stream")
            try:
                self.end_headers()
                for i, token in enumerate(state["tokens"]):
                    if state["behavior"] == "dies" and i == 1:
                        time.sleep(1.5)
                    chunk = {"id": "1", "object": "chat.completion.chunk", "created": 0, "model": "fake",
                             "choices": [{"index": 0, "delta": {"content": token}, "finish_reason": None}]}
                    self.wfile.write(f"data: {json.dumps(chunk)}\n\n".encode())
                    self.wfile.flush()
                self.wfile.write(b"data: [DONE]\n\n")
            except OSError:
                pass  # the app timed out and hung up, which is what these tests are for

        def log_message(self, *args):
            pass

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    monkeypatch.setattr(settings, "LLM_API_KEY", "test-key")
    monkeypatch.setattr(settings, "LLM_MODEL", "fake")
    monkeypatch.setattr(settings, "LLM_BASE_URL", f"http://127.0.0.1:{server.server_port}/v1")
    monkeypatch.setattr(settings, "LLM_TIMEOUT_SECONDS", 0.5)
    yield state
    server.shutdown()
