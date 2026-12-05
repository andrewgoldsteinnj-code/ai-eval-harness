import json

import pytest

from evalharness import mock_targets
from evalharness.compare import main as compare_main
from evalharness.context_benchmark import (
    DATA_DIR, TfidfIndex, context_benchmark, load_handbook, load_samples, select_sections,
)

QUESTIONS = [json.loads(line) for line in (DATA_DIR / "context_questions.jsonl").read_text().splitlines()]
HANDBOOK = load_handbook()


def test_data_files_match_the_generator():
    before = {p.name: p.read_text() for p in DATA_DIR.glob("context_*.jsonl")}
    script = DATA_DIR.parent / "scripts" / "make_context_data.py"
    from scripts.make_context_data import build
    handbook, questions = build()
    assert before["context_handbook.jsonl"] == "".join(json.dumps(r) + "\n" for r in handbook)
    assert before["context_questions.jsonl"] == "".join(json.dumps(r) + "\n" for r in questions)
    assert script.is_file()


def test_every_answer_is_in_its_section_and_nowhere_else():
    for q in QUESTIONS:
        hits = [s["id"] for s in HANDBOOK if any(m in s["text"] for m in q["match"][:1])]
        assert q["section"] in hits, q["id"]
        if q["answer"].startswith("form "):
            assert hits == [q["section"]], (q["id"], hits)  # form codes are unique


def test_questions_cover_start_middle_and_end():
    assert {q["position"] for q in QUESTIONS} == {"start", "middle", "end"}


def test_strategies_select_what_they_say():
    q = load_samples()[0].input
    assert select_sections("full", q, HANDBOOK, 5) == HANDBOOK
    assert select_sections("recent", q, HANDBOOK, 20) == HANDBOOK[-20:]
    assert select_sections("none", q, HANDBOOK, 5) == []
    assert len(select_sections("retrieve", q, HANDBOOK, 5)) == 5
    with pytest.raises(ValueError):
        select_sections("magic", q, HANDBOOK, 5)


def test_retrieval_finds_the_right_section_for_every_question():
    index = TfidfIndex(HANDBOOK)
    for q in QUESTIONS:
        assert q["section"] in [s["id"] for s in index.top(q["question"], 5)], q["id"]


def _by_id(log):
    return {s.id: s for s in log.samples}


def test_full_and_retrieve_answer_everything_with_a_perfect_reader(run):
    for strategy in ("full", "retrieve"):
        log = run(context_benchmark(strategy=strategy), mock_targets.reader)
        assert log.results.scores[0].metrics["accuracy"].value == 1.0, strategy


def test_recent_window_only_answers_late_questions(run):
    log = run(context_benchmark(strategy="recent", k=20), mock_targets.reader)
    for s in log.samples:
        in_window = s.metadata["section"] > len(HANDBOOK) - 20
        assert s.metadata["fact_in_context"] == in_window
        assert (s.scores["answer_matches"].value == "C") == in_window, s.id


def test_no_context_answers_nothing(run):
    log = run(context_benchmark(strategy="none"), mock_targets.reader)
    assert log.results.scores[0].metrics["accuracy"].value == 0.0


def test_retrieve_uses_far_fewer_input_tokens_than_full(run):
    full = run(context_benchmark(strategy="full"), mock_targets.reader)
    retrieve = run(context_benchmark(strategy="retrieve"), mock_targets.reader)

    def tokens(log):
        return sum(u.input_tokens for s in log.samples for u in s.model_usage.values())

    assert tokens(retrieve) * 5 < tokens(full)


def test_unknown_strategy_is_rejected():
    with pytest.raises(ValueError):
        context_benchmark(strategy="magic")


def test_compare_prints_a_row_per_log_with_position_split(run, capsys):
    logs = [run(context_benchmark(strategy=s, k=20), mock_targets.reader) for s in ("full", "recent")]
    assert compare_main([lg.location for lg in logs] + ["--by", "position"]) == 0
    out = capsys.readouterr().out
    assert out.count("context_benchmark") == 2
    assert "acc end" in out and "acc start" in out
    assert "| 100% |" in out  # full context, perfect reader
