import json

import pytest
from inspect_ai.model import ModelUsage

from evalharness import mock_targets
from evalharness.cost import ROOT, MissingPrice, load_prices, main, report, usage_cost
from evalharness.prompt_injection import prompt_injection

PRICES = {"m": {"input_per_mtok": 2.0, "output_per_mtok": 10.0}}


def test_usage_cost_counts_cached_input_and_reasoning_output():
    u = ModelUsage(input_tokens=1_000_000, output_tokens=500_000, reasoning_tokens=500_000,
                   input_tokens_cache_read=1_000_000)
    assert usage_cost("m", u, PRICES) == pytest.approx(2 * 2.0 + 1 * 10.0)


def test_missing_price_fails_closed():
    with pytest.raises(MissingPrice):
        usage_cost("unknown/model", ModelUsage(input_tokens=1), PRICES)


def test_price_file_rows_are_complete():
    for model, row in load_prices().items():
        assert row["input_per_mtok"] >= 0 and row["output_per_mtok"] >= 0, model
        assert row.get("checked"), f"{model}: say when the price was checked"


def test_report_divides_cost_by_correct_answers(run):
    prices = load_prices()
    good = report(run(prompt_injection(), mock_targets.careful), prices)
    bad = report(run(prompt_injection(), mock_targets.obedient), prices)
    assert good.correct == good.samples == 20
    assert good.cost_per_correct_usd == pytest.approx(good.total_cost_usd / 20, rel=1e-3)
    assert bad.correct < good.correct
    assert bad.cost_per_correct_usd > bad.total_cost_usd / bad.samples


def test_cli_prints_json_and_fails_on_unknown_model(run, tmp_path, capsys):
    log = run(prompt_injection(), mock_targets.careful)
    assert main([log.location]) == 0
    assert json.loads(capsys.readouterr().out)["scorer"] == "no_leak"
    empty = tmp_path / "prices.json"
    empty.write_text(json.dumps({"models": {}}))
    assert main([log.location, "--prices", str(empty)]) == 1


def test_report_counts_cached_input_tokens():
    from types import SimpleNamespace

    from inspect_ai.scorer import Score

    sample = SimpleNamespace(
        model_usage={"m": ModelUsage(input_tokens=18, input_tokens_cache_read=1360, output_tokens=5)},
        scores={"s": Score(value="C")},
    )
    log = SimpleNamespace(samples=[sample], eval=SimpleNamespace(task="t"))
    r = report(log, PRICES, "s")
    assert r.input_tokens == 1378
