from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
PDF = ROOT / "data" / "raw" / "labour-law-14-2025.pdf"
PROCESSED = ROOT / "data" / "processed" / "labour-law-14-2025.json"


@pytest.fixture(scope="session")
def lines():
    from labour_law.pdf_text import read_lines

    return read_lines(PDF)


@pytest.fixture(scope="session")
def articles(lines):
    from labour_law.articles import parse_articles

    return parse_articles(lines)
