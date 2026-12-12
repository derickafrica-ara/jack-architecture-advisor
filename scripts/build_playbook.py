"""Generate the Salesforce static resource from playbook/*.yaml.

    python scripts/build_playbook.py          # write
    python scripts/build_playbook.py --check  # CI: fail if the resource is out of date
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from jack import playbook  # noqa: E402

out = playbook.to_json(playbook.load())
if "--check" in sys.argv:
    current = playbook.STATIC_RESOURCE.read_text() if playbook.STATIC_RESOURCE.exists() else ""
    if current != out:
        sys.exit("JackPlaybook.json is out of date: run make playbook")
    print("playbook resource up to date")
else:
    playbook.STATIC_RESOURCE.write_text(out)
    print(f"wrote {playbook.STATIC_RESOURCE.relative_to(playbook.ROOT)}")
