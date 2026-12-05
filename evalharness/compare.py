"""Side-by-side table of several Inspect runs: accuracy, tokens, time and cost.

    python -m evalharness.compare logs/*.eval [--by position] [--prices prices.json]

Prints a markdown table, one row per log. `--by` adds accuracy split by a field in
each score's metadata (for example `position` in the context benchmark).
"""
import argparse
import statistics
import sys
from collections import defaultdict
from pathlib import Path

from inspect_ai.log import EvalLog, read_eval_log

from evalharness.cost import ROOT, MissingPrice, load_prices, report


def _args(log: EvalLog) -> str:
    args = log.eval.task_args or {}
    return ", ".join(f"{k}={v}" for k, v in sorted(args.items())) or "default"


def row(log: EvalLog, prices: dict, by: str | None = None) -> dict:
    r = report(log, prices)
    samples = log.samples or []
    times = [s.working_time for s in samples if s.working_time is not None]
    out = {
        "task": log.eval.task,
        "args": _args(log),
        "model": log.eval.model,
        "accuracy": r.correct / r.samples,
        "input_tokens_per_sample": r.input_tokens / r.samples,
        "output_tokens_per_sample": r.output_tokens / r.samples,
        "seconds_per_sample": statistics.mean(times) if times else None,
        "cost_per_correct_usd": r.cost_per_correct_usd,
    }
    if by:
        groups = defaultdict(list)
        for s in samples:
            score = (s.scores or {}).get(r.scorer)
            if score is not None:
                groups[(score.metadata or {}).get(by)].append(score.value == "C")
        out["by"] = {str(k): sum(v) / len(v) for k, v in sorted(groups.items(), key=lambda kv: str(kv[0]))}
    return out


def _fmt(x, kind: str) -> str:
    if x is None:
        return "n/a"
    if kind == "pct":
        return f"{x:.0%}"
    if kind == "usd":
        return f"${x:.6f}"
    return f"{x:,.1f}" if isinstance(x, float) else str(x)


def table(rows: list[dict]) -> str:
    by_keys = sorted({k for r in rows for k in r.get("by", {})})
    head = ["task", "args", "model", "accuracy", "input tok/sample", "output tok/sample", "s/sample", "cost/correct"]
    head += [f"acc {k}" for k in by_keys]
    lines = ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
    for r in rows:
        cells = [r["task"], r["args"], r["model"], _fmt(r["accuracy"], "pct"),
                 _fmt(r["input_tokens_per_sample"], ""), _fmt(r["output_tokens_per_sample"], ""),
                 _fmt(r["seconds_per_sample"], ""), _fmt(r["cost_per_correct_usd"], "usd")]
        cells += [_fmt(r.get("by", {}).get(k), "pct") for k in by_keys]
        lines.append("| " + " | ".join(cells) + " |")
    return "\n".join(lines)


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("logs", nargs="+")
    p.add_argument("--by")
    p.add_argument("--prices", type=Path, default=ROOT / "prices.json")
    a = p.parse_args(argv)
    try:
        prices = load_prices(a.prices)
        rows = [row(read_eval_log(path), prices, a.by) for path in a.logs]
    except (MissingPrice, ValueError, FileNotFoundError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 1
    print(table(rows))
    return 0


if __name__ == "__main__":
    sys.exit(main())
