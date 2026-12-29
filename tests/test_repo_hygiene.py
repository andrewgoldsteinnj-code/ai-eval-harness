"""Checks for the secure repo template (DECISIONS D3). Plain text parsing, no YAML dependency."""
import pathlib
import re
import subprocess

import pytest

ROOT = pathlib.Path(__file__).resolve().parent.parent
WORKFLOWS = sorted((ROOT / ".github" / "workflows").glob("*.y*ml"))
SHA_PIN = re.compile(r"^[\w.-]+/[\w./-]+@[0-9a-f]{40}$")


def requirement_pins(path):
    pins = {}
    for raw in path.read_text().splitlines():
        line = raw.split("#", 1)[0].strip()
        if not line:
            continue
        name, sep, version = line.partition("==")
        assert sep, f"{path.name}: '{line}' is not pinned with =="
        name = re.sub(r"\[.*\]", "", name).strip()
        pins[re.sub(r"[-_.]+", "-", name).lower()] = version.strip()
    return pins


def test_there_are_workflows():
    assert WORKFLOWS


@pytest.mark.parametrize("wf", WORKFLOWS, ids=lambda p: p.name)
def test_every_action_is_pinned_to_a_commit_sha(wf):
    for line in wf.read_text().splitlines():
        m = re.match(r"^\s*(?:-\s*)?uses:\s*([^\s#]+)", line)
        if m and not m.group(1).startswith("./"):
            assert SHA_PIN.match(m.group(1)), f"{wf.name}: not pinned to a full SHA: {m.group(1)}"


@pytest.mark.parametrize("wf", WORKFLOWS, ids=lambda p: p.name)
def test_workflow_token_is_read_only(wf):
    text = wf.read_text()
    assert re.search(r"^permissions:\s*$\n\s+contents:\s*read\s*$", text, re.M), (
        f"{wf.name}: needs a top-level 'permissions: contents: read'"
    )
    assert not re.search(r":\s*write\b", text), f"{wf.name}: grants a write permission"
    assert "write-all" not in text and "pull_request_target" not in text


def test_workflows_hold_no_api_keys():
    for wf in WORKFLOWS:
        assert not re.search(r"(ANTHROPIC|OPENAI|GOOGLE)_API_KEY", wf.read_text()), wf.name


def test_dependabot_watches_pip_and_actions():
    text = (ROOT / ".github" / "dependabot.yml").read_text()
    for eco in ("pip", "github-actions"):
        assert re.search(rf'package-ecosystem:\s*"?{eco}"?', text), eco


def test_codeowners_covers_sensitive_paths():
    text = (ROOT / ".github" / "CODEOWNERS").read_text()
    owned = {line.split()[0] for line in text.splitlines() if line.strip() and not line.startswith("#")}
    assert {"/.github/", "/tests/", "/.claude/", "/prices.json"} <= owned


def test_every_requirement_is_in_the_lockfile_at_the_same_version():
    direct = requirement_pins(ROOT / "requirements.txt")
    locked = requirement_pins(ROOT / "requirements-lock.txt")
    for name, version in direct.items():
        assert locked.get(name) == version, f"{name}=={version} missing or different in requirements-lock.txt"


def test_dev_requirements_are_pinned():
    assert requirement_pins(ROOT / "requirements-dev.txt")


def test_ci_installs_from_the_lockfile_and_scans_it():
    ci = (ROOT / ".github" / "workflows" / "ci.yml").read_text()
    assert "-r requirements-lock.txt" in ci
    assert "requirements.txt:requirements-lock.txt" in ci
    assert "scripts/osv_gate.py" in ci


def test_no_secret_files_or_logs_tracked():
    # Checks what git tracks, so local run logs in the gitignored logs/ folder don't trip it.
    tracked = subprocess.run(["git", "ls-files"], cwd=ROOT, capture_output=True, text=True, check=True).stdout.split()
    bad = [f for f in tracked if pathlib.Path(f).name.startswith(".env")
           or pathlib.Path(f).suffix in {".pem", ".key", ".eval"}]
    assert not bad, bad


def test_run_logs_are_gitignored():
    assert "logs/" in (ROOT / ".gitignore").read_text().splitlines()


def test_no_symlinks_are_tracked():
    # A symlink to a local folder (such as a virtual environment) is a dangling link for everyone else.
    # The ignore rule `.venv/` only matches a folder, so a `.venv` symlink slipped past it once.
    out = subprocess.run(["git", "ls-files", "-s"], cwd=ROOT, capture_output=True, text=True, check=True).stdout
    links = [line.split("\t", 1)[1] for line in out.splitlines() if line.startswith("120000")]
    assert not links, links


def test_venv_is_ignored_whether_folder_or_symlink():
    assert ".venv" in (ROOT / ".gitignore").read_text().splitlines()
