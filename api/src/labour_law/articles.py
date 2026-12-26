"""Group the Gazette's lines into numbered articles."""

import re
from dataclasses import dataclass, field

from labour_law.pdf_text import ARABIC_DIGITS, Line

HEADING_FONT = "PTBoldHeading"
LEVELS = {"الكتاب": "book", "الباب": "part", "الفصل": "chapter", "الفرع": "branch"}
LEVEL_ORDER = list(LEVELS.values())

LAW_ARTICLE = re.compile(rf"^مادة ?\(([{ARABIC_DIGITS}]+)\) ?:? ?(.*)$")
PROMULGATION_ARTICLE = re.compile(r"^\(المادة [^()\d]+\)$")
LAW_TITLE = "قانون العمل"
CLOSING_FORMULA = "يُبصم هذا القانون"


@dataclass
class Article:
    series: str
    number: int
    book: str | None
    part: str | None
    chapter: str | None
    branch: str | None
    page_start: int
    page_end: int
    text: str = ""


@dataclass
class _Parser:
    articles: list[Article] = field(default_factory=list)
    structure: dict[str, str | None] = field(default_factory=lambda: dict.fromkeys(LEVEL_ORDER))
    series: str = "promulgation"
    current: Article | None = None
    open_level: str | None = None

    def feed(self, line: Line) -> None:
        if match := LAW_ARTICLE.match(line.text):
            self._start("law", _to_int(match[1]), line)
            if match[2]:
                self._append(match[2], line)
        elif self.series == "promulgation" and PROMULGATION_ARTICLE.match(line.text):
            self._start("promulgation", len(self.articles) + 1, line)
        elif HEADING_FONT in line.fonts:
            self._heading(line.text)
        elif self.open_level:
            title = self.structure[self.open_level]
            self.structure[self.open_level] = f"{title} {line.text}" if title else line.text
        elif self.series == "promulgation" and _starts_closing(line.text):
            self.current = None
        elif self.current:
            self._append(line.text, line)

    def _start(self, series: str, number: int, line: Line) -> None:
        self.open_level = None
        expected = 1 + sum(a.series == series for a in self.articles)
        if number != expected:
            raise ValueError(f"page {line.page}: expected {series} article {expected}, found {number}")
        self.series = series
        self.current = Article(series, number, **self.structure, page_start=line.page, page_end=line.page)
        self.articles.append(self.current)

    def _append(self, text: str, line: Line) -> None:
        self.current.text += ("\n" if self.current.text else "") + text
        self.current.page_end = line.page

    def _heading(self, text: str) -> None:
        self.current = None
        self.open_level = None
        if text == LAW_TITLE:
            self.series = "law"
        level = LEVELS.get(text.strip("()").split(" ")[0])
        if level:
            for lower in LEVEL_ORDER[LEVEL_ORDER.index(level):]:
                self.structure[lower] = None
            self.open_level = level


def parse_articles(lines: list[Line]) -> list[Article]:
    parser = _Parser()
    for line in lines:
        parser.feed(line)
    return parser.articles


def _starts_closing(text: str) -> bool:
    return _without_marks(text).startswith(_without_marks(CLOSING_FORMULA))


def _without_marks(text: str) -> str:
    return re.sub("[\u064b-\u0652]", "", text)


def _to_int(digits: str) -> int:
    return int(digits.translate(str.maketrans(ARABIC_DIGITS, "0123456789")))
