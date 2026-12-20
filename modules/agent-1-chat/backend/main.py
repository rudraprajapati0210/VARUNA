import json
import os
import secrets
import time
from collections import deque
from datetime import date
from pathlib import Path

from fastapi import FastAPI, Header, HTTPException, Query, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, StreamingResponse

from .engine import command, events
from .knowledge import Document, ingest, search
from .providers import config, health
from .schema import Answer, Chat, functions

app = FastAPI(title="VARUNA chat", version="1.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=os.getenv(
        "CHAT_ORIGINS",
        "http://localhost:5173,http://127.0.0.1:5173,http://localhost:3000",
    ).split(","),
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type", "Authorization"],
)
queue = deque()


@app.middleware("http")
async def guard(req: Request, call_next):
    t = time.monotonic()
    while queue and t - queue[0] > 60:
        queue.popleft()
    if len(queue) >= int(os.getenv("CHAT_RPM", "60")):
        return JSONResponse({"error": "rate limit"}, 429)
    queue.append(t)
    if req.method == "POST":
        size = req.headers.get("content-length", "")
        maximum = 1600000 if req.url.path.endswith("ingest") else 20000
        if (
            not size.isdigit()
            or len(size) > 8
            or int(size) > maximum
            or "transfer-encoding" in req.headers
        ):
            return JSONResponse({"error": "invalid size"}, 413)
    try:
        return await call_next(req)
    except Exception:
        return JSONResponse({"error": "service unavailable"}, 503)


@app.exception_handler(RequestValidationError)
async def invalid(req, exc):
    return JSONResponse({"error": "invalid input"}, 422)


@app.post("/api/v1/chat")
async def chat(body: Chat) -> Answer:
    async for item in events(body):
        if item["event"] == "done":
            return item["data"]
    raise HTTPException(503)


@app.post(
    "/api/v1/chat/stream",
    responses={200: {"content": {"text/event-stream": {}}}},
    response_class=StreamingResponse,
)
async def stream(body: Chat):
    async def send():
        try:
            async for item in events(body):
                yield (
                    "event: "
                    + item["event"]
                    + "\ndata: "
                    + json.dumps(item["data"], ensure_ascii=False)
                    + "\n\n"
                )
        except Exception:
            yield 'event: error\ndata: {"error":"Unable to complete this request"}\n\n'

    return StreamingResponse(
        send(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-store", "X-Accel-Buffering": "no"},
    )


@app.get("/api/v1/chat/health")
def ready():
    return {"status": "ready"}


@app.get("/api/v1/chat/providers")
async def providers(probe: bool = False):
    return [
        dict(
            name=p.name,
            model=p.model,
            status=health.get(p.name, "untested"),
            listed=await p.probe() if probe else None,
        )
        for p in config()
    ] + [dict(name="deterministic-demo", status="ready")]


@app.post("/api/v1/knowledge/ingest")
def load(document: Document, authorization: str = Header("")):
    key = os.getenv("KNOWLEDGE_TOKEN")
    if not key or not secrets.compare_digest(
        authorization.encode(), ("Bearer " + key).encode()
    ):
        raise HTTPException(403)
    try:
        return {"chunks": ingest(document)}
    except Exception:
        raise HTTPException(422, "invalid document") from None


@app.get("/api/v1/knowledge/search")
def find(
    q: str = Query(min_length=1, max_length=300),
    source: str | None = None,
    since: date | None = None,
):
    return search(q, source, since)


if __name__ == "__main__":
    path = Path("contracts")
    path.mkdir(exist_ok=True)
    for name, data in [
        ("openapi", app.openapi()),
        ("tools", functions),
        ("globe.command.schema", command.json_schema()),
        ("chat.schema", Chat.model_json_schema()),
        ("answer.schema", Answer.model_json_schema()),
    ]:
        (path / (name + ".json")).write_text(
            json.dumps(data, indent=2), encoding="utf-8"
        )
