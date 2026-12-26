# Chunks 2–8: Working Product Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** A working local product: search the labour law or ask about it, with every answer tied to its articles.

**Architecture:** FastAPI holds the search, the agent loop and the streaming API. Models sit behind two small interfaces, `ChatModel` and `Embedder`, both served by Ollama. Next.js calls FastAPI and shows three screens.

**Tech Stack:** FastAPI, httpx, psycopg 3, Ollama, BGE-M3, Next.js, TypeScript, Playwright

**Spec:** `docs/superpowers/specs/2026-12-26-labour-law-assistant-design.md`

**Execution:** native, in one session. The project owner delegated all choices on 2026-12-26 and reviews the end product.

## Global Constraints

- About 5.5 GB of GPU memory is free in practice, because other programs use the rest.
- At most five tool calls per turn, and one retry after a failed citation check.
- Article text in the interface comes from the database, never from the model.
- Arabic is right to left and English is left to right. Article text is always Arabic.
- Published numbers are the measured ones, with the size of the question set stated.
- No fonts, images, logos or text copied from the reference sites.

## Review Focus

- Empty, very long or non-legal questions: a clear reply, no crash.
- The model cites an article it never retrieved, or one that does not exist: rejected.
- Ollama or Postgres stops during an answer: an error with a retry button.
- The reader closes the page during an answer: the work on the server stops.
- Article numbers typed with Arabic or Western digits both open the article.

---

### Task 1 (chunk 3): Evaluation questions

**Files:** `eval/questions.jsonl`, `eval/README.md`, `api/tests/test_questions.py`

**Produces:** rows of `{id, split, language, kind, question, expected_articles, missing_fact, source_url}`; `kind` is `answer`, `clarify` or `refuse`; `split` is `dev` or `held_out`

- [x] Collect about 60 questions, of which 20 are `held_out`. Record a source link where a question comes from a public page, and mark written ones as `written`.
- [x] Test: identifiers are unique, every expected article exists, and both languages and all three kinds appear in both splits
- [x] State in the README who wrote and checked the labels

### Task 2 (chunk 2): Choose the chat model

**Files:** `api/src/labour_law/ollama.py`, `eval/run.py`, `eval/results/`

**Produces:** `ChatModel.chat(messages: list[dict], tools: list[dict]) -> Reply(text, tool_calls)`, `Embedder.embed(texts: list[str]) -> list[list[float]]`

- [x] Run the same dev questions through Qwen3 8B and Qwen3.5 4B (Qwen3.5 9B was dropped because it does not fit in the free GPU memory) with the real tool definitions
- [x] Measure valid tool calls, correct first action, and seconds per call; choose the model and record why

### Task 3 (chunk 4): Search

**Files:** `api/db/002_chunks.sql`, `api/src/labour_law/chunks.py`, `api/src/labour_law/search.py`, `eval/search_test.py`; tests beside them

**Produces:** `split_article(article: Article) -> list[str]`, `Search.find(query: str, limit: int = 6, mode: str = "hybrid") -> list[Hit]`, `Hit(series, number, chapter, text, score)`

- [x] Test: every chunk maps to its article; a long article splits only at numbered clauses; an exact article number returns that article first
- [x] Implement vector search, Arabic keyword search and reciprocal rank fusion
- [x] Compare vector, keyword, hybrid and hybrid with reranking on Recall@5 and mean reciprocal rank; keep the reranker only if it helps

### Task 4 (chunk 5): Agent loop

**Files:** `api/src/labour_law/agent.py`, `api/src/labour_law/prompts.py`; test `api/tests/test_agent.py`

**Produces:** `Agent.run(messages: list[Message]) -> AsyncIterator[Event]`, with events `status`, `question`, `answer`, `not_covered` and `error`

- [x] Test with a scripted model: answers with citations, asks a question, declines, rejects an unretrieved citation, retries once, stops after five tool calls
- [x] Implement the loop and the citation check

### Task 5 (chunk 6): API

**Files:** `api/src/labour_law/main.py`; test `api/tests/test_api.py`

**Produces:** `POST /chat` (server-sent events), `GET /search`, `GET /articles`, `GET /articles/{series}/{number}`, `GET /health`

- [x] Test each endpoint, including input limits, unknown articles and an unavailable model

### Task 6 (chunk 7): Web app

**Files:** `web/`

- [x] Study both reference sites and write `docs/design/visual-direction.md`: theme, type, layout and motion, with our own fonts and colours
- [x] Build the start, answer and browse screens in both languages
- [x] Check with Playwright: ask, open a citation, answer a follow-up, browse, switch language, phone size, keyboard use, error state

### Task 7 (chunk 8): Final evaluation and README

**Files:** `eval/run.py`, `eval/results/`, `README.md`

- [x] Run the held-out questions once, after all tuning is finished
- [x] Publish the results, known weaknesses, screenshots and run instructions
