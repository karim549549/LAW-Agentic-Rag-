# Egyptian Labour Law Assistant: design

Status: approved 2026-12-26. Date: 2026-12-26.

## What we are building

A web platform for searching Egyptian labour law and asking questions about it. It is built around one search box, like an AI search engine, and is not a messaging-style chat. It answers questions about Egyptian labour law in Arabic or English. Each answer shows the exact article it relies on. If the answer depends on something the person has not said, the assistant asks. If the law it holds does not cover the question, it says so.

Example:

> **User:** My employer ended my contract. What am I owed?
>
> **Assistant:** Is your contract for a fixed period or open-ended, and how long have you worked there?

The project is a public portfolio piece. It has to work, be measured honestly, and be explainable line by line.

## Goals

1. Every legal claim in an answer cites at least one article, and the reader can open that article's full Arabic text beside the answer.
2. Article text shown to the user comes from the database, never from the model.
3. The assistant asks for a missing fact when that fact changes the answer.
4. Retrieval and answer quality are measured on a fixed question set, with results published in the README.
5. The whole system runs locally with open models and no paid services.

## Not in the first version

- Labour Law 12 of 2003, ministerial decrees, social insurance law and court rulings
- Calculating amounts owed
- User accounts, saved history, document upload
- Fine-tuning a model

The assistant gives legal information, not legal advice, and the interface says so.

## Constraints

- **Hardware:** 8 GB GPU memory, about 24 GB RAM. This suits a chat model of roughly 8B parameters at 4-bit precision.
- **Law:** Labour Law 14 of 2025, in force from 1 September 2025, replacing Law 12 of 2003.
- **Source text:** the Official Gazette PDF (issue 18 supplement, 3 May 2025, 112 pages) from the Ministry of Labour, stored in `data/raw/`. Plain text extraction reverses some numbers: page 57 prints 85% and 75% but extracts as 58% and 57%. Extraction must correct this and be checked against the page images. The Arabic Wikisource copy is not a source, because it shortens some articles and lacks others.
- **Two numbering series:** the promulgation articles (First, Second, …) are separate from the numbered articles of the law. Each article needs both a series and a number.

## Approaches considered

| Approach | Benefit | Cost |
|---|---|---|
| Fixed pipeline: search, then answer | Simplest and fastest | Cannot search again or choose to ask a question, so it is not agentic |
| **Small agent loop written by us (chosen)** | Every step is visible, testable and easy to explain; limits are enforced in code | We write the loop and its state handling |
| Agent framework such as LangGraph | Ready-made state and tracing | More to learn and debug, and it hides the part this project is meant to show |

The project owner fixed FastAPI and Next.js and left the other technical choices to the builder.

## How it works

```text
Next.js  ──►  FastAPI  ──►  Agent loop  ──►  Chat model (Ollama)
                               │
                               ├─ search_articles ─► Postgres: vector search
                               ├─ get_article ─────► Postgres
                               ├─ ask_user
                               ├─ submit_answer ───► citation check
                               └─ not_covered
```

1. FastAPI receives the question and recent conversation.
2. The model chooses one of the five tools. The loop allows at most five lookups.
3. The code first searches with the user's own words. `search_articles` then lets the model search again. Both use vector search, because keyword search and reranking did not help in the [comparison](../../../eval/results/search.md).
4. `ask_user` ends the turn with one question.
5. `submit_answer` returns claims, each with article identifiers. `not_covered` ends the turn by saying the law does not settle the question.
6. The citation check rejects any article that was not retrieved in this conversation. The model gets two retries, then the assistant says it could not give a supported answer.
7. Progress and the final answer stream to the browser.

The citation check proves that an article is real and was retrieved. It does not prove that the article supports the claim. The evaluation measures that separately.

### Components

| Part | Choice |
|---|---|
| Front end | Next.js, TypeScript, right-to-left and left-to-right layouts |
| Back end | Python, FastAPI, managed with uv |
| Database | PostgreSQL with pgvector |
| Chat model | Qwen3.5 4B through Ollama, with thinking on. It beat Qwen3 8B in the chunk 2 test |
| Embeddings | BGE-M3 |
| Reranker | None. BGE-reranker-v2-m3 was tested and left out: no gain in Recall@5, 3 seconds slower |

Chat and embedding providers sit behind small interfaces, so a hosted demo can use different ones.

### Data

- **articles:** law, series, number, book/part/chapter, Arabic text, effective date, source page
- **chunks:** article, text, normalised Arabic text for keyword search, embedding

One article is one chunk unless it is too long. Long articles split at numbered clauses, and every piece still cites its article. The original text is stored unchanged; normalisation applies only to the search copy.

### API

- `POST /chat`: streams `status`, `question`, `answer`, `not_covered`, `unsupported` and `error` events
- `GET /articles/{series}/{number}`: one article
- `GET /articles`: every article, in order
- `GET /search?q=`: matching articles
- `GET /health`

### When something fails

- **Model or database unavailable:** a clear error with a retry button, never an answer without sources.
- **Nothing relevant found:** the assistant says the loaded law does not cover it.
- **Instructions hidden in a question:** the model has only the five tools, and all of them are read-only.

## Front end

The project owner confirmed both references on 2026-12-26 and asked for them to be combined. Any different reference needs their confirmation before its theme, fonts, layout or animations are extracted. We follow their patterns and do not copy their branding or assets:

- **[Perplexity](https://www.perplexity.ai):** how it works. A start page with one large search box, then an answer page with its sources.
- **[Harvey](https://www.harvey.ai):** how it looks. A modern legal product with serif headings, a warm off-white background and near-black accents.

```text
Start page                         Answer page
┌───────────────────────────┐      ┌─────────────────┬────────────────┐
│                           │      │ Your question   │ Article 000    │
│   What do you want to     │      │ [source][source]│ Book › Chapter │
│   know about labour law?  │  ──► │ Answer … [000]  │ Full Arabic    │
│   [ search or ask…     ]  │      │ [ follow-up… ]  │ text           │
│   example  example        │      │                 │ ‹ prev  next › │
└───────────────────────────┘      └─────────────────┴────────────────┘
```

Three screens: start, answer, and a browsable contents tree of the law. Typing an article number opens that article directly.

The side panel is our addition. On a phone it opens as a sheet over the answer.

## Evaluation

- About 60 questions, in Arabic and English, written by Claude Code in the style of everyday questions, with three taken from public pages.
- The mix covers directly answerable questions, questions missing a fact, and questions the law does not cover.
- Claude Code set the expected articles from the Gazette text. A check by a person is still open, and the published results say so.
- 20 questions are held back and used only for final results.

| Measure | What it tells us |
|---|---|
| Recall@5 and mean reciprocal rank | Whether search finds the right article |
| Expected article cited | Whether the answer rests on the right article |
| Citation support, judged by a person | Whether the cited article backs the claim (not done yet) |
| Clarification accuracy | Whether it asks when it should, and only then |
| Refusal accuracy | Whether it declines uncovered questions |
| Response time | Whether it is usable |

We compare vector only, keyword only, hybrid, and hybrid with reranking. Targets are set after the first baseline. Published numbers are whatever we measure.

## Repository and hosting

One repository holds both parts: `web/`, `api/`, `eval/`, `data/` and `docs/`. Docker Compose runs it locally.

A free live demo looks possible without splitting the repository, but is optional:

| Part | Free option | Limit |
|---|---|---|
| Next.js and FastAPI | Vercel Hobby | FastAPI runs as a function, so no models can run inside it |
| Database | Neon | 1 GB per project; includes pgvector |
| Models | Cloudflare Workers AI | 10,000 units a day, roughly 12 questions with Qwen3.8 27B by our estimate |

The estimate assumes 12,000 input and 1,200 output tokens per question. Hosted models differ from the local ones, so the demo needs its own evaluation run. The demo also needs a rate limit and a clear "daily limit reached" message.

Not suitable: Hugging Face now needs a paid plan for Docker Spaces. Render's free service has 512 MB of memory, sleeps after 15 minutes, and deletes free databases after 30 days plus a grace period.

## Build order

Each chunk is tested, reviewed and committed before the next starts.

| # | Chunk | Done when |
|---|---|---|
| 1 | Law text into the database | All 298 articles and the promulgation articles are present, with none shortened; every number is checked against the page images, and a random sample of full articles matches the Gazette |
| 2 | Model test | The chat model is chosen from measured Arabic tool-calling results on this GPU |
| 3 | Evaluation set | Questions and expected articles are in place, and who checked them is stated |
| 4 | Search | The four search setups are compared on the evaluation set |
| 5 | Agent loop | It answers, asks and declines correctly in tests; invented citations are rejected |
| 6 | API | Streaming, article endpoints and failure cases work |
| 7 | Front end | Search, answer and article screens work in both languages, on desktop and phone |
| 8 | Final evaluation and README | Held-back results are published with known weaknesses |
| 9 | Live demo (optional) | The hosted version passes its own evaluation run |

## Needed from the project owner

A check of the expected articles in the evaluation set, ideally with someone who knows labour law.
