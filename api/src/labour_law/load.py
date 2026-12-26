"""Load the reviewed articles into Postgres. Running it again updates the same rows."""

import os
from dataclasses import asdict
from datetime import date
from pathlib import Path

import psycopg

from labour_law.articles import Article
from labour_law.extract import read_processed
from labour_law.normalise import normalise

SCHEMA = Path(__file__).resolve().parents[2] / "db" / "001_articles.sql"
DEFAULT_URL = "postgresql://labour_law:labour_law@127.0.0.1:5433/labour_law"  # local container only
LAW = "14/2025"
EFFECTIVE_DATE = date(2025, 9, 1)

COLUMNS = (
    "law", "series", "number", "book", "part", "chapter", "branch",
    "page_start", "page_end", "effective_date", "text", "search_text",
)
KEY = COLUMNS[:3]
UPSERT = f"""
    INSERT INTO articles ({", ".join(COLUMNS)})
    VALUES ({", ".join(f"%({c})s" for c in COLUMNS)})
    ON CONFLICT ({", ".join(KEY)}) DO UPDATE
    SET {", ".join(f"{c} = EXCLUDED.{c}" for c in COLUMNS if c not in KEY)}
"""


def load(conn: psycopg.Connection, articles: list[Article]) -> int:
    rows = [
        {
            **asdict(article),
            "law": LAW,
            "effective_date": EFFECTIVE_DATE,
            "search_text": normalise(article.text),
        }
        for article in articles
    ]
    with conn.transaction(), conn.cursor() as cursor:
        cursor.execute(SCHEMA.read_text(encoding="utf-8"))
        cursor.executemany(UPSERT, rows)
    return len(rows)


def main() -> None:
    with psycopg.connect(os.environ.get("DATABASE_URL", DEFAULT_URL)) as conn:
        print(f"Loaded {load(conn, read_processed())} articles")


if __name__ == "__main__":
    main()
