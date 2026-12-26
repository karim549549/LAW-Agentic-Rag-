"""Ask a chat model the evaluation questions through the real agent, and score what it does.

Usage: uv run --project api python eval/run.py --model qwen3:8b --split dev
"""

import argparse
import asyncio
import json
import os
import statistics
import time
from pathlib import Path

from psycopg_pool import ConnectionPool

from labour_law.agent import Agent, Message
from labour_law.load import DEFAULT_URL
from labour_law.ollama import ModelUnavailable, Ollama, Reply
from labour_law.search import Search

HERE = Path(__file__).parent
EXPECTED_EVENT = {"answer": "answer", "clarify": "question", "refuse": "not_covered"}


class Measured(Ollama):
    """The same client, remembering the largest prompt it sent."""

    largest_prompt = 0

    async def chat(self, messages: list[dict], tools: list[dict], strict: bool = False) -> Reply:
        reply = await super().chat(messages, tools, strict)
        self.largest_prompt = max(self.largest_prompt, reply.prompt_tokens)
        return reply


def is_correct(question: dict, outcome: str, cited: list[str]) -> bool:
    if outcome != EXPECTED_EVENT[question["kind"]]:
        return False
    return question["kind"] != "answer" or bool(set(cited) & set(question["expected_articles"]))


async def ask(agent: Agent, question: dict) -> dict:
    started, retrieved, last = time.perf_counter(), [], None
    try:
        async for event in agent.run([Message("user", question["question"])]):
            last = event
            retrieved += event.data.get("articles", []) if event.type == "status" else []
        outcome, data = last.type, last.data
    except ModelUnavailable as error:
        outcome, data = "error", {"text": str(error)}
    cited = [a["id"] for a in data.get("articles", [])]
    return {
        "id": question["id"], "kind": question["kind"], "language": question["language"], "question": question["question"],
        "expected_articles": question["expected_articles"], "outcome": outcome, "cited": cited,
        "found_expected": bool(set(retrieved) & set(question["expected_articles"])),
        "correct": is_correct(question, outcome, cited),
        "text": data.get("text") or [c["text"] for c in data.get("claims", [])],
        "seconds": round(time.perf_counter() - started, 1),
    }


async def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", required=True)
    parser.add_argument("--split", choices=["dev", "held_out"], required=True)
    parser.add_argument("--think", action="store_true", help="let the model reason before each step")
    parser.add_argument("--only", nargs="*", help="question ids, for a quick check")
    args = parser.parse_args()

    lines = (HERE / "questions.jsonl").read_text(encoding="utf-8").splitlines()
    questions = [q for q in map(json.loads, lines) if q["split"] == args.split and (not args.only or q["id"] in args.only)]
    model = Measured(args.model, think=args.think)
    with ConnectionPool(os.environ.get("DATABASE_URL", DEFAULT_URL), min_size=1, open=True) as pool:
        agent = Agent(model, Search(pool, model))
        await model.chat([{"role": "user", "content": "hi"}], [])  # load the model before timing anything
        model.largest_prompt = 0
        rows = []
        for question in questions:
            rows.append(await ask(agent, question))
            r = rows[-1]
            print("ok  " if r["correct"] else "MISS", r["id"], r["kind"], "->", r["outcome"], r["cited"], r["seconds"], flush=True)
    await model.close()

    def share(chosen: list[dict]) -> str:
        return f"{sum(r['correct'] for r in chosen)}/{len(chosen)}"

    summary = {
        "model": args.model, "thinking": args.think, "split": args.split, "correct": share(rows),
        **{kind: share([r for r in rows if r["kind"] == kind]) for kind in EXPECTED_EVENT},
        **{lang: share([r for r in rows if r["language"] == lang]) for lang in ("ar", "en")},
        "median_seconds": statistics.median(r["seconds"] for r in rows),
        "slowest_seconds": max(r["seconds"] for r in rows),
        "largest_prompt_tokens": model.largest_prompt,
    }
    print(json.dumps(summary, indent=2))
    if not args.only:
        name = f"{args.split}-{args.model.replace(':', '-')}{'-think' if args.think else ''}.json"
        report = json.dumps({"summary": summary, "questions": rows}, ensure_ascii=False, indent=1)
        (HERE / "results" / name).write_text(report + "\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    asyncio.run(main())
