"""Write the parsed articles to the reviewed JSON file."""

import json
from dataclasses import asdict
from pathlib import Path

from labour_law.articles import Article, parse_articles
from labour_law.pdf_text import read_lines

ROOT = Path(__file__).resolve().parents[3]
SOURCE = ROOT / "data" / "raw" / "labour-law-14-2025.pdf"
PROCESSED = ROOT / "data" / "processed" / "labour-law-14-2025.json"


def to_json(articles: list[Article]) -> str:
    return json.dumps([asdict(a) for a in articles], ensure_ascii=False, indent=2) + "\n"


def read_processed(path: Path = PROCESSED) -> list[Article]:
    return [Article(**row) for row in json.loads(path.read_text(encoding="utf-8"))]


def main() -> None:
    articles = parse_articles(read_lines(SOURCE))
    PROCESSED.write_text(to_json(articles), encoding="utf-8", newline="\n")
    print(f"Wrote {len(articles)} articles to {PROCESSED}")


if __name__ == "__main__":
    main()
