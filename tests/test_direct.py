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


def test_source_label_matches_apex_rule():
    assert advisor.source_label("Zero Copy", "https://www.salesforce.com/zero-copy/") == "Zero Copy"
    assert advisor.source_label("SEC.gov", "https://www.sec.gov/newsroom/press-releases/2020-112") == "2020 112"
    assert advisor.source_label("VerDate Mar<15>2010 20:26", "https://www.sec.gov/files/rules/34-88880.pdf") == "34 88880"
    assert advisor.source_label("", "https://sec.gov") == "Source"
    assert advisor.source_label("Default", "https://investor.salesforce.com/news/2024/Salesforce-Unveils-Zero-Copy/default.aspx") \
        == "Salesforce Unveils Zero Copy"


def test_masked_cli_token_is_rejected():
    from jack.agent_api import looks_like_session_id
    assert not looks_like_session_id("x" * 54)
    assert looks_like_session_id("00D000000000001!" + "A" * 96)


def test_apex_source_lines_split_into_title_and_url():
    from jack.agent_api import parse_source_lines
    got = parse_source_lines("- Identity Resolution Match Methods: https://help.salesforce.com/s/a?x=1&y=2\n"
                             "- Zero Copy: https://www.salesforce.com/zero-copy/\n\n")
    assert got == [{"title": "Identity Resolution Match Methods", "url": "https://help.salesforce.com/s/a?x=1&y=2"},
                   {"title": "Zero Copy", "url": "https://www.salesforce.com/zero-copy/"}]
