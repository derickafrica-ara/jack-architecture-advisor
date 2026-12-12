"""The direct path keeps only the answer after the last web search, and cited sources."""
import sys
import types
from types import SimpleNamespace as NS

from jack import advisor


def test_direct_answer_drops_working_notes(monkeypatch):
    content = [
        NS(type="text", text="Need at least one search.", citations=None),
        NS(type="server_tool_use"),
        NS(type="web_search_tool_result", content=[NS(url="https://www.salesforce.com/a", title="A"),
                                                     NS(url="https://www.salesforce.com/b", title="B")]),
        NS(type="text", text="Recommendation: keep zero copy. [Fact]",
           citations=[NS(url="https://www.salesforce.com/a", title="A")]),
    ]
    resp = NS(stop_reason="end_turn", content=content)
    sent = {}

    class FakeClient:
        def __init__(self):
            self.beta = NS(messages=NS(create=self.create))

        def create(self, **kw):
            sent.update(kw)
            return resp

    monkeypatch.setitem(sys.modules, "anthropic", types.SimpleNamespace(Anthropic=FakeClient))
    out = advisor.direct_answer("No Snowflake any more")
    assert out["text"] == "Recommendation: keep zero copy. [Fact]"
    assert [s["url"] for s in out["sources"]] == ["https://www.salesforce.com/a"]
    assert sent["tools"][0]["allowed_domains"]
