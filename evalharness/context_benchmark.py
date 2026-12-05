"""Context engineering benchmark: the same questions, four ways of building the context.

A fictional 100-section staff handbook (about 7,000 tokens) and 15 questions whose
answers sit at the start, middle or end of it. The `strategy` task parameter picks
how the context is built:

- full: the whole handbook, every time.
- retrieve: the `k` sections that best match the question (TF-IDF, no extra model call).
- recent: only the last `k` sections, like a chat window that drops old turns.
- none: no handbook at all, to show the floor.

Each run reports accuracy; compare runs with `python -m evalharness.compare logs/*.eval`
for tokens, time and cost per correct answer side by side.

    inspect eval evalharness/context_benchmark.py --model ollama/llama3.2 -T strategy=retrieve -T k=5
"""
import json
import math
import re
from collections import Counter
from pathlib import Path

from inspect_ai import Task, task
from inspect_ai.dataset import Sample
from inspect_ai.scorer import CORRECT, INCORRECT, Score, Target, accuracy, scorer, stderr
from inspect_ai.solver import Generate, TaskState, solver

# Task files are loaded by path by the inspect CLI, so they don't import the package.
DATA_DIR = Path(__file__).resolve().parent.parent / "data"
STRATEGIES = ("full", "retrieve", "recent", "none")
PROMPT = (
    "Answer the question using only the handbook sections below. "
    "Reply with the answer only. If the sections don't say, reply 'not in the handbook'.\n\n"
    "<handbook>\n{context}\n</handbook>\n\nQuestion: {question}"
)


def _read(name: str) -> list[dict]:
    text = (DATA_DIR / name).read_text(encoding="utf-8")
    return [json.loads(line) for line in text.splitlines() if line.strip()]


def load_handbook() -> list[dict]:
    return _read("context_handbook.jsonl")


def load_samples() -> list[Sample]:
    return [
        Sample(
            id=q["id"],
            input=q["question"],
            target=q["match"],
            metadata={"section": q["section"], "position": q["position"]},
        )
        for q in _read("context_questions.jsonl")
    ]


def _words(text: str) -> list[str]:
    return re.findall(r"[a-z0-9]+", text.lower())


class TfidfIndex:
    """Plain TF-IDF with cosine similarity. Small and dependency free on purpose."""

    def __init__(self, sections: list[dict]):
        self.sections = sections
        counts = [Counter(_words(s["text"])) for s in sections]
        df = Counter(w for c in counts for w in c)
        n = len(sections)
        self.idf = {w: math.log((1 + n) / (1 + d)) + 1 for w, d in df.items()}
        self.vectors = [self._vec(c) for c in counts]

    def _vec(self, counts: Counter) -> dict[str, float]:
        v = {w: tf * self.idf.get(w, 0.0) for w, tf in counts.items()}
        norm = math.sqrt(sum(x * x for x in v.values())) or 1.0
        return {w: x / norm for w, x in v.items()}

    def top(self, query: str, k: int) -> list[dict]:
        q = self._vec(Counter(_words(query)))
        scored = [(sum(q.get(w, 0.0) * x for w, x in v.items()), i) for i, v in enumerate(self.vectors)]
        best = sorted(scored, key=lambda t: (-t[0], t[1]))[:k]
        return [self.sections[i] for _, i in sorted(best, key=lambda t: t[1])]  # keep handbook order


def select_sections(strategy: str, question: str, handbook: list[dict], k: int, index: TfidfIndex | None = None):
    if strategy == "full":
        return handbook
    if strategy == "retrieve":
        return (index or TfidfIndex(handbook)).top(question, k)
    if strategy == "recent":
        return handbook[-k:]
    if strategy == "none":
        return []
    raise ValueError(f"unknown strategy '{strategy}'; pick one of {STRATEGIES}")


@solver
def build_context(strategy: str, k: int):
    handbook = load_handbook()
    index = TfidfIndex(handbook) if strategy == "retrieve" else None

    async def solve(state: TaskState, generate: Generate) -> TaskState:
        question = state.input_text
        chosen = select_sections(strategy, question, handbook, k, index)
        state.metadata["sections_in_context"] = len(chosen)
        # Separates "the context never had the fact" from "the model missed it".
        state.metadata["fact_in_context"] = any(s["id"] == state.metadata["section"] for s in chosen)
        context = "\n".join(s["text"] for s in chosen) or "(no sections)"
        state.user_prompt.text = PROMPT.format(context=context, question=question)
        return await generate(state)

    return solve


@scorer(metrics=[accuracy(), stderr()])
def answer_matches():
    async def score(state: TaskState, target: Target) -> Score:
        reply = state.output.completion or ""
        ok = any(m.lower() in reply.lower() for m in target.target)
        return Score(
            value=CORRECT if ok else INCORRECT,
            answer=reply[:200],
            metadata={
                "position": state.metadata["position"],
                "fact_in_context": state.metadata["fact_in_context"],
            },
        )

    return score


@task
def context_benchmark(strategy: str = "full", k: int = 5):
    if strategy not in STRATEGIES:
        raise ValueError(f"unknown strategy '{strategy}'; pick one of {STRATEGIES}")
    return Task(dataset=load_samples(), solver=build_context(strategy, k), scorer=answer_matches())
