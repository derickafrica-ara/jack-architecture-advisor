"""Jack's answer, three ways. The panel sees the same format from each.

    org      -> Salesforce Agent API -> Agentforce agent -> Apex -> Claude (the real path)
    direct   -> this laptop -> Claude API with web search (backup if the org is unreachable)
    offline  -> the preloaded playbook, no network (last resort; can't fail)
"""
from __future__ import annotations

import json
import os

from . import playbook

MODEL = os.environ.get("JACK_MODEL", "claude-opus-5-5")
EFFORT = os.environ.get("JACK_EFFORT", "low")
MAX_SEARCHES = int(os.environ.get("JACK_MAX_SEARCHES", "3"))


def user_message(question: str, entry: dict | None, baseline: dict) -> str:
    """Identical in shape to JackAdvisorService.buildUserMessage in Apex."""
    parts = ["BASELINE:", json.dumps(baseline, sort_keys=True, ensure_ascii=False)]
    if entry:
        parts += ["", "PLAYBOOK ENTRY:", json.dumps(entry, sort_keys=True, ensure_ascii=False)]
    else:
        parts += ["", "PLAYBOOK ENTRY: none. Reason from the baseline."]
    parts += ["", "QUESTION:", question.strip()]
    return "\n".join(parts)


def offline_answer(question: str, pb: dict | None = None) -> dict:
    pb = pb or playbook.load()
    entry = playbook.match(question, pb["constraints"])
    if not entry:
        keys = "; ".join(c["title"] for c in pb["constraints"])
        return {
            "mode": "offline",
            "constraint": None,
            "text": "I'm offline right now, so I can only answer the constraints I prepared: "
            + keys + ". Ask about one of those, or reconnect me for live research.",
            "sources": [],
        }

    def bullets(items):
        return "\n".join(f"- {i['text']} [{i['tag']}]" for i in items)

    text = "\n".join([
        f"Recommendation: {entry['recommendation'].strip()}",
        f"In plain terms: {entry['analogy'].strip()}",
        "What changes:",
        bullets(entry["changes"]),
        "What stays:",
        bullets(entry["stays"]),
        f"Tradeoff: {entry['tradeoff'].strip()}",
        f"New risk: {entry['new_risk'].strip()}",
        f"Exit criterion touched: {entry['exit_criterion'].strip()}",
    ])
    sources = sorted({i["source"] for sec in ("changes", "stays", "facts")
                      for i in entry.get(sec, []) if i.get("source", "").startswith("http")})
    return {"mode": "offline", "constraint": entry["key"], "text": text,
            "sources": [{"url": u, "title": u} for u in sources]}


def source_label(title: str | None, url: str) -> str:
    """Same rule as JackAdvisorService.sourceLabel: no bare-domain or junk titles."""
    import re
    t = " ".join((title or "").split())
    bad = not t or " " not in t or len(t) > 110 or t.startswith("VerDate") or not t.isascii()
    if not bad:
        return t
    path = url.split("://", 1)[-1].partition("/")[2].split("?")[0]
    parts = [p for p in path.split("/") if p]
    while len(parts) > 1 and parts[-1].rsplit(".", 1)[0].lower() in {"default", "index", "home", "main"}:
        parts.pop()  # index.html, default.aspx say nothing: use the folder name
    if not parts:
        return "Source"
    last = parts[-1].rsplit(".", 1)[0] if "." in parts[-1] else parts[-1]
    last = re.sub(r"\s+", " ", last.replace("-", " ").replace("_", " ")).strip()
    return last[:1].upper() + last[1:] if last else "Source"


def direct_answer(question: str, pb: dict | None = None) -> dict:
    """Claude API with web search, straight from this machine. Needs ANTHROPIC_API_KEY
    (or `ant auth login`). Never logs or stores the key."""
    import anthropic

    pb = pb or playbook.load()
    entry = playbook.match(question, pb["constraints"])
    client = anthropic.Anthropic()
    messages = [{"role": "user", "content": user_message(question, entry, pb["baseline"])}]
    kwargs = dict(
        model=MODEL,
        max_tokens=4000,
        system=pb["system_prompt"],
        output_config={"effort": EFFORT},
        tools=[{"type": "web_search_20260318", "name": "web_search", "max_uses": MAX_SEARCHES,
                "allowed_domains": pb["allowed_domains"]}],
        betas=["server-side-fallback-2026-07-01"],
        fallbacks="default",
    )
    resp = client.beta.messages.create(messages=messages, **kwargs)
    if resp.stop_reason == "pause_turn":  # long server-tool turn: let the server continue once
        messages.append({"role": "assistant", "content": resp.content})
        resp = client.beta.messages.create(messages=messages, **kwargs)
    if resp.stop_reason == "refusal":
        return {"mode": "direct", "constraint": entry and entry["key"],
                "text": "I can't help with that one. Ask me how the architecture should adapt to a change.",
                "sources": []}
    text, sources, searched = [], {}, {}
    for block in resp.content:
        if block.type in ("server_tool_use", "web_search_tool_result"):
            text = []  # text before a search is Claude's working note, not the answer
        if block.type == "text":
            text.append(block.text)
            for c in getattr(block, "citations", None) or []:
                url = getattr(c, "url", None)
                if url:
                    sources[url] = getattr(c, "title", None) or url
        elif block.type == "web_search_tool_result" and isinstance(block.content, list):
            for r in block.content:
                searched.setdefault(r.url, r.title or r.url)
    if not sources:  # list only what the answer cites; else the top search results
        sources = dict(list(searched.items())[:3])
    answer = "".join(text).strip()
    if answer.find("Recommendation") > 0:  # safety net: the format starts at "Recommendation"
        answer = answer[answer.find("Recommendation"):]
    return {"mode": "direct", "constraint": entry and entry["key"], "text": answer,
            "sources": [{"url": u, "title": source_label(t, u)} for u, t in list(sources.items())[:6]]}
