"""FastAPI app: serves the dashboard at / and answers questions at POST /ask.

Start it from the repo root:  uv run uvicorn app.main:app --reload
Then open http://localhost:8000 (or http://localhost:8000/docs to test /ask directly).
"""

from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse
from pydantic import BaseModel           # describes the shape of the JSON we accept

from app.generation import answer        # the full RAG pipeline: retrieve -> context -> model -> sources

STATIC_DIR = Path(__file__).resolve().parent / "static"   # app/static/

app = FastAPI(title="Finance-RAG")


# What the browser sends to /ask, e.g. {"question": "...", "ticker": "BLK"}
class AskRequest(BaseModel):
    question: str
    ticker: str | None = None            # optional company filter; None = all companies
    k: int = 5                           # how many chunks to retrieve


@app.get("/")
def index():
    """Send the dashboard page."""
    return FileResponse(STATIC_DIR / "index.html")


# "def" (not "async def"): answer() waits on OpenAI, so FastAPI runs it in a separate thread
@app.post("/ask")
def ask(request: AskRequest):
    """Answer a question from the press releases, with cited sources."""
    return answer(request.question, k=request.k, ticker=request.ticker)   # {"answer": ..., "sources": [...]}
