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
    """Backup path when the org can't run agents: the same Apex research service, called over
    Apex REST. Salesforce and Claude still produce the answer; only the Agentforce reasoning
    step (topic and action selection) is skipped."""

    def ask(self, question: str) -> dict:
        r = self.http.post(f"{self.domain}/services/apexrest/jack/advise", headers=self._h(),
                           json={"question": question})
        r.raise_for_status()
        a = r.json()
        sources = [{"title": line, "url": line} for line in (a.get("sources") or "").splitlines() if line.strip()]
        return {"text": a.get("text") or "", "sources": sources, "constraint": a.get("constraintKey"),
                "research": a.get("mode")}
