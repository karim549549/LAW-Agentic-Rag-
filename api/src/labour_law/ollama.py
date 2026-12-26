"""Chat and embedding models served by a local Ollama."""

import json
import os
from dataclasses import dataclass, field
from typing import Any, Protocol

import httpx

DEFAULT_URL = "http://127.0.0.1:11434"
CONTEXT_TOKENS = 8192


class ModelUnavailable(Exception):
    """The model server cannot be reached or returned an error."""


@dataclass(frozen=True)
class ToolCall:
    name: str
    arguments: dict[str, Any]


@dataclass(frozen=True)
class Reply:
    text: str
    tool_calls: list[ToolCall] = field(default_factory=list)
    prompt_tokens: int = 0


class ChatModel(Protocol):
    async def chat(self, messages: list[dict], tools: list[dict], strict: bool = False) -> Reply: ...


class Embedder(Protocol):
    async def embed(self, texts: list[str]) -> list[list[float]]: ...


class Ollama:
    def __init__(self, chat_model: str, embedding_model: str = "bge-m3", url: str | None = None, think: bool = False):
        self.chat_model = chat_model
        self.think = think
        self.embedding_model = embedding_model
        self._http = httpx.AsyncClient(
            base_url=url or os.environ.get("OLLAMA_URL", DEFAULT_URL),
            timeout=httpx.Timeout(180, connect=5),
        )

    async def chat(self, messages: list[dict], tools: list[dict], strict: bool = False) -> Reply:
        """Ask for the next step. With `strict`, the reply can only be a well-formed call to one of the tools."""
        body = await self._post("/api/chat", {
            "model": self.chat_model,
            "messages": messages,
            **({"format": _call_schema(tools)} if strict else {"tools": tools}),
            "stream": False,
            "think": self.think and not strict,
            "keep_alive": "30m",
            "options": {"temperature": 0, "seed": 1, "num_ctx": CONTEXT_TOKENS, "num_predict": 2500 if self.think else 1200},
        })
        message = body["message"]
        if strict:
            return _read_call(message.get("content") or "")
        calls = [
            ToolCall(c["function"]["name"], c["function"].get("arguments") or {})
            for c in message.get("tool_calls") or []
        ]
        return Reply(message.get("content") or "", calls, body.get("prompt_eval_count", 0))

    async def embed(self, texts: list[str]) -> list[list[float]]:
        body = await self._post("/api/embed", {
            "model": self.embedding_model,
            "input": texts,
            "keep_alive": "30m",
            "options": {"num_gpu": 0},  # leave the GPU memory to the chat model
        })
        return body["embeddings"]

    async def available(self) -> bool:
        try:
            response = await self._http.get("/api/tags", timeout=3)
            names = {m["name"].removesuffix(":latest") for m in response.json()["models"]}
        except (httpx.HTTPError, KeyError, ValueError):
            return False
        return {self.chat_model, self.embedding_model} <= names

    async def close(self) -> None:
        await self._http.aclose()

    async def _post(self, path: str, body: dict) -> dict:
        try:
            response = await self._http.post(path, json=body)
            response.raise_for_status()
            return response.json()
        except httpx.HTTPStatusError as error:
            raise ModelUnavailable(f"Ollama returned {error.response.status_code}: {error.response.text[:200]}") from error
        except (httpx.HTTPError, ValueError) as error:
            raise ModelUnavailable(f"Ollama is not reachable: {error!r}") from error


def _call_schema(tools: list[dict]) -> dict:
    return {"anyOf": [
        {
            "type": "object",
            "properties": {"tool": {"const": t["function"]["name"]}, "arguments": t["function"]["parameters"]},
            "required": ["tool", "arguments"],
        }
        for t in tools
    ]}


def _read_call(text: str) -> Reply:
    try:
        call = json.loads(text)
        return Reply("", [ToolCall(call["tool"], call["arguments"])])
    except (ValueError, KeyError, TypeError):  # for example, cut off at the length limit
        return Reply(text)
