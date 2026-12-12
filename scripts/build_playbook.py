"""Generate Salesforce metadata from playbook/*.yaml.

* staticresources/JackPlaybook.json: the playbook the Apex service reads
* cspTrustedSites/Jack_*: Trusted URLs for source domains and hosts, so Agentforce shows source links

    python scripts/build_playbook.py          # write
    python scripts/build_playbook.py --check  # CI: fail if anything is out of date
"""
import re
import sys
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from jack import playbook  # noqa: E402

CSP_DIR = playbook.ROOT / "force-app/main/default/cspTrustedSites"
CSP = """<?xml version="1.0" encoding="UTF-8"?>
<CspTrustedSite xmlns="http://soap.sforce.com/2006/04/metadata">
    <context>All</context>
    <description>Jack source link host. Generated from playbook/sources.yaml.</description>
    <endpointUrl>{url}</endpointUrl>
    <isActive>true</isActive>
    <isApplicableToConnectSrc>false</isApplicableToConnectSrc>
    <isApplicableToFontSrc>false</isApplicableToFontSrc>
    <isApplicableToFrameSrc>false</isApplicableToFrameSrc>
    <isApplicableToImgSrc>false</isApplicableToImgSrc>
    <isApplicableToMediaSrc>false</isApplicableToMediaSrc>
    <isApplicableToStyleSrc>false</isApplicableToStyleSrc>
</CspTrustedSite>
"""


def csp_files() -> dict:
    src = yaml.safe_load((playbook.PLAYBOOK_DIR / "sources.yaml").read_text())
    urls = []
    for d in src["allowed_domains"]:
        urls += [f"https://{d}", f"https://*.{d}"]
    urls += [f"https://{h}" for h in src.get("trusted_hosts", [])]
    out = {}
    for url in dict.fromkeys(urls):
        host = url.removeprefix("https://")
        wild = host.startswith("*.")
        name = "Jack_" + re.sub(r"[^A-Za-z0-9]", "_", host.removeprefix("*.")) + ("_sub" if wild else "")
        out[f"{name}.cspTrustedSite-meta.xml"] = CSP.format(url=url)
    return out


resource = playbook.to_json(playbook.load())
sites = csp_files()
if "--check" in sys.argv:
    current = playbook.STATIC_RESOURCE.read_text() if playbook.STATIC_RESOURCE.exists() else ""
    if current != resource:
        sys.exit("JackPlaybook.json is out of date: run make playbook")
    have = {p.name: p.read_text() for p in CSP_DIR.glob("*.xml")} if CSP_DIR.exists() else {}
    if have != sites:
        sys.exit("cspTrustedSites are out of date: run make playbook")
    print("playbook resource and trusted URLs up to date")
else:
    playbook.STATIC_RESOURCE.write_text(resource)
    CSP_DIR.mkdir(parents=True, exist_ok=True)
    for p in CSP_DIR.glob("*.xml"):
        p.unlink()
    for name, body in sites.items():
        (CSP_DIR / name).write_text(body)
    print(f"wrote {playbook.STATIC_RESOURCE.relative_to(playbook.ROOT)} and {len(sites)} trusted URLs")
