"""Split articles into search chunks. Most articles are one chunk."""

import re

from labour_law.articles import Article
from labour_law.pdf_text import ARABIC_DIGITS

MAX_CHARS = 1200
CLAUSE = re.compile(rf"^[{ARABIC_DIGITS}]+ ?-")


def split_article(article: Article) -> list[str]:
    """Split a long article at its numbered clauses. Joining the pieces gives the full text."""
    if len(article.text) <= MAX_CHARS:
        return [article.text]
    clauses: list[str] = []
    for line in article.text.split("\n"):
        if clauses and not CLAUSE.match(line):
            clauses[-1] += "\n" + line
        else:
            clauses.append(line)
    chunks = [clauses[0]]
    for clause in clauses[1:]:
        if len(chunks[-1]) + len(clause) < MAX_CHARS:
            chunks[-1] += "\n" + clause
        else:
            chunks.append(clause)
    return chunks


def text_to_embed(article: Article, chunk: str) -> str:
    """Add the headings, because a clause alone often does not name its subject."""
    headings = " - ".join(h for h in (article.part, article.chapter, article.branch) if h)
    return f"{headings}\n{chunk}" if headings else chunk
