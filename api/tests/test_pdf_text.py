import re

import pytest

from labour_law.pdf_text import SourceMismatch, read_lines


def page(lines, number):
    return "\n".join(line.text for line in lines if line.page == number)


def test_percentages_are_not_reversed(lines):
    assert "(٨٥٪)" in page(lines, 57)
    assert "(٧٥٪)" in page(lines, 57)


def test_decimals(lines):
    assert "٠,٢٥٪" in page(lines, 18)
    assert "(٠,٥٪)" in page(lines, 40)


def test_vowel_marks(lines):
    assert "يُلغى القانون رقم ١٢ لسنة ٢٠٠٣" in page(lines, 5)
    assert "بيّن أو متأثرًا" in page(lines, 64)


def test_running_header_is_removed(lines):
    assert not any("الرسمية – العدد" in line.text for line in lines)
    assert not any("الرسمیة" in line.text for line in lines)


def test_cover_and_imprint_pages_are_skipped(lines):
    assert {line.page for line in lines} == set(range(2, 112))


def test_only_expected_characters(lines):
    unexpected = {c for line in lines for c in re.sub(r'[\u0600-\u06ff ().:/،؛,–"-]', "", line.text)}
    assert unexpected == set()


def test_brackets_match_except_for_the_gazette_misprint(lines):
    text = "\n".join(line.text for line in lines)
    misprint = "(٨٢ /البندين (١ و٢)،"  # article 282 is printed without the second closing bracket
    assert text.count(misprint) == 1
    assert text.count("(") == text.count(")") + 1


def test_other_files_are_rejected(tmp_path):
    other = tmp_path / "other.pdf"
    other.write_bytes(b"%PDF-1.5 something else")
    with pytest.raises(SourceMismatch):
        read_lines(other)
