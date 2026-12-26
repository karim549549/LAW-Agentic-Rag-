"""HTTP API."""

import asyncio
import json
import logging
import os
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Annotated, Literal

import psycopg
from fastapi import FastAPI, HTTPException, Path, Query, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, StreamingResponse
from psycopg_pool import ConnectionPool, PoolTimeout
from pydantic import BaseModel, Field

from labour_law.agent import Agent, Event, Message, as_dict
from labour_law.load import DEFAULT_URL
from labour_law.ollama import ModelUnavailable, Ollama
from labour_law.search import Search

CHAT_MODEL = os.environ.get("CHAT_MODEL", "qwen3.5:4b")
THINK = os.environ.get("CHAT_THINK", "true").lower() == "true"  # slower, but far fewer wrong answers
WEB_ORIGINS = os.environ.get("WEB_ORIGINS", "http://127.0.0.1:3000,http://localhost:3000").split(",")
TURN_TIMEOUT = 240  # seconds
UNAVAILABLE = (ModelUnavailable, psycopg.OperationalError, PoolTimeout)

log = logging.getLogger(__name__)


class ChatMessage(BaseModel):
    role: Literal["user", "assistant"]
    content: str = Field(min_length=1, max_length=2000, pattern=r"\S")


class ChatRequest(BaseModel):
    messages: list[ChatMessage] = Field(min_length=1, max_length=20)


@asynccontextmanager
async def lifespan(app: FastAPI):
    ollama = Ollama(CHAT_MODEL, think=THINK)
    url = os.environ.get("DATABASE_URL", DEFAULT_URL)
    pool = ConnectionPool(url, min_size=0, max_size=8, timeout=5, open=True, check=ConnectionPool.check_connection)
    app.state.pool = pool
    app.state.ollama = ollama
    app.state.search = Search(pool, ollama)
    app.state.agent = Agent(ollama, app.state.search)
    app.state.busy = asyncio.Lock()  # one GPU, so one answer at a time
    yield
    await ollama.close()
    pool.close()


app = FastAPI(title="Egyptian Labour Law Assistant", lifespan=lifespan)
# Only our web app may call this from a browser. FastAPI also refuses bodies that are not sent as JSON,
# so another site cannot avoid this check by posting a plain form.
app.add_middleware(CORSMiddleware, allow_origins=WEB_ORIGINS, allow_methods=["GET", "POST"], allow_headers=["Content-Type"])


async def unavailable(request: Request, error: Exception) -> JSONResponse:
    log.warning("Service unavailable: %r", error)
    return JSONResponse({"detail": "unavailable"}, status_code=503)


for error_type in UNAVAILABLE:
    app.add_exception_handler(error_type, unavailable)


@app.post("/chat")
async def chat(body: ChatRequest, request: Request) -> StreamingResponse:
    if body.messages[-1].role != "user":
        raise HTTPException(422, "The last message must come from the user")
    messages = [Message(m.role, m.content) for m in body.messages]
    events = _answer(request.app.state.agent, request.app.state.busy, messages)
    return StreamingResponse(events, media_type="text/event-stream", headers={"Cache-Control": "no-cache"})


async def _answer(agent: Agent, busy: asyncio.Lock, messages: list[Message]) -> AsyncIterator[str]:
    try:
        async with asyncio.timeout(TURN_TIMEOUT):
            if busy.locked():
                yield _sse(Event("status", {"step": "waiting"}))
            async with busy:
                async for event in agent.run(messages):
                    yield _sse(event)
    except TimeoutError:
        yield 'event: error\ndata: {"code": "timeout"}\n\n'
    except UNAVAILABLE as error:
        log.warning("Answer failed: %r", error)
        yield 'event: error\ndata: {"code": "unavailable"}\n\n'
    except Exception:
        log.exception("Answer failed")
        yield 'event: error\ndata: {"code": "failed"}\n\n'


def _sse(event: Event) -> str:
    return f"event: {event.type}\ndata: {json.dumps(event.data, ensure_ascii=False)}\n\n"


@app.get("/search")
async def search(request: Request, q: Annotated[str, Query(min_length=1, max_length=300)]) -> list[dict]:
    return [as_dict(hit) for hit in await request.app.state.search.find(q, limit=10, mode="hybrid")]


@app.get("/articles")
async def contents(request: Request) -> list[dict]:
    return [as_dict(hit) for hit in await request.app.state.search.contents()]


@app.get("/articles/{series}/{number}")
async def article(
    request: Request, series: Literal["law", "promulgation"], number: Annotated[int, Path(ge=1, le=999)]
) -> dict:
    hit = await request.app.state.search.article(series, number)
    if not hit:
        raise HTTPException(404, "No such article")
    return as_dict(hit)


@app.get("/health")
async def health(request: Request) -> JSONResponse:
    def database_ready() -> bool:
        try:
            with request.app.state.pool.connection(timeout=3) as conn:
                return conn.execute("SELECT count(*) FROM chunks").fetchone()[0] > 0
        except (psycopg.Error, PoolTimeout):
            return False

    status = {"database": await asyncio.to_thread(database_ready), "models": await request.app.state.ollama.available()}
    return JSONResponse(status, status_code=200 if all(status.values()) else 503)
