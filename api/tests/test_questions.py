import json

from conftest import ROOT

ROWS = [json.loads(l) for l in (ROOT / "eval" / "questions.jsonl").read_text(encoding="utf-8").splitlines()]


def test_identifiers_and_questions_are_unique():
    assert len({r["id"] for r in ROWS}) == len({r["question"] for r in ROWS}) == len(ROWS) == 60


def test_expected_articles_exist(articles):
    known = {f"{a.series}:{a.number}" for a in articles}
    for row in ROWS:
        assert set(row["expected_articles"]) <= known, row["id"]
        assert bool(row["expected_articles"]) == (row["kind"] == "answer"), row["id"]


def test_each_split_covers_both_languages_and_all_kinds():
    for split in ("dev", "held_out"):
        pairs = {(r["language"], r["kind"]) for r in ROWS if r["split"] == split}
        assert len(pairs) == 6, split
