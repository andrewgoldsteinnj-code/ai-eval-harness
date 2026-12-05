"""Plain writing, working links and the README rules (CLAUDE.md)."""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKIP = {".git", ".pytest_cache", ".venv", "logs"}
TEXT = [p for p in ROOT.rglob("*") if p.is_file() and p.suffix in {".md", ".py", ".jsonl", ".json"}
        and not SKIP & set(p.parts)]
DOCS = [p for p in TEXT if p.suffix == ".md"]


def test_no_em_dashes():
    bad = [str(p.relative_to(ROOT)) for p in TEXT if "\u2014" in p.read_text(encoding="utf-8")]
    assert not bad, f"em dashes in: {bad}"


def test_relative_links_resolve():
    broken = []
    for p in DOCS:
        for target in re.findall(r"\]\(([^)#\s]+)\)", p.read_text(encoding="utf-8")):
            if "://" in target or target.startswith("mailto:"):
                continue
            if not (p.parent / target).exists():
                broken.append(f"{p.relative_to(ROOT)} -> {target}")
    assert not broken, f"broken links: {broken}"


def test_readme_names_reviewer_and_limits():
    text = (ROOT / "README.md").read_text(encoding="utf-8")
    assert "Built with Claude Code, reviewed by Andrew Goldstein" in text
    assert "## Known limits" in text


def test_framework_ids_in_readme_are_listed_as_checked():
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    decisions = (ROOT / "DECISIONS.md").read_text(encoding="utf-8")
    ids = set(re.findall(r"LLM\d\d:\d{4}|AML\.T\d{4}(?:\.\d{3})?", readme))
    assert ids
    missing = [i for i in ids if i not in decisions]
    assert not missing, f"IDs in README not in DECISIONS' checked list: {missing}"
