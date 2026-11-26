"""Owner: Member 4. FastAPI server.

URLs (fixed, do not change):  GET /  ->  index.html    GET /health  ->  {"status": "ok"}    POST /chat  ->  ChatResponse

On startup the server calls retrieve("hello") once, so the retrieval index (Member 2) is loaded
(about 3 s) BEFORE the server accepts requests. The first real user then gets a fast reply.
If the warm-up fails, the error is logged and the app still starts.
"""
import asyncio
import logging
import time
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from shared.contract import ChatRequest, ChatResponse
from app.pipeline import handle_message

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
log = logging.getLogger("mindmate.server")
STATIC = Path(__file__).resolve().parent / "static"


def warm_up() -> bool:
    """Load the retrieval index once. Returns True if it worked; never raises."""
    t0 = time.perf_counter()
    try:
        from retrieval.src.retrieve import retrieve
        retrieve("hello")
    except Exception:
        log.exception("retrieval warm-up failed (the app still runs)")
        return False
    log.info("retrieval warm-up done in %.1f s", time.perf_counter() - t0)
    return True


@asynccontextmanager
async def lifespan(_app: FastAPI):
    # Runs once before the server starts taking requests (in a worker thread, so the event loop stays free)
    await asyncio.to_thread(warm_up)
    yield


app = FastAPI(title="MindMate", lifespan=lifespan)
app.mount("/static", StaticFiles(directory=STATIC), name="static")


@app.get("/")
def index():
    return FileResponse(STATIC / "index.html")


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/chat", response_model=ChatResponse)
def chat(req: ChatRequest) -> ChatResponse:
    return handle_message(req.session_id, req.text)
