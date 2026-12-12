"""Salesforce Agent API client: the real path to the Agentforce agent.

Client credentials flow on an External Client App, then sessions and messages on
api.salesforce.com. Secrets come from the environment only (see .env.example).
"""
from __future__ import annotations

import os
import time
import uuid

import httpx

API = os.environ.get("SF_AGENT_API_HOST", "https://api.salesforce.com") + "/einstein/ai-agent/v1"


def parse_source_lines(block: str) -> list[dict]:
    """Apex returns sources as '- Title: https://...' lines; split each at the last ': http'."""
    out = []
    for line in block.splitlines():
        line = line.strip().removeprefix("- ").strip()
        title, sep, rest = line.rpartition(": http")
        if sep:
            out.append({"title": title or "Source", "url": "http" + rest})
        elif line.startswith("http"):
            out.append({"title": "Source", "url": line})
    return out


def looks_like_session_id(token: str) -> bool:
    """A Salesforce session id is '<15-18 char org id>!<long secret>'. A masked token isn't."""
    org, _, rest = token.partition("!")
    return len(org) in (15, 18) and len(rest) >= 60


class SalesforceAuth:
    """Client credentials token for the External Client App. Shared by both org paths."""

    def __init__(self):
        self.domain = os.environ["SF_MY_DOMAIN"].rstrip("/")  # https://<mydomain>.my.salesforce.com
        self.client_id = os.environ["SF_CLIENT_ID"]
        self.client_secret = os.environ["SF_CLIENT_SECRET"]
        self._token, self._token_at = None, 0.0
        self.http = httpx.Client(timeout=130)

    @staticmethod
    def configured() -> bool:
        return all(os.environ.get(k) for k in ("SF_MY_DOMAIN", "SF_CLIENT_ID", "SF_CLIENT_SECRET"))

    def token(self) -> str:
        if not self._token or time.time() - self._token_at > 1500:
            r = self.http.post(f"{self.domain}/services/oauth2/token", data={
                "grant_type": "client_credentials",
                "client_id": self.client_id, "client_secret": self.client_secret})
            r.raise_for_status()
            self._token, self._token_at = r.json()["access_token"], time.time()
        return self._token

    def _h(self):
        return {"Authorization": f"Bearer {self.token()}", "Content-Type": "application/json",
                "Accept": "application/json"}


class AgentApi(SalesforceAuth):
    """Primary path: a real Agentforce session for Jack_Architecture_Advisor."""

    def __init__(self):
        super().__init__()
        self.agent_id = os.environ["SF_AGENT_ID"]  # 0Xx... of Jack_Architecture_Advisor

    @staticmethod
    def configured() -> bool:
        return SalesforceAuth.configured() and bool(os.environ.get("SF_AGENT_ID"))

    def start(self) -> dict:
        r = self.http.post(f"{API}/agents/{self.agent_id}/sessions", headers=self._h(), json={
            "externalSessionKey": str(uuid.uuid4()),
            "instanceConfig": {"endpoint": self.domain},
            "streamingCapabilities": {"chunkTypes": ["Text"]},
            "bypassUser": True,
        })
        r.raise_for_status()
        body = r.json()
        greeting = " ".join(m.get("message", "") for m in body.get("messages", []) if m.get("message"))
        return {"session_id": body["sessionId"], "greeting": greeting}

    def send(self, session_id: str, seq: int, text: str) -> str:
        r = self.http.post(f"{API}/sessions/{session_id}/messages", headers=self._h(), json={
            "message": {"sequenceId": seq, "type": "Text", "text": text}})
        r.raise_for_status()
        return "\n\n".join(m["message"] for m in r.json().get("messages", []) if m.get("message"))

    def end(self, session_id: str) -> None:
        self.http.delete(f"{API}/sessions/{session_id}",
                         headers={**self._h(), "x-session-end-reason": "UserRequest"})


class ApexRest(SalesforceAuth):
    """Apex REST with either the External Client App token or, on a laptop, the sf CLI login."""

    def __init__(self):
        if SalesforceAuth.configured():
            super().__init__()
            self._cli_org = None
        else:
            self._cli_org = os.environ["JACK_SF_ORG"]
            self._token, self._token_at, self.domain = None, 0.0, ""
            self.http = httpx.Client(timeout=130)

    @staticmethod
    def configured() -> bool:
        return SalesforceAuth.configured() or AgentCli.configured()

    def token(self) -> str:
        if self._cli_org is None:
            return super().token()
        if not self._token or time.time() - self._token_at > 900:
            import json
            import subprocess
            def sf(*args):
                p = subprocess.run(["sf", *args, "--target-org", self._cli_org, "--json"],
                                   capture_output=True, text=True, timeout=60)
                return json.loads(p.stdout or "{}").get("result") or {}
            # sf org display masks accessToken on newer CLIs; show-access-token returns the real one.
            token = sf("org", "auth", "show-access-token").get("accessToken") or ""
            if not looks_like_session_id(token):
                raise RuntimeError("no usable session from sf org auth show-access-token; run sf org login web")
            self._token, self._token_at = token, time.time()
            self.domain = (sf("org", "display").get("instanceUrl") or "").rstrip("/")
        return self._token

    """Backup path when the org can't run agents: the same Apex research service, called over
    Apex REST. Salesforce and Claude still produce the answer; only the Agentforce reasoning
    step (topic and action selection) is skipped."""

    def ask(self, question: str) -> dict:
        headers = self._h()  # resolves the token (and, for the CLI login, the instance URL) first
        r = self.http.post(f"{self.domain}/services/apexrest/jack/advise", headers=headers,
                           json={"question": question})
        r.raise_for_status()
        a = r.json()
        sources = parse_source_lines(a.get("sources") or "")
        return {"text": a.get("text") or "", "sources": sources, "constraint": a.get("constraintKey"),
                "research": a.get("mode")}


class AgentCli:
    """The real published agent through the Salesforce CLI (`sf agent preview`), using the
    CLI's own login. No External Client App needed; good for a laptop demo. Needs `sf` on PATH
    and JACK_SF_ORG (an org alias the CLI is logged in to)."""

    API_NAME = os.environ.get("JACK_AGENT_API_NAME", "Jack_Architecture_Advisor")

    def __init__(self):
        self.org = os.environ["JACK_SF_ORG"]

    @staticmethod
    def configured() -> bool:
        import shutil
        return bool(os.environ.get("JACK_SF_ORG")) and shutil.which("sf") is not None

    def _sf(self, *args: str, timeout: int = 150) -> dict:
        import json
        import subprocess
        p = subprocess.run(["sf", "agent", "preview", *args, "--target-org", self.org,
                            "--api-name", self.API_NAME, "--json"],
                           capture_output=True, text=True, timeout=timeout)
        try:
            out = json.loads(p.stdout or "{}")
        except ValueError:
            out = {}
        if p.returncode != 0 or out.get("status", 1) != 0:
            raise RuntimeError(out.get("message") or (p.stderr or p.stdout)[-300:] or "sf agent preview failed")
        return out["result"]

    def start(self) -> dict:
        return {"session_id": self._sf("start", timeout=60)["sessionId"], "greeting": ""}

    def send(self, session_id: str, text: str) -> str:
        r = self._sf("send", "--session-id", session_id, "--utterance", text)
        return "\n\n".join(m["message"] for m in r.get("messages", []) if m.get("message"))

    def end(self, session_id: str) -> None:
        self._sf("end", "--session-id", session_id, timeout=30)
