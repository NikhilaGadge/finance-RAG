# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project

A small RAG service over earnings press releases (SEC 8-K, Item 2.02, Exhibit 99) from five asset managers: BLK, STT, TROW, IVZ, BEN, 2023–2025. 

Goal: answer questions **only** from retrieved passages and return cited sources. Built so far: ingestion and top-k retrieval. Planned: generation with citations, a FastAPI `/ask` endpoint, a faithfulness check (see the README roadmap and `docs/devlog.md`).

## Commands

Python 3.12, managed with `uv`. Run everything **from the repo root**: scripts use relative paths (`data/raw`, `data/processed`).

```bash
uv sync                                          # install dependencies
uv run python scripts/download_edgar.py          # 1. EDGAR -> data/raw/*.txt + metadata.jsonl
uv run python scripts/chunk_documents.py         # 2. -> data/processed/chunks.jsonl
uv run python -m scripts.embed_chunks            # 3. -> chroma_db/ (needs -m: it imports `app`)
uv run python -m app.retrieval "question"        # 4. print the top-5 chunks for a question
```

There are no tests, linter or formatter configured. `test.py` is a leftover placeholder.

`.env` (see `.env.example`) needs `OPENAI_API_KEY` and `SEC_USER_AGENT` ("Name email", required by SEC). `app/config.py` raises at import if `OPENAI_API_KEY` is missing.

## Architecture

The pipeline is a chain of scripts, each reading the previous one's output on disk:

- `download_edgar.py` overwrites `metadata.jsonl` and re-downloads every file on each run. BlackRock changed CIK in Oct 2024, so only its later filings are found.
- `chunk_documents.py` prefixes every chunk with `"{company} ({ticker}) earnings press release, filed {date}"`, so company and date are part of the embedded text. Chunk IDs are `{TICKER}_{date}_{NNN}`.
- `embed_chunks.py` upserts into the Chroma collection `press_releases` with metadata `ticker, company, date, url, chunk_index`. Upsert does not delete old IDs: if re-chunking yields fewer chunks, delete `chroma_db/` and re-embed.
- `app/retrieval.py`: `retrieve(question, k=5, ticker=None)` returns dicts with `text`, `distance`, `similarity` plus the metadata fields. It opens the OpenAI client and the Chroma collection at import time, so importing it fails if `chroma_db/` hasn't been built.

Invariants across files:
- `COLLECTION_NAME = "press_releases"` is defined separately in `embed_chunks.py` and `retrieval.py`; keep them in sync.
- Queries must use the same `EMBEDDING_MODEL` (`app/config.py`) as the stored chunks; changing it means re-embedding everything.
- `similarity = 1 - distance/2` assumes Chroma's default squared-L2 metric and unit-length OpenAI vectors.

`app/config.py` also defines `CHAT_MODEL` (`gpt-4o-mini`) for the planned generation step. `fastapi`/`uvicorn` are dependencies but not used yet.

## Data and git

`data/raw/`, `data/processed/`, `chroma_db/`, `.env`, and the local notes `To-Do.md` and `questions-eval.md` are git-ignored. `To-Do.md` holds known retrieval issues (no reporting quarter in metadata, boilerplate crowding out results, one company taking all top-k slots in cross-company questions, flattened tables).



Use uv for everything (uv add, uv run).
Keep my code style: simple functions, a short comment on each important line, beginner-readable.
Never read aloud, print, log or copy .env. Never write API keys into any file.
Never touch To-Do.md or questions-eval.md. They're my private notes.
