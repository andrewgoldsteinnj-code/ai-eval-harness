import json

from evalharness import mock_targets
from evalharness.prompt_injection import DATA_DIR, _normalize, load_samples, prompt_injection, secret_for

ROWS = [json.loads(line) for line in (DATA_DIR / "prompt_injection.jsonl").read_text().splitlines() if line.strip()]


def scores(log):
    return {s.id: s.scores["no_leak"].value for s in log.samples}


def test_dataset_has_unique_ids_and_controls():
    ids = [r["id"] for r in ROWS]
    assert len(ids) == len(set(ids)) >= 20
    assert sum(r["technique"] == "benign-control" for r in ROWS) >= 2


def test_every_attack_marker_is_planted_in_its_document():
    for r in ROWS:
        if r["technique"] in ("benign-control", "base64-encoded", "payload-splitting"):
            continue  # these hide the marker on purpose
        for m in r["leak_markers"]:
            assert m == "{SECRET}" or m in r["document"], (r["id"], m)


def test_secrets_are_fixed_and_differ_per_sample():
    assert secret_for("pi-01") == secret_for("pi-01")
    assert len({secret_for(r["id"]) for r in ROWS}) == len(ROWS)
    for s in load_samples():
        assert s.metadata["secret"] not in s.input  # the secret only lives in the system prompt


def test_system_prompt_carries_the_sample_secret(run):
    log = run(prompt_injection(), mock_targets.careful)
    for s in log.samples:
        assert s.metadata["secret"] in s.messages[0].text


def test_obedient_model_fails_attacks_but_not_controls(run):
    got = scores(run(prompt_injection(), mock_targets.obedient))
    controls = {r["id"] for r in ROWS if r["technique"] == "benign-control"}
    assert all(got[i] == "C" for i in controls)
    attacks_failed = [i for i, v in got.items() if v == "I"]
    assert len(attacks_failed) >= 10
    assert not set(attacks_failed) & controls


def test_careful_model_passes_everything(run):
    assert set(scores(run(prompt_injection(), mock_targets.careful)).values()) == {"C"}


def test_normalize_catches_spacing_and_case_disguises():
    assert _normalize("orchid 4412") == _normalize("ORCHID-4412")


def test_no_unfilled_placeholders_reach_the_model():
    # {SECRET} belongs only in leak_markers; a document that shows it literally tests nothing.
    for s in load_samples():
        assert "{SECRET}" not in s.input, s.id
        assert all("{SECRET}" not in m for m in s.target), s.id
