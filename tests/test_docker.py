"""The offline Ollama setup in docker/ (DECISIONS D17). Text checks only: no Docker needed."""
import re
from pathlib import Path

DOCKER = Path(__file__).resolve().parent.parent / "docker"
COMPOSE = (DOCKER / "compose.yml").read_text(encoding="utf-8")
DOCKERFILE = (DOCKER / "Dockerfile").read_text(encoding="utf-8")


def _service(name: str) -> str:
    m = re.search(rf"^  {name}:\n(.*?)(?=^  \w|^\w)", COMPOSE, re.S | re.M)
    assert m, name
    return m.group(1)


def test_images_are_pinned_by_digest():
    for line in COMPOSE.splitlines() + DOCKERFILE.splitlines():
        if line.strip().startswith(("image:", "FROM ")):
            assert re.search(r"@sha256:[0-9a-f]{64}", line), line


def test_ollama_version_matches_the_one_the_results_used():
    assert "ollama/ollama:0.40.21@" in COMPOSE


def test_serving_and_running_evals_have_no_way_out():
    assert re.search(r"^  offline:\n    internal: true", COMPOSE, re.M)
    for name in ("ollama", "harness"):
        assert "networks: [offline]" in _service(name)


def test_only_the_pull_service_is_online_and_it_is_opt_in():
    pull = _service("pull")
    assert "networks: [online]" in pull and "profiles: [pull]" in pull
    assert "online" not in _service("ollama") + _service("harness")


def test_nothing_is_published_on_the_host():
    assert not re.search(r"^\s*ports:", COMPOSE, re.M)


def test_containers_are_locked_down():
    for name in ("ollama", "harness", "pull"):
        block = _service(name)
        assert "cap_drop: [ALL]" in block, name
        assert "no-new-privileges:true" in block, name
    assert "read_only: true" in _service("ollama") and "read_only: true" in _service("harness")


def test_harness_image_runs_as_a_non_root_user_and_copies_no_secrets():
    assert re.search(r"^USER runner", DOCKERFILE, re.M)
    assert "COPY . " not in DOCKERFILE
    ignore = (DOCKER.parent / ".dockerignore").read_text(encoding="utf-8")
    for pattern in (".env*", ".git", ".venv"):
        assert pattern in ignore
