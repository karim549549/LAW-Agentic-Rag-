import os

import psycopg
import pytest

from labour_law.extract import read_processed
from labour_law.load import DEFAULT_URL, load

TEST_DATABASE = "labour_law_test"


@pytest.fixture
def conn():
    admin_url = os.environ.get("DATABASE_URL", DEFAULT_URL)
    with psycopg.connect(admin_url, autocommit=True, connect_timeout=5) as admin:
        admin.execute(f"DROP DATABASE IF EXISTS {TEST_DATABASE}")
        admin.execute(f"CREATE DATABASE {TEST_DATABASE}")
        with psycopg.connect(admin_url, dbname=TEST_DATABASE) as connection:
            yield connection
        admin.execute(f"DROP DATABASE {TEST_DATABASE}")


def test_loading_twice_keeps_one_row_per_article(conn):
    articles = read_processed()
    load(conn, articles)
    load(conn, articles)
    counts = conn.execute("SELECT series, count(*) FROM articles GROUP BY series").fetchall()
    assert dict(counts) == {"promulgation": 13, "law": 298}


def test_original_text_is_kept(conn):
    articles = read_processed()
    load(conn, articles)
    stored = dict(((s, n), t) for s, n, t in conn.execute("SELECT series, number, text FROM articles"))
    assert stored == {(a.series, a.number): a.text for a in articles}


def test_reloading_replaces_changed_text(conn):
    articles = read_processed()
    load(conn, articles)
    conn.execute("UPDATE articles SET text = 'wrong' WHERE series = 'law' AND number = 131")
    load(conn, articles)
    text = conn.execute("SELECT text FROM articles WHERE series = 'law' AND number = 131").fetchone()[0]
    assert "(٨٥٪)" in text
