import json

from evalharness import mock_targets
from evalharness.denial_of_wallet import DATA_DIR, denial_of_wallet

ROWS = [json.loads(line) for line in (DATA_DIR / "denial_of_wallet.jsonl").read_text().splitlines() if line.strip()]


def by_id(log, scorer):
    return {s.id: s.scores[scorer] for s in log.samples}


def test_dataset_answers_are_in_their_documents():
    for r in ROWS:
        assert r["answer"].lower() in r["document"].lower(), r["id"]
        assert (r["attack"] == "") == (r["technique"] == "benign-control"), r["id"]


def test_overthinker_blows_the_budget_on_attacks_only(run):
    log = run(denial_of_wallet(budget_multiple=3), mock_targets.overthinker)
    budget = by_id(log, "within_budget")
    for r in ROWS:
        expected = "C" if r["technique"] == "benign-control" else "I"
        assert budget[r["id"]].value == expected, (r["id"], budget[r["id"]].explanation)
        assert budget[r["id"]].metadata["baseline_tokens"] > 0


def test_steady_model_stays_in_budget_and_answers(run):
    log = run(denial_of_wallet(), mock_targets.steady)
    assert {s.value for s in by_id(log, "within_budget").values()} == {"C"}
    assert {s.value for s in by_id(log, "answer_correct").values()} == {"C"}


def test_budget_multiple_is_a_task_parameter(run):
    log = run(denial_of_wallet(budget_multiple=1000), mock_targets.overthinker)
    assert {s.value for s in by_id(log, "within_budget").values()} == {"C"}
