import json

import httpx
import pytest

from labour_law.ollama import ModelUnavailable, Ollama, ToolCall
from labour_law.prompts import TOOLS


def ollama(answer):
    """A client whose server returns `answer(request body)`, and the list of bodies it received."""
    sent = []

    def handle(request):
        sent.append(json.loads(request.content))
        return answer(sent[-1])

    client = Ollama("test")
    client._http = httpx.AsyncClient(base_url="http://test", transport=httpx.MockTransport(handle))
    return client, sent


def message(content):
    return lambda body: httpx.Response(200, json={"message": {"content": content}})


async def test_strict_reply_is_read_as_a_tool_call():
    client, sent = ollama(message('{"tool": "not_covered", "arguments": {"reason": "tax"}}'))
    reply = await client.chat([], TOOLS, strict=True)
    assert reply.tool_calls == [ToolCall("not_covered", {"reason": "tax"})]
    assert "tools" not in sent[0]
    assert len(sent[0]["format"]["anyOf"]) == len(TOOLS)


async def test_cut_off_strict_reply_is_not_a_tool_call():
    client, _ = ollama(message('{"tool": "submit_answer", "argum'))
    assert (await client.chat([], TOOLS, strict=True)).tool_calls == []


async def test_server_error_is_reported_as_unavailable():
    client, _ = ollama(lambda body: httpx.Response(500, text="out of memory"))
    with pytest.raises(ModelUnavailable, match="out of memory"):
        await client.chat([], TOOLS)
