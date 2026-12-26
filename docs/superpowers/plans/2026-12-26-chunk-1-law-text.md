# Chunk 1: Law Text Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Turn the Gazette PDF into 311 verified articles stored in Postgres.

**Architecture:** Characters are read with their page positions, rebuilt into right-to-left lines, then grouped into articles by heading. The articles are saved as a reviewed JSON file, and a loader copies that file into Postgres.

**Tech Stack:** Python 3.13, uv, PyMuPDF, psycopg 3, pytest, Postgres 17 with pgvector, Docker Compose

**Spec:** `docs/superpowers/specs/2026-12-26-labour-law-assistant-design.md`

## Global Constraints

- Source file: `data/raw/labour-law-14-2025.pdf`, SHA-256 `4e6dd6d27d1680dc36aa8767539aa24277306831f73eca3e0b0b08a4e96a62c0`
- Two series: `promulgation` (13 articles) and `law` (298 articles)
- The displayed text keeps the Gazette's spelling. Only `search_text` is normalised.
- Effective date: 2025-09-01. The specialised labour courts start on 2025-10-01; the text of promulgation article 13 records this.
- Embeddings and chunks belong to chunk 4, not here.

## Extraction rules, confirmed against page images

- Order characters by horizontal position, right to left.
- Order digits within a number left to right. A comma between digits is a decimal separator (pages 18 and 40 only: ٠,٢٥ and ٠,٥).
- Swap mirrored brackets.
- Map U+E821 to damma, U+E823 to fathatan and U+E825 to shadda. Drop tatweel.
- Skip the running header on each page. Skip page 1 and page 112.
- The signature block after promulgation article 13 is not article text.

## Review Focus

- An article that continues onto the next page: no header text inside it.
- A heading directly after an article: the heading does not join the article's text.
- A cross-reference such as "المادة (١٣٩)" at the start of a line: it does not start a new article.
- A changed or wrong PDF: extraction stops with a clear error.
- Loading twice: still 311 rows.

---

### Task 1: Read lines from the PDF

**Files:** Create `api/pyproject.toml`, `api/src/labour_law/pdf_text.py`; test `api/tests/test_pdf_text.py`

**Interfaces:** Produces `Line(page: int, y: float, text: str, fonts: frozenset[str])`, `read_lines(pdf: Path) -> list[Line]`, `SourceMismatch(Exception)`

- [x] **Step 1: Write failing tests**

```python
def test_percentages(lines):   assert "(٨٥٪)" in page(lines, 57) and "(٧٥٪)" in page(lines, 57)
def test_decimals(lines):      assert "٠,٢٥٪" in page(lines, 18) and "(٠,٥٪)" in page(lines, 40)
def test_vowel_marks(lines):   assert "يُلغى القانون رقم ١٢ لسنة ٢٠٠٣" in page(lines, 5)
def test_header_removed(lines): assert not any("الجريدة الرسمية – العدد" in l.text for l in lines)
def test_only_known_characters(lines):  # Arabic block, space and ().:/-،؛,–"%
def test_wrong_file(tmp_path): # any other file raises SourceMismatch
```

- [x] **Step 2:** Run `uv run pytest tests/test_pdf_text.py`; expect import failure
- [x] **Step 3:** Implement `read_lines` using the extraction rules
- [x] **Step 4:** Run again; expect all pass
- [x] **Step 5:** Commit

### Task 2: Group lines into articles

**Files:** Create `api/src/labour_law/articles.py`; test `api/tests/test_articles.py`

**Interfaces:** Consumes `read_lines`. Produces `Article(series, number, book, part, chapter, branch, text, page_start, page_end)` and `parse_articles(lines: list[Line]) -> list[Article]`

- [x] **Step 1: Write failing tests**

```python
def test_complete(articles):
    assert [a.number for a in articles if a.series == "promulgation"] == list(range(1, 14))
    assert [a.number for a in articles if a.series == "law"] == list(range(1, 299))
def test_none_empty_or_shortened(articles): assert all(len(a.text) > 30 and "…" not in a.text for a in articles)
def test_spans_pages(articles):     # law 131: pages 56-57, contains (٨٥٪), no header
def test_heading_excluded(articles): # law 133 does not contain "واجبات العمال ومساءلتهم"
def test_structure(articles):       # law 134: book علاقات العمل, part علاقات العمل الفردية, chapter واجبات العمال ومساءلتهم
def test_part_resets_chapter(articles): # first article of book 4 has no chapter or branch
def test_signature_excluded(articles):  # promulgation 13 does not contain "السيسى"
```

- [x] **Step 2:** Run; expect failure
- [x] **Step 3:** Implement. A new article needs a line that starts with "مادة (n) :", with n one more than the last. Bold headings set the structure, and a higher level clears the lower ones.
- [x] **Step 4:** Run; expect all pass
- [x] **Step 5:** Commit

### Task 3: Check the numbers and save the reviewed file

**Files:** Create `api/src/labour_law/extract.py`, `api/scripts/number_sheets.py`, `data/processed/labour-law-14-2025.json`, `data/processed/REVIEW.md`; test `api/tests/test_processed.py`

**Interfaces:** Produces `python -m labour_law.extract`, which writes the JSON file as a list of `Article` fields

- [x] **Step 1:** Write a failing test: the committed JSON equals a fresh `parse_articles(read_lines(pdf))`
- [x] **Step 2:** Implement `extract` and run it; expect the test to pass
- [x] **Step 3:** Build image sheets that show each multi-digit number cropped from the page beside its extracted value. Compare every one by eye.
- [x] **Step 4:** Compare 10 randomly chosen full articles (fixed seed) with their page images
- [x] **Step 5:** Record what was checked, by whom, and any corrections in `REVIEW.md`; commit

### Task 4: Load into Postgres

**Files:** Create `compose.yaml`, `api/db/001_articles.sql`, `api/src/labour_law/normalise.py`, `api/src/labour_law/load.py`; tests `api/tests/test_normalise.py`, `api/tests/test_load.py`

**Interfaces:** Produces `normalise(text: str) -> str`, `load(conn, articles) -> int`, and table `articles` with primary key `(law, series, number)`

- [x] **Step 1: Write failing tests**

```python
def test_normalise(): assert normalise("المادّة (١٣٢) إلى الأجر الأساسى") == "الماده (132) الي الاجر الاساسي"
def test_load_twice(conn): load(conn, A); load(conn, A); assert count(conn) == 311
def test_original_text_kept(conn): # the stored text equals the JSON text
```

- [x] **Step 2:** Run; expect failure
- [x] **Step 3:** Implement. Postgres uses `pgvector/pgvector:pg17`, bound to `127.0.0.1:5433`. The load is an upsert in one transaction. Tests use their own database.
- [x] **Step 4:** Run the full suite; expect all pass
- [x] **Step 5:** Load the real database, confirm 311 rows, add the run commands to `README.md`, commit
