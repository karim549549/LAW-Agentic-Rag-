"""Find articles by meaning, by keywords, or by number."""

import asyncio
import re
from dataclasses import dataclass

from psycopg.rows import class_row
from psycopg_pool import ConnectionPool

from labour_law.normalise import normalise
from labour_law.ollama import Embedder

CANDIDATES = 30  # chunks taken from each ranking before they are merged
RRF_K = 60  # standard constant for reciprocal rank fusion
MODES = {"hybrid": ("vector", "keyword"), "vector": ("vector",), "keyword": ("keyword",)}

ARTICLE_NUMBER = re.compile(r"^(?:(?:ال)?ماده|article|art\.?)?\s*\(?\s*(\d{1,3})\s*\)?$", re.IGNORECASE)
ARTICLE_MENTION = re.compile(r"(?:(?:ال)?ماده|\barticle|\bart\.?)\s*\(?\s*(\d{1,3})\b", re.IGNORECASE)

VECTOR_SQL = """
    SELECT series, number FROM chunks
    ORDER BY embedding <=> %(vector)s::vector LIMIT %(limit)s
"""
KEYWORD_SQL = """
    WITH query AS (
        SELECT string_agg(quote_literal(word), ' | ')::tsquery AS q
        FROM unnest(tsvector_to_array(to_tsvector('arabic', %(text)s))) AS word
    )
    SELECT series, number FROM chunks, query
    WHERE keywords @@ q
    ORDER BY ts_rank(keywords, q, 1) DESC, series, number LIMIT %(limit)s
"""
ARTICLE_SQL = """
    SELECT series, number, book, part, chapter, branch, text, page_start FROM articles
"""


@dataclass(frozen=True)
class Hit:
    series: str
    number: int
    book: str | None
    part: str | None
    chapter: str | None
    branch: str | None
    text: str
    page_start: int

    @property
    def id(self) -> str:
        return f"{self.series}:{self.number}"


class Search:
    def __init__(self, pool: ConnectionPool, embedder: Embedder):
        self._pool = pool
        self._embedder = embedder

    async def find(self, query: str, limit: int = 6, mode: str = "vector") -> list[Hit]:
        plain = normalise(query)
        if not plain:
            return []
        if match := ARTICLE_NUMBER.match(plain):
            exact = await self.article("law", int(match[1]))
            return [exact] if exact else []

        rankings = []
        if "vector" in MODES[mode]:
            [vector] = await self._embedder.embed([query])
            rankings.append(await self._ranking(VECTOR_SQL, {"vector": str(vector)}))
        if "keyword" in MODES[mode]:
            rankings.append(await self._ranking(KEYWORD_SQL, {"text": plain}))
        ids = fuse(rankings)
        if match := ARTICLE_MENTION.search(plain):
            mentioned = ("law", int(match[1]))
            ids = [mentioned, *(i for i in ids if i != mentioned)]
        return await asyncio.to_thread(self._articles, ids[:limit])

    async def article(self, series: str, number: int) -> Hit | None:
        found = await asyncio.to_thread(self._articles, [(series, number)])
        return found[0] if found else None

    async def contents(self) -> list[Hit]:
        def read():
            with self._pool.connection() as conn, conn.cursor(row_factory=class_row(Hit)) as cursor:
                return cursor.execute(ARTICLE_SQL + " ORDER BY series DESC, number").fetchall()

        return await asyncio.to_thread(read)

    async def _ranking(self, sql: str, params: dict) -> list[tuple[str, int]]:
        def read():
            with self._pool.connection() as conn:
                rows = conn.execute(sql, {**params, "limit": CANDIDATES}).fetchall()
            return list(dict.fromkeys(rows))  # best chunk of each article

        return await asyncio.to_thread(read)

    def _articles(self, ids: list[tuple[str, int]]) -> list[Hit]:
        if not ids:
            return []
        with self._pool.connection() as conn, conn.cursor(row_factory=class_row(Hit)) as cursor:
            rows = cursor.execute(
                ARTICLE_SQL + " WHERE (series, number) IN (SELECT * FROM unnest(%s::text[], %s::int[]))",
                ([s for s, _ in ids], [n for _, n in ids]),
            ).fetchall()
        by_id = {(row.series, row.number): row for row in rows}
        return [by_id[i] for i in ids if i in by_id]


def fuse(rankings: list[list[tuple[str, int]]]) -> list[tuple[str, int]]:
    """Reciprocal rank fusion: articles that rank well in several lists come first."""
    scores: dict[tuple[str, int], float] = {}
    for ranking in rankings:
        for rank, item in enumerate(ranking, start=1):
            scores[item] = scores.get(item, 0) + 1 / (RRF_K + rank)
    return sorted(scores, key=lambda item: -scores[item])
