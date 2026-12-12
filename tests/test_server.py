import os

os.environ["JACK_MODE"] = "offline"
for k in ("SF_MY_DOMAIN", "SF_CLIENT_ID", "SF_CLIENT_SECRET", "SF_AGENT_ID", "ANTHROPIC_API_KEY"):
    os.environ.pop(k, None)

from fastapi.testclient import TestClient  # noqa: E402

from server.app import app  # noqa: E402

c = TestClient(app)


def test_page_and_status():
    assert "Jack" in c.get("/").text
    s = c.get("/api/status").json()
    assert s["available"] == {"org": False, "direct": False, "offline": True}
    assert len(s["constraints"]) == 3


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
