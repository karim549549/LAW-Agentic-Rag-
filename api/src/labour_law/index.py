"""Build the search chunks and their embeddings."""

import asyncio
import os
import sys

import psycopg

from labour_law.chunks import split_article, text_to_embed
from labour_law.extract import read_processed
from labour_law.load import DEFAULT_URL, LAW, SCHEMA, load
from labour_law.normalise import normalise
from labour_law.ollama import Embedder, Ollama

CHUNKS_SCHEMA = SCHEMA.with_name("002_chunks.sql")
BATCH = 16


async def index(conn: psycopg.Connection, embedder: Embedder) -> int:
    articles = read_processed()
    pieces = [(a, i, text) for a in articles for i, text in enumerate(split_article(a))]
    texts = [text_to_embed(a, text) for a, _, text in pieces]
    vectors: list[list[float]] = []
    for start in range(0, len(texts), BATCH):
        vectors += await embedder.embed(texts[start : start + BATCH])
    load(conn, articles)
    with conn.transaction(), conn.cursor() as cursor:
        cursor.execute(CHUNKS_SCHEMA.read_text(encoding="utf-8"))
        cursor.execute("DELETE FROM chunks WHERE law = %s", (LAW,))
        cursor.executemany(
            """INSERT INTO chunks (law, series, number, position, text, keywords, embedding)
               VALUES (%s, %s, %s, %s, %s, to_tsvector('arabic', %s), %s::vector)""",
            [
                (LAW, a.series, a.number, i, text, normalise(embedded), str(vector))
                for (a, i, text), embedded, vector in zip(pieces, texts, vectors, strict=True)
            ],
        )
    return len(pieces)


def is_filled(conn: psycopg.Connection) -> bool:
    if conn.execute("SELECT to_regclass('chunks')").fetchone()[0] is None:
        return False
    return conn.execute("SELECT EXISTS (SELECT 1 FROM chunks WHERE law = %s)", (LAW,)).fetchone()[0]


async def main() -> None:
    ollama = Ollama(chat_model="")
    try:
        with psycopg.connect(os.environ.get("DATABASE_URL", DEFAULT_URL)) as conn:
            if "--if-empty" in sys.argv and is_filled(conn):
                print("The search index is already filled")
                return
            print(f"Indexed {await index(conn, ollama)} chunks")
    finally:
        await ollama.close()


if __name__ == "__main__":
    asyncio.run(main())
