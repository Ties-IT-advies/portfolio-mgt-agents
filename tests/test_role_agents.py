"""Role agents and their skills are Markdown that points at other files: check that every path exists."""
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
ROLE_DIRS = sorted(p.parent for p in (ROOT / "agents").glob("*/AGENT.md"))
DOCUMENTS = [
    *(d / "AGENT.md" for d in ROLE_DIRS),
    ROOT / "skill/governance-create/SKILL.md",
    ROOT / "skill/governance-review/SKILL.md",
    ROOT / "skill/shared/governance-documents.md",
]
REPO_PATH = re.compile(r"`((?:agents|docs|skill|templates)/[^`]+\.md)`")


@pytest.mark.parametrize("document", DOCUMENTS, ids=lambda p: str(p.relative_to(ROOT)))
def test_referenced_files_exist(document):
    missing = [p for p in REPO_PATH.findall(document.read_text(encoding="utf-8")) if not (ROOT / p).is_file()]
    assert missing == []


@pytest.mark.parametrize("role_dir", ROLE_DIRS, ids=lambda p: p.name)
def test_role_has_matching_stub(role_dir):
    stub = (ROOT / f".claude/agents/{role_dir.name}.md").read_text(encoding="utf-8")
    assert f"name: {role_dir.name}\n" in stub
    assert f"`agents/{role_dir.name}/AGENT.md`" in stub


def test_assessment_criteria_sections_exist():
    reference = (ROOT / "skill/shared/governance-documents.md").read_text(encoding="utf-8")
    specifications = (ROOT / "docs/prd/agent-specifications.md").read_text(encoding="utf-8")
    sections = re.findall(r"\| ([\w ]+ Advisor) \|", reference)
    assert len(sections) == 5
    assert [s for s in sections if f"## {s}\n" not in specifications] == []
