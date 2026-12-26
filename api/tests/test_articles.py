import re


def get(articles, series, number):
    return next(a for a in articles if (a.series, a.number) == (series, number))


def test_every_article_once_and_in_order(articles):
    assert [a.number for a in articles if a.series == "promulgation"] == list(range(1, 14))
    assert [a.number for a in articles if a.series == "law"] == list(range(1, 299))


def test_none_empty_or_shortened(articles):
    assert [(a.series, a.number) for a in articles if len(a.text) <= 30 or "…" in a.text] == []


def test_article_continues_across_pages(articles):
    article = get(articles, "law", 131)
    assert (article.page_start, article.page_end) == (56, 57)
    assert "(٨٥٪)" in article.text
    assert "الجريدة الرسمية" not in article.text


def test_following_heading_is_not_article_text(articles):
    assert "واجبات العمال ومساءلتهم" not in get(articles, "law", 133).text


def test_no_article_text_contains_a_heading_line(articles):
    for article in articles:
        for line in article.text.splitlines():
            assert not line.startswith(("الكتاب ال", "الباب ال", "(الفصل", "الفرع ال")), (article.number, line)


def test_structure(articles):
    article = get(articles, "law", 134)
    assert article.book == "علاقات العمل"
    assert article.part == "علاقات العمل الفردية"
    assert article.chapter == "واجبات العمال ومساءلتهم"
    assert article.branch is None


def test_two_line_heading_is_joined(articles):
    parts = {a.part for a in articles if a.book and a.book.startswith("السلامة")}
    assert "التفتيش فى مجال السلامة والصحة المهنية وتأمين بيئة العمل" in parts


def test_new_book_clears_lower_levels(articles):
    first = next(a for a in articles if a.book and a.book.startswith("السلامة"))
    assert (first.part, first.chapter, first.branch) == (None, None, None)


def test_promulgation_articles_have_no_structure(articles):
    assert {a.book for a in articles if a.series == "promulgation"} == {None}


def test_signature_is_not_article_text(articles):
    text = get(articles, "promulgation", 13).text
    assert "السيسى" not in text
    assert "يبصم" not in text


def test_stretched_words_are_not_split(articles):
    text = get(articles, "law", 131).text
    assert "خلالها تعويضًا" in text
    assert "ما يلتزم بأدائه نظام التأمين" in text


def test_no_stray_single_letters(articles):
    stray = [
        (article.series, article.number, word)
        for article in articles
        # "و" (and) may stand alone before a number or bracket
        for word in re.findall(r"(?<!\S)(?!و [(٠-٩])[\u0621-\u064a](?!\S)", article.text)
    ]
    assert stray == []
