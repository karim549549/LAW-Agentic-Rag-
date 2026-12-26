"""Read the Gazette PDF as right-to-left lines of text.

The PDF stores the digits of a number in the wrong order, so normal text
extraction turns 85% into 58%. The positions on the page are right, so every
line is rebuilt from character positions instead of from the stored order.
"""

import hashlib
import re
import unicodedata
from dataclasses import dataclass
from pathlib import Path

import pymupdf

SOURCE_SHA256 = "4e6dd6d27d1680dc36aa8767539aa24277306831f73eca3e0b0b08a4e96a62c0"

COVER_PAGE = 1
IMPRINT_PAGE = 112
HEADER_BOTTOM = 155  # points from the top of the page; body text starts near 167
SAME_LINE = 5  # largest baseline difference within one line, in points
WORD_GAP = 1.2  # smallest gap that separates two words, in points
DIGIT_GAP = 4  # largest gap between characters of one number, in points

TATWEEL = "\u0640"
ARABIC_DIGITS = "٠١٢٣٤٥٦٧٨٩"
PERSIAN_DIGITS = "۰۱۲۳۴۵۶۷۸۹"
MARKS = {"\ue821": "\u064f", "\ue823": "\u064b", "\ue825": "\u0651"}  # damma, fathatan, shadda
SUBSTITUTIONS = {
    **MARKS,
    **dict(zip(PERSIAN_DIGITS, ARABIC_DIGITS, strict=True)),
    "(": ")",  # the PDF stores brackets mirrored
    ")": "(",
    "\u06cc": "ي",  # Persian yeh
}


class SourceMismatch(Exception):
    """The PDF is not the exact file these extraction rules were checked against."""


@dataclass(frozen=True)
class Line:
    page: int
    y: float
    text: str
    fonts: frozenset[str]


@dataclass(frozen=True)
class _Char:
    text: str
    left: float
    right: float
    baseline: float
    font: str

    @property
    def is_mark(self) -> bool:
        return all(unicodedata.combining(c) for c in self.text)

    @property
    def is_digit(self) -> bool:
        return self.text in ARABIC_DIGITS


def read_lines(pdf: Path) -> list[Line]:
    data = pdf.read_bytes()
    digest = hashlib.sha256(data).hexdigest()
    if digest != SOURCE_SHA256:
        raise SourceMismatch(f"{pdf} has SHA-256 {digest}, expected {SOURCE_SHA256}")
    with pymupdf.open(stream=data, filetype="pdf") as document:
        return [
            line
            for number, page in enumerate(document, start=1)
            if number not in (COVER_PAGE, IMPRINT_PAGE)
            for line in _page_lines(number, page)
        ]


def _page_lines(number: int, page: pymupdf.Page) -> list[Line]:
    rows: list[list[_Char]] = []
    for char in sorted(_page_chars(page), key=lambda c: c.baseline):
        if rows and char.baseline - rows[-1][0].baseline < SAME_LINE:
            rows[-1].append(char)
        else:
            rows.append([char])
    return [
        Line(number, row[0].baseline, _row_text(row), frozenset(c.font for c in row))
        for row in rows
    ]


def _page_chars(page: pymupdf.Page):
    for block in page.get_text("rawdict")["blocks"]:
        for line in block.get("lines", []):
            for span in line["spans"]:
                for char in span["chars"]:
                    text = _clean(char["c"])
                    baseline = char["origin"][1]
                    if text and baseline > HEADER_BOTTOM:
                        left, _, right, _ = char["bbox"]
                        yield _Char(text, left, right, baseline, span["font"])


def _clean(char: str) -> str:
    if char == TATWEEL:
        return TATWEEL  # kept until spacing is measured: it fills the gap inside a stretched word
    text = unicodedata.normalize("NFKC", char).replace(TATWEEL, "").strip()
    return "".join(SUBSTITUTIONS.get(c, c) for c in text)


def _row_text(row: list[_Char]) -> str:
    ordered = _numbers_left_to_right(sorted(row, key=lambda c: -(c.left + c.right)))
    text = ""
    previous = None
    for char in ordered:
        if previous and not char.is_mark and _gap(previous, char) > _allowed_gap(previous, char):
            text += " "
        text += char.text
        if not char.is_mark:
            previous = char
    text = re.sub(r"\( ", "(", text.replace(TATWEEL, ""))
    return re.sub(r" (?=[)٪،؛:.])", "", text)


def _numbers_left_to_right(chars: list[_Char]) -> list[_Char]:
    result = list(chars)
    start = 0
    while start < len(result):
        end = start
        while end < len(result) and _continues_number(result, start, end):
            end += 1
        while end > start and not result[end - 1].is_digit:
            end -= 1
        result[start:end] = reversed(result[start:end])
        start = max(end, start + 1)
    return result


def _continues_number(chars: list[_Char], start: int, index: int) -> bool:
    char = chars[index]
    if index == start:
        return char.is_digit
    return (char.is_digit or char.text == ",") and _gap(chars[index - 1], char) < DIGIT_GAP


def _allowed_gap(a: _Char, b: _Char) -> float:
    in_number = (a.is_digit or a.text == ",") and (b.is_digit or b.text == ",")
    return DIGIT_GAP if in_number else WORD_GAP


def _gap(a: _Char, b: _Char) -> float:
    return max(a.left, b.left) - min(a.right, b.right)
