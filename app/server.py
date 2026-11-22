"""Owner: Member 4. FastAPI server."""
from pathlib import Path
from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from shared.contract import ChatRequest, ChatResponse
from app.pipeline import handle_message

STATIC = Path(__file__).resolve().parent / "static"
app = FastAPI(title="MindMate")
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
