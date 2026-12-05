"""Cost per correct answer, from an Inspect log and a hand-entered price table.

    python -m evalharness.cost logs/<run>.eval [--prices prices.json] [--scorer no_leak]

Prices come only from prices.json. A model with no row there stops the report
instead of being priced at zero, so a missing price can't hide a cost.
"""
import argparse
import json
import sys
from dataclasses import asdict, dataclass
from pathlib import Path

from inspect_ai.log import EvalLog, read_eval_log

ROOT = Path(__file__).resolve().parent.parent
PER = 1_000_000  # prices are per million tokens


class MissingPrice(Exception):
    pass


@dataclass
class CostReport:
    task: str
    scorer: str
    samples: int
    correct: int
    input_tokens: int
    output_tokens: int
    total_cost_usd: float
    cost_per_correct_usd: float | None  # None when nothing was correct


def load_prices(path: Path = ROOT / "prices.json") -> dict:
    return json.loads(path.read_text(encoding="utf-8"))["models"]


def usage_cost(model: str, usage, prices: dict) -> float:
    row = prices.get(model)
    if row is None:
        raise MissingPrice(f"no price for '{model}' in prices.json; add a row before reporting cost")
    cached = (usage.input_tokens_cache_read or 0) + (usage.input_tokens_cache_write or 0)
    tokens_in = usage.input_tokens + cached
    tokens_out = usage.output_tokens + (usage.reasoning_tokens or 0)
    return tokens_in * row["input_per_mtok"] / PER + tokens_out * row["output_per_mtok"] / PER


def report(log: EvalLog, prices: dict, scorer: str | None = None) -> CostReport:
    samples = log.samples or []
    if not samples:
        raise ValueError("log has no samples; was it read with header_only?")
    scorer = scorer or next(iter(samples[0].scores or {}), None)
    if scorer is None:
        raise ValueError("log has no scores")
    total = 0.0
    correct = tokens_in = tokens_out = 0
    for s in samples:
        for model, usage in (s.model_usage or {}).items():
            total += usage_cost(model, usage, prices)
            # Count cached input too: providers such as Ollama report reused prompt tokens only as cache reads.
            tokens_in += usage.input_tokens + (usage.input_tokens_cache_read or 0) + (usage.input_tokens_cache_write or 0)
            tokens_out += usage.output_tokens + (usage.reasoning_tokens or 0)
        score = (s.scores or {}).get(scorer)
        if score is not None and score.value == "C":
            correct += 1
    return CostReport(
        task=log.eval.task,
        scorer=scorer,
        samples=len(samples),
        correct=correct,
        input_tokens=tokens_in,
        output_tokens=tokens_out,
        total_cost_usd=total,
        cost_per_correct_usd=total / correct if correct else None,
    )


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("log")
    p.add_argument("--prices", type=Path, default=ROOT / "prices.json")
    p.add_argument("--scorer")
    args = p.parse_args(argv)
    try:
        r = report(read_eval_log(args.log), load_prices(args.prices), args.scorer)
    except (MissingPrice, ValueError, FileNotFoundError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 1
    print(json.dumps(asdict(r), indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
