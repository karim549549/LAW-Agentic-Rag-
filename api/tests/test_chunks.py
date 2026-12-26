from labour_law.chunks import CLAUSE, MAX_CHARS, split_article


def test_joined_chunks_give_the_full_article(articles):
    for article in articles:
        assert "\n".join(split_article(article)) == article.text


def test_long_articles_split_only_at_numbered_clauses(articles):
    split = [split_article(a) for a in articles if len(a.text) > MAX_CHARS]
    assert any(len(chunks) > 1 for chunks in split)
    for chunks in split:
        assert all(CLAUSE.match(chunk) for chunk in chunks[1:])
