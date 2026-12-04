# Dev log

A running log of progress, decisions and open issues. Newest entries first.
## 2026-12-04: Retrieval test — quarter-specific question

**What:** Tested top-k retrieval with a question about one specific quarter, before building generation.

**Command:** `uv run python -m app.retrieval "What was T. Rowe Price's net revenue in Q2 2025?"`

**Result:** ⚠️ Partly works
- Company correct: 5/5 hits are TROW ✅
- Quarter correct: only 1/5 hits is from the Q2 2025 release (filed 2025-08-01), and it ranked last ❌
- The other hits: Q2 2024, Q1 2023, Q2 2023, Q4 2024
- Hit #2 contains "Net revenues $1,537.6", but from Q1 2023, so an LLM could give a faithful but wrong answer
- Similarity scores very close (0.728–0.749): ranking barely separates right from wrong
- Tables are flattened into number strings

**Problem:** Embeddings ignore dates. Q2 2024 and Q2 2025 look almost identical to them.

**Next:** Build generation and evaluation first to get a baseline (Phase 1), then add quarter metadata and a quarter filter (Phase 2) and compare.

## 2026-12-04: Status check

- Reviewed the repo. Ingestion (download → chunk → embed) and top-k retrieval are done.
- Checked that `uv run python -m app.retrieval "What were BlackRock's net inflows?"` still works: it returns 5 BlackRock chunks with similarity 0.69–0.70.
- Index: 53 press releases (12 each for BEN, IVZ, STT, TROW; 5 for BLK), 1,807 chunks in Chroma, matching `data/processed/chunks.jsonl`.
- Reworded the generation item in the README roadmap.

**Open issues found**
- BlackRock has only 5 releases: it got a new CIK in Oct 2024, and earlier filings sit under the old one.
- Chunks carry the filing date but not the reporting quarter, so a "Q2 2025" question also pulls Q1 chunks.
- Repeated boilerplate (e.g. "About State Street") crowds out relevant chunks.
- Cross-company questions can return a single company in all top-k slots.
- Tables are flattened into strings of numbers, and chunks cut through table rows.
- Re-embedding with `upsert` leaves stale chunk IDs behind if re-chunking produces fewer chunks.
- The `SEC_USER_AGENT` check in `download_edgar.py` is disabled.
- Scripts use relative paths and must be run from the repo root; `embed_chunks.py` must be run as `python -m scripts.embed_chunks`.

**Next**
- Generation: combine the top-k passages using the OpenAI API to answer a question, with source citations.
- FastAPI `/ask` endpoint.

## 2026-10-15: Ingestion and retrieval

- Project setup: `.env` handling, switched to `uv` (`pyproject.toml`, `uv.lock`, `.python-version`).
- `scripts/download_edgar.py`: downloads 8-K Item 2.02 earnings press releases (Exhibit 99) for BLK, STT, TROW, IVZ, BEN, 2023–2025.
- `scripts/chunk_documents.py`: ~1,500-character chunks with 200-character overlap and a company/date header.
- `scripts/embed_chunks.py`: embeds chunks with `text-embedding-3-small` and stores them in Chroma (`press_releases`).
- `app/retrieval.py`: top-k similarity search with an optional ticker filter.

## 2026-10-14: Project start

- Created the repo and README with motivation, architecture and roadmap.
