# Madda: Egyptian Labour Law Assistant

Ask about Egypt's Labour Law 14 of 2025 in Arabic or English. Every answer cites the articles it relies on and shows their official text beside it. If the answer depends on something you have not said, it asks. If the law does not cover your question, it says so.

Everything runs on your own machine with open models. There is no paid API.

![An Arabic answer with the cited article beside it](docs/images/answer-ar.png)

<details>
<summary>More screens: a follow-up question, the start page, and a phone</summary>

![The assistant asks about the contract, then answers](docs/images/follow-up-en.png)
![Start page](docs/images/start-en.png)
<img src="docs/images/phone-ar.png" alt="An Arabic answer on a phone" width="300">

</details>

This project gives legal information, not legal advice.

## Results

Measured on 2026-12-26 with Qwen3.5 4B on a laptop RTX 5050 (8 GB). The held-out questions were run once, after all tuning had ended.

| | Development (40) | **Held out (20)** |
|---|---|---|
| Correct behaviour overall | 38 | **16** |
| Answers and cites an expected article | 24 of 24 | **9 of 12** |
| Asks for the missing fact | 6 of 8 | **3 of 4** |
| Declines what the law does not cover | 8 of 8 | **4 of 4** |
| Median time to answer | 4.5 s | **5.7 s** |

What these numbers do not show:

- **A right citation is not always a right answer.** Claude Code read the nine held-out answers that cite an expected article against the statute: seven were right, and two also contained a wrong or garbled statement. The development answers have similar mistakes. One example: article 129 grants double pay on top of the normal wage for working on a public holiday, and the assistant gave less.
- **The set is small, and no lawyer has checked it.** Claude Code wrote 57 of the 60 questions and set the expected articles. See [eval/README.md](eval/README.md).
- **Known weak spots:** questions where Arabic does not show whether the speaker is a man or a woman, everyday descriptions far from the legal wording, and yes-or-no questions phrased the opposite way to the article.

### What changed the score

| Step (development questions) | Model | Score |
|---|---|---|
| First version | Qwen3 8B | 23 / 40 |
| Always search with the user's own words first; clearer instructions | Qwen3 8B | 26 / 40 |
| Think before acting; force the tool format on retries | Qwen3 8B | 33 / 40 |
| Same, with a smaller and newer model | Qwen3.5 4B | 35 / 40 |
| Refined instructions | Qwen3.5 4B | **38 / 40** |

Without thinking, the 4B model also scored 35 and cited an expected article in all 24 answers, but reading them showed about five wrong ones. That is why thinking stays on.

Hybrid search and a reranker were built and tested too. Plain vector search was as good or better for this law, so the assistant uses that. See the [search comparison](eval/results/search.md).

## How it works

```text
Next.js  ──►  FastAPI  ──►  Agent loop  ──►  Qwen3.5 4B (Ollama)
(interface)   (all APIs)       │
                               ├─ search_articles ─► Postgres + pgvector, BGE-M3 embeddings
                               ├─ get_article ─────► Postgres
                               ├─ ask_user ────────► one question back to the reader
                               ├─ submit_answer ───► citation check ─► answer
                               └─ not_covered
```

- **The loop is about 70 lines of plain Python** in [agent.py](api/src/labour_law/agent.py), with no agent framework. It allows five lookups and two retries.
- **The citation check is code, not a prompt.** An answer that cites an article the model has not read is rejected. This proves the article is real and was read, not that it supports the claim.
- **Article text always comes from the database,** never from the model.
- **The law was extracted from the Official Gazette PDF,** whose text layer reverses some numbers (85% reads as 58%). [REVIEW.md](data/processed/REVIEW.md) describes how the 311 articles were rebuilt and checked.

## Run it

You need [Docker](https://www.docker.com/) and [Ollama](https://ollama.com/). A graphics card with 6 GB of free memory is recommended.

```bash
ollama pull bge-m3        # 1.2 GB, search
ollama pull qwen3.5:4b    # 3.4 GB, answers
docker compose up --build
```

Open http://127.0.0.1:3000. The first start takes a few minutes, because it builds the search index. The API documentation is at http://127.0.0.1:8000/docs.

On Linux, Ollama must accept connections from Docker: start it with `OLLAMA_HOST=0.0.0.0` and block port 11434 in your firewall.

## Develop

You also need [uv](https://docs.astral.sh/uv/) and Node.js 24.

```bash
docker compose up -d --wait db

cd api
uv sync
uv run python -m labour_law.index                 # load the law and build the index
uv run uvicorn labour_law.main:app --port 8000
uv run pytest

cd web                                            # in a second terminal
npm install
npm run build && npm start
npx playwright install chromium && npm run test:e2e
```

Run the evaluation from `api/`: `uv run python ../eval/run.py --model qwen3.5:4b --think --split dev`

| Folder | Contents |
|---|---|
| `api/` | FastAPI, agent loop, search, PDF extraction, tests |
| `web/` | Next.js interface in Arabic and English, browser tests |
| `data/` | The Gazette PDF and the extracted articles |
| `eval/` | Questions, evaluation scripts, every recorded run |
| `docs/` | [Design](docs/superpowers/specs/2026-12-26-labour-law-assistant-design.md), plans, visual direction |
