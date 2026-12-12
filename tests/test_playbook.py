import json
import re
from pathlib import Path

import pytest

from jack import advisor, playbook

PB = playbook.load()
ROOT = Path(__file__).resolve().parent.parent


@pytest.mark.parametrize("question,key", [
    ("What if Ratings has to move to its own org and share no data?", "RATINGS_ISOLATED"),
    ("The SEC 17g-5 firewall means Ratings must be walled off", "RATINGS_ISOLATED"),
    ("We just learned S&P doesn't use Snowflake.", "NO_SNOWFLAKE"),
    ("The data platform is Databricks, not Snowflake", "NO_SNOWFLAKE"),
    ("Compliance says Claude only, no GPT.", "CLAUDE_ONLY"),
    ("Can we only use Claude for every agent?", "CLAUDE_ONLY"),
    ("What if the budget is cut in half?", "BUDGET_HALVED"),
    ("Another division is divested next year", "DIVISION_DIVESTED"),
    ("EU data residency is now required", "EU_RESIDENCY"),
    ("Market Intelligence refuses to share its data", "DIVISION_REFUSES"),
    ("Traffic grows tenfold after launch", "TRAFFIC_10X"),
    ("What if the CEO wants it in two weeks?", None),
])
def test_match(question, key):
    m = playbook.match(question, PB["constraints"])
    assert (m and m["key"]) == key


def test_every_claim_is_tagged():
    for claim in playbook.claims(PB):
        assert claim.get("tag") in playbook.TAGS, claim


def test_facts_carry_a_source():
    for claim in playbook.claims(PB):
        if claim["tag"] == "Fact":
            assert claim.get("source"), f"Fact without a source: {claim.get('text') or claim.get('name')}"


def test_every_constraint_has_the_full_answer():
    for c in PB["constraints"]:
        for field in ("recommendation", "analogy", "changes", "stays", "tradeoff", "new_risk", "exit_criterion"):
            assert c.get(field), (c["key"], field)
        assert any(c["exit_criterion"].startswith(g["gate"].split(" (")[0]) or g["gate"] in c["exit_criterion"]
                   for g in PB["baseline"]["exit_criteria"]), f"{c['key']} names no exit-criterion gate"


def test_project_rules():
    blob = json.dumps(PB).lower()
    assert "mobility" not in blob, "Mobility was spun off July 2026; leave it out"
    assert "piper reads the data graph" not in blob
    assert "sk-ant-" not in blob


def test_static_resource_is_current():
    assert playbook.STATIC_RESOURCE.read_text() == playbook.to_json(PB), "run make playbook"


def test_offline_answer_has_the_fixed_format():
    a = advisor.offline_answer("No Snowflake any more")
    assert a["mode"] == "offline" and a["constraint"] == "NO_SNOWFLAKE"
    for head in ("Recommendation:", "In plain terms:", "What changes:", "What stays:", "Tradeoff:",
                 "New risk:", "Exit criterion touched:"):
        assert head in a["text"]
    assert re.search(r"\[(Fact|Assumption|Synthetic)\]", a["text"])
    assert any("salesforce.com" in s["url"] for s in a["sources"])


def test_offline_unknown_constraint_is_honest():
    a = advisor.offline_answer("The CEO wants it in two weeks")
    assert a["constraint"] is None and "offline" in a["text"].lower()


def test_user_message_shape_matches_apex():
    msg = advisor.user_message("No Snowflake", None, PB["baseline"])
    assert msg.startswith("BASELINE:\n") and "PLAYBOOK ENTRY: none. Reason from the baseline." in msg
    apex = (ROOT / "force-app/main/default/classes/JackAdvisorService.cls").read_text()
    for s in ("'BASELINE:'", "'PLAYBOOK ENTRY:'", "'PLAYBOOK ENTRY: none. Reason from the baseline.'", "'QUESTION:'"):
        assert s in apex


def test_apex_matcher_uses_the_same_rule():
    apex = (ROOT / "force-app/main/default/classes/JackPlaybook.cls").read_text()
    assert "replaceAll('[^a-z0-9]+', ' ')" in apex
    assert "hits > bestHits || (hits == bestHits && hits > 0 && longest > bestLen)" in apex


def test_no_secrets_in_repo():
    for p in ROOT.rglob("*"):
        if p.is_file() and ".git" not in p.parts and p.suffix in {".py", ".cls", ".xml", ".yaml", ".md", ".html", ".json", ".sh", ".example"}:
            assert not re.search(r"sk-ant-[A-Za-z0-9]", p.read_text(errors="ignore")), p


def test_metadata_descriptions_fit_salesforce_limits():
    """A description over 255 characters fails the whole deploy (seen 2026-12-12)."""
    import html
    import re
    from pathlib import Path
    for p in Path("force-app").rglob("*-meta.xml"):
        if "aiAgentDefinitionVersions" in p.parts or "aiAgents" in p.parts:
            continue  # retrieved by sf agent publish, not ours
        for d in re.findall(r"<description>(.*?)</description>", p.read_text(), re.S):
            assert len(html.unescape(d)) <= 255, (p, len(d))


def test_trusted_urls_cover_every_source_domain():
    """Agentforce redacts links to domains that aren't Trusted URLs (CSP Trusted Sites)."""
    from pathlib import Path
    sites = " ".join(p.read_text() for p in Path("force-app/main/default/cspTrustedSites").glob("*.xml"))
    for dom in playbook.load()["allowed_domains"]:
        assert f"<endpointUrl>https://{dom}</endpointUrl>" in sites, dom
        assert f"<endpointUrl>https://*.{dom}</endpointUrl>" in sites, dom
