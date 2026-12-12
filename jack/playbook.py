"""Load the playbook (baseline + constraints) and match a question to a constraint.

The same matcher runs in Apex (JackPlaybook.cls); tests keep the two in step through
the shared JSON static resource that scripts/build_playbook.py generates.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
PLAYBOOK_DIR = ROOT / "playbook"
STATIC_RESOURCE = ROOT / "force-app/main/default/staticresources/JackPlaybook.json"
TAGS = {"Fact", "Assumption", "Synthetic"}


def load() -> dict:
    baseline = yaml.safe_load((PLAYBOOK_DIR / "baseline.yaml").read_text())
    constraints = yaml.safe_load((PLAYBOOK_DIR / "constraints.yaml").read_text())["constraints"]
    system_prompt = (PLAYBOOK_DIR / "system_prompt.md").read_text()
    sources = yaml.safe_load((PLAYBOOK_DIR / "sources.yaml").read_text())
    return {"baseline": baseline, "constraints": constraints, "system_prompt": system_prompt,
            "allowed_domains": sources["allowed_domains"]}


def to_json(pb: dict) -> str:
    return json.dumps(pb, indent=1, sort_keys=True, ensure_ascii=False) + "\n"


def normalize(text: str) -> str:
    return " " + re.sub(r"[^a-z0-9]+", " ", text.lower()).strip() + " "


def match(question: str, constraints: list[dict]) -> dict | None:
    """Pick the constraint whose keywords appear most in the question. Ties go to the
    longest matched keyword. None means no preloaded constraint fits."""
    q = normalize(question)
    best, best_score = None, (0, 0)
    for c in constraints:
        hits = [k for k in c["keywords"] if normalize(k) in q]
        score = (len(hits), max((len(k) for k in hits), default=0))
        if score > best_score:
            best, best_score = c, score
    return best


def claims(pb: dict):
    """Every tagged claim in the playbook, for validation."""
    for comp in pb["baseline"]["components"]:
        if "tag" in comp:
            yield comp
    for c in pb["constraints"]:
        for section in ("changes", "stays", "facts"):
            yield from c.get(section, [])
