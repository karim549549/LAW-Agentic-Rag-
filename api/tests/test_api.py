import os

import psycopg
import pytest
from fastapi.testclient import TestClient

from labour_law import main
from labour_law.agent import Event
from labour_law.extract import read_processed
from labour_law.index import index
from labour_law.load import DEFAULT_URL
from labour_law.ollama import ModelUnavailable

DATABASE = "labour_law_api_test"


class FakeEmbedder:
    """Gives every text the same vector, so these tests rank by keywords and numbers only."""

    async def embed(self, texts):
        return [[1.0] + [0.0] * 1023 for _ in texts]


@pytest.fixture(scope="module")
def database():
    admin_url = os.environ.get("DATABASE_URL", DEFAULT_URL)
    with psycopg.connect(admin_url, autocommit=True, connect_timeout=5) as admin:
        admin.execute(f"DROP DATABASE IF EXISTS {DATABASE}")
        admin.execute(f"CREATE DATABASE {DATABASE}")
        yield admin_url.rsplit("/", 1)[0] + "/" + DATABASE
        admin.execute(f"DROP DATABASE {DATABASE} WITH (FORCE)")


@pytest.fixture
def client(database, monkeypatch):
    import asyncio

    with psycopg.connect(database) as conn:
        asyncio.run(index(conn, FakeEmbedder()))
    monkeypatch.setenv("DATABASE_URL", database)
    with TestClient(main.app) as client:
        client.app.state.search._embedder = FakeEmbedder()
        yield client


class FakeAgent:
    def __init__(self, *events, error=None):
        self.events, self.error = events, error

    async def run(self, messages):
        for event in self.events:
            yield event
        if self.error:
            raise self.error


def ask(client, *contents):
    roles = ["user", "assistant"] * 10
    return client.post("/chat", json={"messages": [{"role": r, "content": c} for r, c in zip(roles, contents)]})


def test_article(client):
    body = client.get("/articles/law/131").json()
    assert "(٨٥٪)" in body["text"] and body["page"] == 56
    assert client.get("/articles/law/299").status_code == 404
    assert client.get("/articles/other/1").status_code == 422


def test_contents_lists_everything(client):
    assert len(client.get("/articles").json()) == len(read_processed())


@pytest.mark.parametrize("query", ["131", "١٣١", "المادة 131", "مادة (١٣١)", "Article 131"])
def test_article_number_opens_that_article(client, query):
    assert [a["id"] for a in client.get("/search", params={"q": query}).json()] == ["law:131"]


def test_keyword_search(client):
    ids = [a["id"] for a in client.get("/search", params={"q": "فترة الاختبار"}).json()]
    assert "law:90" in ids


@pytest.mark.parametrize("query", ["'", "a & | !", "؟؟؟", "%", "ـ"])
def test_odd_queries_do_not_fail(client, query):
    assert client.get("/search", params={"q": query}).status_code == 200


def test_chat_streams_events(client):
    client.app.state.agent = FakeAgent(Event("status", {"step": "read"}), Event("question", {"text": "كم؟"}))
    response = ask(client, "سؤال")
    assert response.headers["content-type"].startswith("text/event-stream")
    assert response.text == 'event: status\ndata: {"step": "read"}\n\nevent: question\ndata: {"text": "كم؟"}\n\n'


def test_model_failure_is_reported_and_the_next_question_works(client):
    client.app.state.agent = FakeAgent(error=ModelUnavailable("down"))
    assert '"unavailable"' in ask(client, "سؤال").text
    client.app.state.agent = FakeAgent(Event("not_covered", {"text": "لا"}))
    assert "not_covered" in ask(client, "سؤال").text


def test_unexpected_failure_hides_details(client):
    client.app.state.agent = FakeAgent(error=RuntimeError("secret path"))
    text = ask(client, "سؤال").text
    assert '"failed"' in text and "secret" not in text


def test_bad_questions_are_refused(client):
    assert ask(client, "").status_code == 422
    assert ask(client, "   ").status_code == 422
    assert ask(client, "س" * 2001).status_code == 422
    assert ask(client, "سؤال", "إجابة").status_code == 422
    assert client.post("/chat", json={"messages": []}).status_code == 422


def test_only_the_web_app_may_ask_from_a_browser(client):
    client.app.state.agent = FakeAgent(Event("not_covered", {"text": "x"}))
    preflight = {"Access-Control-Request-Method": "POST", "Access-Control-Request-Headers": "content-type"}
    ours = client.options("/chat", headers={"Origin": "http://127.0.0.1:3000", **preflight})
    other = client.options("/chat", headers={"Origin": "https://example.com", **preflight})
    assert ours.headers["access-control-allow-origin"] == "http://127.0.0.1:3000"
    assert other.status_code == 400
    # A browser sends plain text to any site without asking first, so it must not be read as JSON.
    body = '{"messages": [{"role": "user", "content": "hi"}]}'
    assert client.post("/chat", content=body, headers={"Content-Type": "text/plain"}).status_code == 422
