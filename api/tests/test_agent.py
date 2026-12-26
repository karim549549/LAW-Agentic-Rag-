import pytest

from labour_law.agent import MAX_LOOKUPS, Agent, Message, language_of
from labour_law.ollama import Reply, ToolCall
from labour_law.search import Hit


def hit(number, series="law"):
    return Hit(series, number, "كتاب", None, "فصل", None, f"نص المادة {number}", 1)


class Articles:
    async def find(self, query, limit=5):
        return [hit(90), hit(124), hit(13, "promulgation")] if query != "لا شيء" else []

    async def article(self, series, number):
        return hit(number, series) if number < 299 else None


class Script:
    """A model that replays fixed replies and records what it was shown."""

    def __init__(self, *replies):
        self.replies = list(replies)
        self.shown = []
        self.strict = []

    async def chat(self, messages, tools, strict=False):
        self.strict.append(strict)
        self.shown.append(list(messages))
        reply = self.replies.pop(0)
        return reply if isinstance(reply, Reply) else Reply("", [ToolCall(*reply)])


SEARCH = ("search_articles", {"query": "فترة الاختبار"})


def answer(*articles, text="ثلاثة أشهر"):
    return ("submit_answer", {"claims": [{"text": text, "articles": list(articles)}]})


async def run(*replies, question="ما مدة الاختبار؟"):
    model = Script(*replies)
    events = [e async for e in Agent(model, Articles()).run([Message("user", question)])]
    return events, model


async def test_answer_carries_article_text_from_the_source():
    events, _ = await run(SEARCH, answer("90"))
    assert events[-1].type == "answer"
    assert events[-1].data["claims"] == [{"text": "ثلاثة أشهر", "articles": ["law:90"]}]
    assert events[-1].data["articles"][0]["text"] == "نص المادة 90"


@pytest.mark.parametrize("cited", ["90", 90, "id 90", "المادة ٩٠", "[90]"])
async def test_article_ids_are_read_in_any_common_form(cited):
    events, _ = await run(SEARCH, answer(cited))
    assert events[-1].data["claims"][0]["articles"] == ["law:90"]


async def test_promulgation_articles_are_not_confused_with_law_articles():
    events, _ = await run(SEARCH, answer("P13"))
    assert events[-1].data["claims"][0]["articles"] == ["promulgation:13"]
    events, _ = await run(SEARCH, answer("13"), answer("13"), answer("13"))
    assert events[-1].type == "unsupported"


async def test_unread_citation_is_rejected_then_corrected():
    events, model = await run(SEARCH, answer("200"), answer("90"))
    assert events[-1].type == "answer"
    assert "200" in model.shown[-1][-1]["content"]


async def test_repeated_bad_citation_gives_no_answer():
    events, _ = await run(SEARCH, answer("200"), answer("201"), answer("201"))
    assert events[-1].type == "unsupported"


@pytest.mark.parametrize("claims", [None, [], "text", [{}], [{"text": "x"}], [{"text": "x", "articles": []}], [None]])
async def test_answers_without_citations_are_never_shown(claims):
    bad = ("submit_answer", {"claims": claims})
    events, _ = await run(SEARCH, bad, bad, bad)
    assert events[-1].type == "unsupported"


async def test_first_search_uses_the_words_of_the_whole_conversation():
    model = Script(answer("90"))
    messages = [Message("user", "كم مدة الإخطار؟"), Message("assistant", "كم سنة عملت؟"), Message("user", "12 سنة")]
    events = [e async for e in Agent(model, Articles()).run(messages)]
    [search] = model.shown[0][-2]["tool_calls"]
    assert search["function"]["arguments"] == {"query": "كم مدة الإخطار؟ 12 سنة"}
    assert "نص المادة 90" in model.shown[0][-1]["content"]
    assert events[-1].type == "answer"


async def test_question_and_decline():
    events, _ = await run(SEARCH, ("ask_user", {"question": "هل العقد محدد المدة؟"}))
    assert (events[-1].type, events[-1].data["text"]) == ("question", "هل العقد محدد المدة؟")
    events, _ = await run(("not_covered", {"reason": "خارج القانون"}))
    assert events[-1].type == "not_covered"


async def test_lookups_are_limited():
    events, model = await run(*[SEARCH] * (MAX_LOOKUPS + 2))
    assert sum(e.data.get("step") == "search_articles" for e in events) == MAX_LOOKUPS
    assert events[-1].type == "unsupported"


async def test_plain_text_reply_is_not_shown():
    events, model = await run(Reply("ثلاثة أشهر"), answer("90"))
    assert events[-1].type == "answer"
    assert model.strict == [False, True]  # the retry enforces the format
    events, _ = await run(*[Reply("ثلاثة أشهر")] * 3)
    assert events[-1].type == "unsupported"


async def test_missing_article_and_empty_search_do_not_crash():
    events, model = await run(("get_article", {"article": "999"}), ("search_articles", {"query": "لا شيء"}), ("not_covered", {}))
    assert events[-1].type == "not_covered"
    assert model.shown[-1][-1]["content"] == "Nothing found."


def test_language():
    assert language_of("How long is probation?") == "en"
    assert language_of("هل ينفع أشتغل remote؟") == "ar"
    assert language_of("123") == "ar"


async def test_articles_already_read_are_not_sent_twice():
    _, model = await run(SEARCH, SEARCH, answer("90"))
    tool_results = [m["content"] for m in model.shown[-1] if m["role"] == "tool"]
    assert "نص المادة 90" in tool_results[0]
    assert "نص المادة 90" not in tool_results[1]
    assert "[id 90] already shown above" in tool_results[1]
