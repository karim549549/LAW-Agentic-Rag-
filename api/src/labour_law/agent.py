"""The agent loop: the model picks tools, and this code enforces the limits and checks citations."""

import re
from collections.abc import AsyncIterator
from dataclasses import dataclass, field
from typing import Any, Literal, Protocol

from labour_law.normalise import normalise
from labour_law.ollama import ChatModel, ToolCall
from labour_law.prompts import LANGUAGES, SYSTEM, TOOLS
from labour_law.search import Hit

MAX_LOOKUPS = 5
MAX_REJECTIONS = 2
HITS_PER_SEARCH = 5
MAX_FIRST_QUERY = 600  # characters
MAX_CHARS_PER_ARTICLE = 1800

ARTICLE_ID = re.compile(r"(P)?\s*(\d{1,3})", re.IGNORECASE)


@dataclass(frozen=True)
class Message:
    role: Literal["user", "assistant"]
    content: str


@dataclass(frozen=True)
class Event:
    type: Literal["status", "question", "answer", "not_covered", "unsupported"]
    data: dict[str, Any] = field(default_factory=dict)


class ArticleSource(Protocol):
    async def find(self, query: str, limit: int = ...) -> list[Hit]: ...
    async def article(self, series: str, number: int) -> Hit | None: ...


class Agent:
    def __init__(self, model: ChatModel, articles: ArticleSource):
        self._model = model
        self._articles = articles

    async def run(self, messages: list[Message]) -> AsyncIterator[Event]:
        language = language_of(messages[-1].content)
        history: list[dict] = [
            {"role": "system", "content": SYSTEM.format(language=LANGUAGES[language])},
            *({"role": m.role, "content": m.content} for m in messages),
        ]
        lookups, rejections = 1, 0  # the search below is the first lookup

        # Always search with the user's own words first: small models often rewrite them into worse queries.
        # A follow-up such as "12 years" means little alone, so earlier questions are included.
        asked = " ".join(m.content for m in messages if m.role == "user")[-MAX_FIRST_QUERY:]
        first = ToolCall("search_articles", {"query": asked})
        yield Event("status", {"step": "search_articles", "detail": messages[-1].content[:200]})
        hits = await self._articles.find(asked, limit=HITS_PER_SEARCH)
        seen = {short_id(h): h for h in hits}
        history += _exchange(first, _show(hits, {}))
        if hits:
            yield Event("status", {"step": "read", "articles": [h.id for h in hits]})

        while True:
            # Small models sometimes write a tool call as plain text, so retries enforce the format.
            reply = await self._model.chat(history, TOOLS, strict=rejections > 0)
            call = reply.tool_calls[0] if reply.tool_calls else None
            problem = None

            if call and call.name in ("search_articles", "get_article"):
                if lookups < MAX_LOOKUPS:
                    lookups += 1
                    yield Event("status", {"step": call.name, "detail": _lookup_text(call)})
                    hits = await self._look_up(call)
                    result = _show(hits, seen)
                    seen |= {short_id(h): h for h in hits}
                    history += _exchange(call, result)
                    if hits:
                        yield Event("status", {"step": "read", "articles": [h.id for h in hits]})
                    continue
                problem = "No lookups are left. Finish now with submit_answer, ask_user or not_covered."
            elif call and call.name == "ask_user" and _text(call, "question"):
                yield Event("question", {"text": _text(call, "question")})
                return
            elif call and call.name == "not_covered":
                yield Event("not_covered", {"text": _text(call, "reason")})
                return
            elif call and call.name == "submit_answer":
                claims, problem = check_claims(call.arguments.get("claims"), seen)
                if not problem:
                    cited = dict.fromkeys(i for claim in claims for i in claim["articles"])
                    yield Event("answer", {
                        "claims": [{**c, "articles": [seen[i].id for i in c["articles"]]} for c in claims],
                        "articles": [as_dict(seen[i]) for i in cited],
                    })
                    return
            else:
                problem = 'Reply with exactly one tool call as JSON: {"tool": name, "arguments": {...}}'

            if rejections == MAX_REJECTIONS:
                yield Event("unsupported")
                return
            rejections += 1
            yield Event("status", {"step": "recheck"})
            history += _exchange(call, problem) if call else [
                {"role": "assistant", "content": reply.text},
                {"role": "user", "content": problem},
            ]

    async def _look_up(self, call: ToolCall) -> list[Hit]:
        if call.name == "search_articles":
            return await self._articles.find(_text(call, "query"), limit=HITS_PER_SEARCH)
        match = ARTICLE_ID.search(normalise(_text(call, "article")))
        if not match:
            return []
        hit = await self._articles.article("promulgation" if match[1] else "law", int(match[2]))
        return [hit] if hit else []


def check_claims(raw: Any, seen: dict[str, Hit]) -> tuple[list[dict], str | None]:
    """Return clean claims, or the reason they cannot be shown."""
    claims = []
    for item in raw if isinstance(raw, list) else []:
        text = str(item.get("text") or "").strip() if isinstance(item, dict) else ""
        if not text:
            continue
        cited = item.get("articles")
        given = cited if isinstance(cited, list) else [cited]
        ids = [_clean_id(i) for i in given]
        unknown = [str(g) for g, i in zip(given, ids, strict=True) if i not in seen]
        if unknown or not ids:
            return [], (
                f"Rejected: the claim '{text[:80]}' cites {', '.join(unknown) or 'nothing'}, which is not an article you have read. "
                f"You have read: {', '.join(seen) or 'nothing'}. Cite only those, or search again."
            )
        claims.append({"text": text, "articles": list(dict.fromkeys(ids))})
    return (claims, None) if claims else ([], "Rejected: give at least one claim with text and articles.")


def language_of(text: str) -> str:
    arabic = len(re.findall("[\u0621-\u064a]", text))
    latin = len(re.findall("[A-Za-z]", text))
    return "en" if latin > arabic else "ar"


def short_id(hit: Hit) -> str:
    return f"P{hit.number}" if hit.series == "promulgation" else str(hit.number)


def as_dict(hit: Hit) -> dict:
    return {
        "id": hit.id, "series": hit.series, "number": hit.number,
        "book": hit.book, "part": hit.part, "chapter": hit.chapter, "branch": hit.branch,
        "text": hit.text, "page": hit.page_start,
    }


def _clean_id(value: Any) -> str:
    match = ARTICLE_ID.search(normalise(str(value or "")))
    return f"{'P' if match[1] else ''}{int(match[2])}" if match else ""


def _text(call: ToolCall, name: str) -> str:
    return str(call.arguments.get(name) or "").strip()


def _lookup_text(call: ToolCall) -> str:
    return _text(call, "query") or _text(call, "article")


def _exchange(call: ToolCall, result: str) -> list[dict]:
    return [
        {"role": "assistant", "content": "", "tool_calls": [{"function": {"name": call.name, "arguments": call.arguments}}]},
        {"role": "tool", "tool_name": call.name, "content": result},
    ]


def _show(hits: list[Hit], seen: dict[str, Hit]) -> str:
    """Articles as the model reads them. Ones it already has are not repeated, to save context."""
    if not hits:
        return "Nothing found."
    return "\n\n".join(
        f"[id {short_id(h)}] already shown above"
        if short_id(h) in seen
        else f"[id {short_id(h)}] {h.chapter or h.part or h.book or 'مواد الإصدار'}\n{h.text[:MAX_CHARS_PER_ARTICLE]}"
        for h in hits
    )
