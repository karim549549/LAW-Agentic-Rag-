"""Compare ways of finding the right article, on the development questions.

Usage: uv run --project api --with onnxruntime --with "tokenizers<1" --with huggingface_hub python eval/search_test.py [--rerank]
"""

import argparse
import asyncio
import json
import os
import time
from collections.abc import Awaitable, Callable
from pathlib import Path

from psycopg_pool import ConnectionPool

from labour_law.load import DEFAULT_URL
from labour_law.ollama import Ollama
from labour_law.search import Hit, Search

HERE = Path(__file__).parent
TOP = 5
RERANKED = 15  # hybrid results that the reranker reorders
RERANKER = "onnx-community/bge-reranker-v2-m3-ONNX"


class Reranker:
    def __init__(self):
        import onnxruntime
        from huggingface_hub import hf_hub_download
        from tokenizers import Tokenizer

        self._session = onnxruntime.InferenceSession(hf_hub_download(RERANKER, "onnx/model_quantized.onnx"))
        self._inputs = {i.name for i in self._session.get_inputs()}
        self._tokenizer = Tokenizer.from_file(hf_hub_download(RERANKER, "tokenizer.json"))
        self._tokenizer.enable_truncation(512, strategy="only_second")
        self._tokenizer.enable_padding(pad_id=1, pad_token="<pad>")

    def order(self, query: str, hits: list[Hit]) -> list[Hit]:
        import numpy

        encoded = self._tokenizer.encode_batch([(query, f"{h.chapter or ''}\n{h.text}") for h in hits])
        feed = {
            "input_ids": numpy.array([e.ids for e in encoded], dtype=numpy.int64),
            "attention_mask": numpy.array([e.attention_mask for e in encoded], dtype=numpy.int64),
        }
        scores = self._session.run(None, {k: v for k, v in feed.items() if k in self._inputs})[0].reshape(-1)
        return [hits[i] for i in (-scores).argsort()]


async def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--rerank", action="store_true")
    args = parser.parse_args()

    lines = (HERE / "questions.jsonl").read_text(encoding="utf-8").splitlines()
    questions = [q for q in map(json.loads, lines) if q["split"] == "dev" and q["expected_articles"]]
    ollama = Ollama(chat_model="")
    with ConnectionPool(os.environ.get("DATABASE_URL", DEFAULT_URL), min_size=1, open=True) as pool:
        search = Search(pool, ollama)

        def by(mode: str) -> Callable[[str], Awaitable[list[Hit]]]:
            return lambda q: search.find(q, limit=RERANKED, mode=mode)

        methods = {mode: by(mode) for mode in ("vector", "keyword", "hybrid")}
        if args.rerank:
            reranker = Reranker()

            async def reranked(query: str) -> list[Hit]:
                return reranker.order(query, await search.find(query, limit=RERANKED))

            methods["hybrid + reranker"] = reranked

        await search.find("تجربة")  # load the embedding model before timing
        print(f"{len(questions)} questions\n\n| Method | Recall@{TOP} | MRR | Mean seconds |\n|---|---|---|---|")
        misses = {}
        for name, find in methods.items():
            started, ranks = time.perf_counter(), []
            for q in questions:
                ids = [h.id for h in await find(q["question"])]
                ranks.append(next((i for i, found in enumerate(ids, 1) if found in q["expected_articles"]), None))
            seconds = (time.perf_counter() - started) / len(questions)
            recall = sum(r is not None and r <= TOP for r in ranks) / len(ranks)
            mrr = sum(1 / r for r in ranks if r) / len(ranks)
            print(f"| {name} | {recall:.0%} | {mrr:.2f} | {seconds:.2f} |", flush=True)
            misses[name] = [q["id"] for q, r in zip(questions, ranks, strict=True) if r is None or r > TOP]
        print()
        for name, ids in misses.items():
            print(f"- Missed by {name}: {', '.join(ids) or 'none'}")
    await ollama.close()


if __name__ == "__main__":
    asyncio.run(main())
