import os

os.environ["JACK_MODE"] = "offline"
for k in ("SF_MY_DOMAIN", "SF_CLIENT_ID", "SF_CLIENT_SECRET", "SF_AGENT_ID", "ANTHROPIC_API_KEY", "JACK_SF_ORG"):
    os.environ.pop(k, None)

from fastapi.testclient import TestClient  # noqa: E402

from server.app import app  # noqa: E402

c = TestClient(app)


def test_page_and_status():
    assert "Jack" in c.get("/").text
    s = c.get("/api/status").json()
    assert s["available"] == {"org": False, "cli": False, "apex": False, "direct": False, "offline": True}
    assert len(s["constraints"]) == 8


def test_org_request_falls_back_to_offline_when_not_configured():
    r = c.post("/api/session", json={"mode": "org"}).json()
    assert r["mode"] == "offline" and "Jack" in r["greeting"]
    m = c.post("/api/message", json={"session_id": r["session_id"], "text": "Claude only, no GPT"}).json()
    assert m["mode"] == "offline" and m["constraint"] == "CLAUDE_ONLY"
    assert "Recommendation:" in m["text"]
    assert c.delete(f"/api/session/{r['session_id']}").json() == {"ok": True}


def test_avatar_is_served():
    r = c.get("/static/img/jack.jpg")
    assert r.status_code == 200 and r.headers["content-type"] == "image/jpeg"


def test_apex_backup_is_used_when_agent_session_fails(monkeypatch):
    from server import app as srv
    from jack import agent_api
    for k, v in {"SF_MY_DOMAIN": "https://example.my.salesforce.com", "SF_CLIENT_ID": "id",
                 "SF_CLIENT_SECRET": "secret", "SF_AGENT_ID": "0Xx000000000001"}.items():
        monkeypatch.setenv(k, v)

    def boom(self):
        raise RuntimeError("Something went wrong")

    monkeypatch.setattr(agent_api.AgentApi, "start", boom)
    monkeypatch.setattr(agent_api.ApexRest, "ask", lambda self, q: {
        "text": "Recommendation\nKeep Ratings separate. [Fact]", "sources": [], "constraint": "RATINGS_ISOLATED",
        "research": "CLAUDE"})
    monkeypatch.setattr(srv, "_agent", None)
    monkeypatch.setattr(srv, "_apex", None)
    r = c.post("/api/session", json={"mode": "org"}).json()
    assert r["mode"] == "apex" and "Agentforce session failed" in r["notice"]
    m = c.post("/api/message", json={"session_id": r["session_id"], "text": "Ratings moves to its own org"}).json()
    assert m["mode"] == "apex" and m["constraint"] == "RATINGS_ISOLATED"


def test_cli_path_drives_the_published_agent(monkeypatch):
    from server import app as srv
    from jack import agent_api
    monkeypatch.setenv("JACK_SF_ORG", "trustgate")
    monkeypatch.setattr(agent_api.AgentCli, "configured", staticmethod(lambda: True))
    calls = []

    def fake_sf(self, *args, timeout=150):
        calls.append(args[0])
        if args[0] == "start":
            return {"sessionId": "S1"}
        if args[0] == "send":
            return {"messages": [{"type": "Inform", "message": "Recommendation: keep zero copy. [Fact]"}]}
        return {}

    monkeypatch.setattr(agent_api.AgentCli, "_sf", fake_sf)
    monkeypatch.setattr(srv, "_cli", None)
    r = c.post("/api/session", json={"mode": "cli"}).json()
    assert r["mode"] == "cli" and not r["notice"]
    m = c.post("/api/message", json={"session_id": r["session_id"], "text": "No Snowflake any more"}).json()
    assert m["mode"] == "cli" and m["text"].startswith("Recommendation") and m["constraint"] == "NO_SNOWFLAKE"
    c.delete(f"/api/session/{r['session_id']}")
    assert calls == ["start", "send", "end"]


def test_agent_refusal_falls_back_to_apex(monkeypatch):
    from server import app as srv
    from jack import agent_api
    monkeypatch.setenv("JACK_SF_ORG", "trustgate")
    monkeypatch.setattr(agent_api.AgentCli, "configured", staticmethod(lambda: True))

    def fake_sf(self, *args, timeout=150):
        if args[0] == "start":
            return {"sessionId": "S1"}
        if args[0] == "send":
            return {"messages": [{"message": "The research step returned an empty result, so I can't answer."}]}
        return {}

    monkeypatch.setattr(agent_api.AgentCli, "_sf", fake_sf)
    monkeypatch.setattr(agent_api.ApexRest, "ask", lambda self, q: {
        "text": "Recommendation: keep zero copy. [Fact]", "sources": [], "constraint": "NO_SNOWFLAKE", "research": "CLAUDE"})
    monkeypatch.setattr(srv, "_cli", None)
    monkeypatch.setattr(srv, "_apex", None)
    r = c.post("/api/session", json={"mode": "cli"}).json()
    m = c.post("/api/message", json={"session_id": r["session_id"], "text": "No Snowflake"}).json()
    assert m["mode"] == "apex" and m["text"].startswith("Recommendation") and m["fell_back"] == ["cli: RuntimeError"]
