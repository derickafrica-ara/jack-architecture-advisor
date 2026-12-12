"""The chat page's example asks route the way their labels say."""
import re
from pathlib import Path

from jack import playbook


def test_example_questions_match_their_labels():
    html = Path("web/index.html").read_text()
    examples = re.findall(r'\{ q: "(.*?)", tag: "(Prepared|Live research)" \}', html)
    assert len(examples) >= 4
    constraints = playbook.load()["constraints"]
    for q, tag in examples:
        hit = playbook.match(q, constraints)
        assert (hit is not None) == (tag == "Prepared"), (q, hit and hit["key"])
