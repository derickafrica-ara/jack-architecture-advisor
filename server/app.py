"""Jack's chat page and its small backend.

    make run            # http://localhost:8010, picks the best available mode
    make run MODE=offline

The browser never holds a secret: the Agent API client secret and the Anthropic key
live in this process's environment only.
"""
from __future__ import annotations

import logging
import os
import time
import uuid
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from jack import advisor, playbook
from jack.agent_api import AgentApi, ApexRest

log = logging.getLogger("jack")
WEB = Path(__file__).resolve().parent.parent / "web"
ORDER = ["org", "apex", "direct", "offline"]

app = FastAPI(title="Jack, Architecture Advisor")
app.mount("/static", StaticFiles(directory=WEB), name="static")

_agent: AgentApi | None = None
_sessions: dict[str, dict] = {}
GREETING = ("Hi, I'm Jack, your architecture advisor. Change one constraint on the S&P Global "
            "design and I'll tell you how the architecture should adapt, with every claim tagged "
            "Fact, Assumption or Synthetic.")


def available() -> dict:
    return {
        "org": AgentApi.configured(),
        "apex": ApexRest.configured() and os.environ.get("JACK_APEX", "1") != "0",
        "direct": bool(os.environ.get("ANTHROPIC_API_KEY") or os.environ.get("ANTHROPIC_PROFILE")
                       or os.environ.get("JACK_DIRECT") == "1"),
        "offline": True,
    }


_apex: ApexRest | None = None


def apex() -> ApexRest:
    global _apex
    if _apex is None:
        _apex = ApexRest()
    return _apex


def agent() -> AgentApi:
    global _agent
    if _agent is None:
        _agent = AgentApi()
    return _agent


def chain(preferred: str) -> list[str]:
    avail = available()
    start = ORDER.index(preferred) if preferred in ORDER else 0
    return [m for m in ORDER[start:] if avail[m]]


class StartReq(BaseModel):
    mode: str = os.environ.get("JACK_MODE", "org")


class MsgReq(BaseModel):
    session_id: str
    text: str


@app.get("/")
def index():
    return FileResponse(WEB / "index.html")


@app.get("/api/status")
def status():
    pb = playbook.load()
    return {"available": available(), "default": os.environ.get("JACK_MODE", "org"),
            "constraints": [{"key": c["key"], "title": c["title"]} for c in pb["constraints"]]}


@app.post("/api/session")
def start(req: StartReq):
    sid = str(uuid.uuid4())
    modes = chain(req.mode)
    s = {"modes": modes, "seq": 0, "org_session": None, "greeting": GREETING}
    if modes and modes[0] == "org":
        try:
            started = agent().start()
            s["org_session"] = started["session_id"]
            s["greeting"] = started["greeting"] or GREETING
        except Exception as e:  # noqa: BLE001 - fall down the chain, say why
            log.warning("org session failed: %s", e)
            s["modes"] = modes[1:]
            s["start_error"] = f"Agentforce session failed ({type(e).__name__}); using {s['modes'][0]}"
    _sessions[sid] = s
    return {"session_id": sid, "mode": s["modes"][0], "greeting": s["greeting"],
            "notice": s.get("start_error")}


@app.post("/api/message")
def message(req: MsgReq):
    s = _sessions.get(req.session_id)
    if not s:
        raise HTTPException(404, "unknown session")
    if not req.text.strip():
        raise HTTPException(400, "empty message")
    t0, errors = time.time(), []
    for mode in s["modes"]:
        try:
            if mode == "org":
                s["seq"] += 1
                text = agent().send(s["org_session"], s["seq"], req.text)
                out = {"mode": "org", "text": text, "sources": [],
                       "constraint": (playbook.match(req.text, playbook.load()["constraints"]) or {}).get("key")}
            elif mode == "apex":
                out = {"mode": "apex", **apex().ask(req.text)}
            elif mode == "direct":
                out = advisor.direct_answer(req.text)
            else:
                out = advisor.offline_answer(req.text)
            out["elapsed_ms"] = int((time.time() - t0) * 1000)
            out["fell_back"] = errors
            return out
        except Exception as e:  # noqa: BLE001
            log.warning("%s failed: %s", mode, e)
            errors.append(f"{mode}: {type(e).__name__}")
    raise HTTPException(503, "no mode answered")


@app.delete("/api/session/{sid}")
def end(sid: str):
    s = _sessions.pop(sid, None)
    if s and s.get("org_session"):
        try:
            agent().end(s["org_session"])
        except Exception:  # noqa: BLE001
            pass
    return {"ok": True}
