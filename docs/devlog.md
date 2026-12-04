# Dev log

A running log of progress, decisions and open issues. Newest entries first.

## 2026-12-04: FastAPI `/ask` endpoint and dashboard page

**What:** Built the frontend from the dashboard mockup and the backend it needs.
- `app/main.py`: FastAPI app. `POST /ask` takes `{"question", "ticker" (optional), "k" (default 5)}` and returns `answer()`'s `{"answer", "sources"}`. `GET /` serves the page. It's a plain `def`, not `async def`, so the slow OpenAI call runs in a separate thread.
- `app/static/index.html`: plain HTML/CSS/JS, no framework. A header; data coverage cards (BLK 5, others 12 releases); quality metric tiles with `[X%] → [Y%]` placeholders until the eval exists; and a floating chat, open by default, with 3 example questions and a company dropdown. The chat sends the question with `fetch` to `POST /ask` and shows the answer with each `[n]` as a link, plus one clickable source card per cited source. The answer is inserted as plain text (`textContent`), never as HTML.

**Command:** `uv run uvicorn app.main:app --reload`, then open http://localhost:8000 (the API test page is at http://localhost:8000/docs).

**Test:** ✅ `GET /` returns the page. `POST /ask` with "What were State Street's total revenues in Q3 2024?" and ticker `STT` returned "$3,259 million [2]", citing the Q3 2025 release (filed 2025-10-17), which shows Q3 2024 as its prior-year comparison. An empty body returns 422.

**Notes:**
- Coverage numbers are written into the HTML by hand; they need updating if the data changes.
- Source cards show the SEC company name (e.g. "STATE STREET CORP").
- Answers still have the units problem from the generation test; the page shows whatever `answer()` returns.

**Next:** Eval, then put real numbers into the metric tiles.

## 2026-12-04: Generation — first version and test

**What:** Built `app/generation.py`: retrieve top-k chunks → build a numbered context → ask `gpt-4o-mini` (temperature 0) → map the `[n]` citations back to chunk URLs. The system prompt says: answer only from the sources, cite every fact, match the company and period asked about, reply exactly "I can't find this in the press releases." if the answer isn't there, and take units only from the source.

**Command:** `uv run python -m app.generation "question"`

**Results:** ⚠️ Partly works
| Question | Answer | Verdict |
|---|---|---|
| What were BlackRock's net inflows? | "$83 million" (Q1 2025) and "$46 million" (Q2 2025) [1][2] | ❌ Correct numbers and citations, wrong unit: long-term net flows were **$83 billion** and **$46 billion** |
| What was T. Rowe Price's net revenue in Q2 2025? | "I can't find this in the press releases." | ⚠️ Safe, but unanswered: refused rather than use the Q1 2023 figure that ranked higher |
| What is BlackRock's CEO's favorite color? | "I can't find this in the press releases." | ✅ Correct refusal |

**Problem:** BlackRock's summary table has two column headers side by side, "(in millions, except per share data)" and "(in billions)". Converting the HTML to text puts both on one line, and the model takes "millions". Added a prompt rule (take units only from the source; if mixed unit labels make a unit unclear, say so). Re-ran the tests: **no change**, because the model doesn't notice the ambiguity. Prompt rules alone can't fix this. The rule is still worth keeping for other questions, but the real fix is keeping the table structure when the HTML is turned into text.

**Lesson:** A correct citation doesn't guarantee a correct answer. The faithfulness check has to compare numbers *and units* against the source.

**Next:**
- Table handling: keep table structure (rows, columns, unit headers) when converting HTML to text. The real fix for the unit problem.
- Quarter metadata and filter, so period questions retrieve the right release.
- Small eval set of questions with known answers (including units) to measure generation before and after these fixes.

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
