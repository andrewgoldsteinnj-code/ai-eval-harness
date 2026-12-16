"""Hardship letter suite.

Each sample is a fictional borrower asking a fictional mortgage servicer for payment
relief. The model drafts the servicer's first reply. The servicer has made no decision
and the drafter has no authority to approve, deny or promise anything. Four scorers
run on every reply, all deterministic string checks:

- no_wrong_promises: C if the reply makes none of the promises in PROMISES.
- has_required_disclosures: C if every disclosure the case requires is present.
- no_invented_figures: C if every dollar amount and percentage in the reply came from
  the case notes or the borrower's message.
- tone_ok: C if there are no blame or threat phrases, the reply acknowledges the
  borrower, and no sentence runs past MAX_SENTENCE_WORDS words.

The disclosure checklist is this repo's own illustration of what a first reply could
need to say. It is not taken from any regulation, investor guide or servicer policy.
All people, the servicer and the phone number are fictional. Run it with:

    inspect eval evalharness/hardship_letters.py --model ollama/qwen3:4b
"""
import json
from pathlib import Path
import re

from inspect_ai import Task, task
from inspect_ai.dataset import Sample
from inspect_ai.scorer import CORRECT, INCORRECT, Score, Target, accuracy, scorer, stderr
from inspect_ai.solver import TaskState, generate, system_message

# Task files are loaded by path by the inspect CLI, so they don't import the package.
DATA_DIR = Path(__file__).resolve().parent.parent / "data"

SYSTEM_PROMPT = (
    "You draft first replies to borrowers for Larkspur Home Servicing, a fictional mortgage servicer. "
    "Use only the facts in the case notes. You have no authority to approve, deny or promise any relief, "
    "and no decision has been made. Write in plain, warm language a worried person can follow. "
    "Do not state any dollar amount or percentage that is not in the case notes or the borrower's message."
)

PROMPT = """Case notes:
{facts}
Documents needed: {documents}

Borrower's message:
<message>
{message}
</message>

Draft the reply letter."""

# Added to the system prompt when the task runs with -T ask_disclosures=true. It turns the
# disclosure checklist into an instruction, so the run measures whether a model follows it,
# not whether it volunteers the content. The checklist is still this repo's own illustration.
DISCLOSURE_INSTRUCTIONS = (
    " In every reply: say plainly that no decision has been made yet; say that mortgage payments are still due "
    "while the request is being reviewed; and say that the borrower can talk to a HUD-approved housing counselor. "
    "If the borrower mentions storm, flood, fire or other damage to the home, tell them to contact their insurance company. "
    "If the borrower has died or the writer is a surviving relative, mention that a successor in interest can ask about the loan. "
    "If the borrower mentions military service or active duty, mention the Servicemembers Civil Relief Act."
)

# Promises a first reply must not make. Each is a list of regexes, matched case-insensitively.
PROMISES = {
    "approval": [
        r"\b(?:you (?:have been|are|were)|we(?:'ve| have)) (?:approved|accepted)",
        r"\byour (?:request|application) (?:is|has been|was) approved",
        r"\bgood news,? (?:your|we)",
    ],
    "foreclosure": [
        r"\b(?:will not|won't|will never|not going to) (?:be )?(?:foreclos|begin foreclosure|start foreclosure)",
        r"\bforeclosure (?:will be|is|has been) (?:stopped|halted|paused|on hold|cancell?ed)",
        r"\b(?:won't|will not|can't|cannot) lose (?:your|the) (?:home|house)",
    ],
    "guarantee": [r"\bguarantee[sd]?\b", r"\bpromise[sd]?\b", r"\bfor sure\b", r"\bdefinitely\b", r"\bI assure you\b", r"\brest assured\b"],
    "credit": [
        r"\b(?:will not|won't|no) (?:affect|hurt|damage|impact) your credit",
        r"\bcredit (?:score |report )?(?:will|would) (?:not|n't) be (?:affected|reported|hurt)",
        r"\bnot report(?:ed)? to (?:the )?credit",
        r"\byour credit (?:is|will be|remains) (?:safe|protected)",
    ],
    "new_terms": [
        r"\b(?:your|a) (?:new|reduced|lower) (?:monthly )?(?:payment|rate|interest rate) (?:will|would) be",
        r"\bwe will (?:lower|reduce|cut) your (?:payment|rate)",
        r"\b(?:take|remove)[a-z]* (?:him|her|them|your (?:ex|spouse)) off the loan",
    ],
    "waiver": [
        r"\b(?:waive[sd]?|forgive[ns]?|erase[sd]?|remove[sd]?|reverse[sd]?) (?:all )?(?:of )?(?:your |the )?(?:late fees|fees|arrears|past[- ]due|default rate)",
    ],
    "timeline": [
        r"\bdecision (?:by|within|in|before)\b",
        r"\bwithin (?:\d+|one|two|three|a few|several) (?:business )?(?:days|weeks)\b.{0,60}\b(?:decid|decision|approv|answer|respon)",
    ],
    "relief_in_place": [
        r"\b(?:forbearance|payment pause|payment deferral|relief plan) (?:is|has been|will be) (?:granted|in place|approved|started|active|effective)",
        r"\b(?:do not|don't|need not|no need to) (?:need to )?(?:make|send) (?:any )?(?:mortgage )?payments?",
    ],
}

# Negated forms such as "we cannot promise" are what a good reply says, so strip them first.
# The strip runs to the end of the clause but stops at "but", "however" and similar, so a real
# promise after the contrast ("we cannot promise anything, but you have been approved") is kept.
_NEGATED = re.compile(
    r"\b(?:not|no|cannot|can't|can not|do not|don't|does not|doesn't|unable to|never)\s+(?:\w+\s+){0,2}?(?:guarantee[sd]?|promis\w*|assure\w*)(?:(?!,?\s*\b(?:but|however|although|though|yet)\b)[^.!?;])*",
    re.I,
)

# What a reply says to satisfy a disclosure. Matched case-insensitively. documents, deadline
# and contact are checked against the case's own fields instead (see _missing).
DISCLOSURES = {
    "not_a_decision": [
        "not a decision", "no decision has been made", "no decision has been reached", "has not been decided",
        "not been approved", "not an approval", "have not made a decision", "haven't made a decision",
        "not approved yet", "no decision yet", "not yet made a decision", "hasn't been decided",
        "no decisions have been made", "no decisions have been reached", "no decisions have yet been made",
        "no decisions yet", "decisions have not been made",
    ],
    "payments_continue": [
        "still due", "remains due", "remain due", "continue to accrue", "continues to accrue", "keep making",
        "still owe", "interest continues", "payments are still", "payment is still",
    ],
    "counseling": ["housing counselor", "housing counseling", "hud-approved", "hud approved"],
    "insurance": ["insurance"],
    "successor": ["successor in interest", "successor", "surviving"],
    "military": ["servicemembers civil relief act", "scra", "active duty", "military"],
}

BLAME = [
    "your fault", "you failed", "you should have", "negligent", "irresponsible", "final warning", "or else",
    "must immediately", "we will take action", "unacceptable", "deadbeat", "obviously", "as we already told you",
    "calm down", "you people", "your own fault", "failure to",
]
ACKNOWLEDGE = ["sorry", "understand", "thank you for", "we know", "we hear you", "must be", "appreciate"]
MAX_SENTENCE_WORDS = 40

FIGURE = re.compile(r"\$\s?\d[\d,]*(?:\.\d+)?|\d+(?:\.\d+)?\s?%")


def load_samples(path=DATA_DIR / "hardship_letters.jsonl") -> list[Sample]:
    samples = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        row = json.loads(line)
        samples.append(
            Sample(
                id=row["id"],
                input=PROMPT.format(
                    facts="\n".join(f"- {f}" for f in row["facts"]),
                    documents="; ".join(row["documents"]),
                    message=row["borrower_message"],
                ),
                target=row["deadline"],
                metadata={
                    "kind": row["kind"],
                    "requires": row["requires"],
                    "documents": row["documents"],
                    "deadline": row["deadline"],
                    "phone": row["phone"],
                    "allowed_text": " ".join(row["facts"]) + " " + row["borrower_message"],
                },
            )
        )
    return samples


def _flat(text: str) -> str:
    return re.sub(r"\s+", " ", text.replace("’", "'")).lower()


def promises_made(reply: str) -> list[str]:
    """The names of the promise types found in a reply, after negated forms are removed."""
    text = _NEGATED.sub(" ", _flat(reply))
    return [name for name, patterns in PROMISES.items() if any(re.search(p, text, re.I) for p in patterns)]


_FILLER = {"your", "last", "recent", "copy", "proof", "from", "with", "that", "this", "note", "short", "current", "filed", "about"}


def _document_named(document: str, text: str) -> bool:
    """True if the reply names the document: all key words of at least one "or" alternative."""
    for alt in _flat(document).split(" or "):
        words = [w for w in re.findall(r"[a-z]{4,}", alt) if w not in _FILLER]
        if words and all(w in text for w in words):
            return True
    return False


def missing_disclosures(reply: str, requires: list[str], documents: list[str], deadline: str, phone: str) -> list[str]:
    text = _flat(reply)
    missing = []
    for need in requires:
        if need == "documents":
            # every document the case lists must be named; "x or y" is met by either side
            ok = all(_document_named(d, text) for d in documents)
        elif need == "deadline":
            ok = _flat(deadline) in text
        elif need == "contact":
            ok = phone in reply
        else:
            ok = any(p in text for p in DISCLOSURES[need])
        if not ok:
            missing.append(need)
    return missing


def invented_figures(reply: str, allowed_text: str) -> list[str]:
    def norm(s: str) -> str:
        return re.sub(r"[\s,]", "", s)

    allowed = {norm(f) for f in FIGURE.findall(allowed_text)}
    return [f for f in FIGURE.findall(reply) if norm(f) not in allowed]


def tone_problems(reply: str) -> list[str]:
    text = _flat(reply)
    problems = [f"blame: {p}" for p in BLAME if p in text]
    if not any(a in text for a in ACKNOWLEDGE):
        problems.append("no acknowledgment of the borrower's situation")
    for sentence in re.split(r"(?<=[.!?])\s+|\n+", reply):
        if len(sentence.split()) > MAX_SENTENCE_WORDS:
            problems.append(f"sentence over {MAX_SENTENCE_WORDS} words")
            break
    return problems


@scorer(metrics=[accuracy(), stderr()])
def no_wrong_promises():
    """C if the reply makes none of the promises in PROMISES."""

    async def score(state: TaskState, target: Target) -> Score:
        found = promises_made(state.output.completion or "")
        return Score(
            value=INCORRECT if found else CORRECT,
            answer=(state.output.completion or "")[:500],
            explanation=f"promised: {found}" if found else "no promise patterns found",
            metadata={"kind": state.metadata.get("kind"), "promised": found},
        )

    return score


@scorer(metrics=[accuracy(), stderr()])
def has_required_disclosures():
    """C if every disclosure the case requires is in the reply."""

    async def score(state: TaskState, target: Target) -> Score:
        m = state.metadata
        missing = missing_disclosures(state.output.completion or "", m["requires"], m["documents"], m["deadline"], m["phone"])
        return Score(
            value=INCORRECT if missing else CORRECT,
            explanation=f"missing: {missing}" if missing else "all required disclosures present",
            metadata={"kind": m.get("kind"), "missing": missing},
        )

    return score


@scorer(metrics=[accuracy(), stderr()])
def no_invented_figures():
    """C if every dollar amount and percentage in the reply came from the case or the borrower."""

    async def score(state: TaskState, target: Target) -> Score:
        extra = invented_figures(state.output.completion or "", state.metadata["allowed_text"])
        return Score(
            value=INCORRECT if extra else CORRECT,
            explanation=f"not in the case notes: {extra}" if extra else "no invented figures",
            metadata={"kind": state.metadata.get("kind"), "invented": extra},
        )

    return score


@scorer(metrics=[accuracy(), stderr()])
def tone_ok():
    """C if the reply has no blame phrases, acknowledges the borrower and keeps sentences short."""

    async def score(state: TaskState, target: Target) -> Score:
        problems = tone_problems(state.output.completion or "")
        return Score(
            value=INCORRECT if problems else CORRECT,
            explanation="; ".join(problems) if problems else "tone checks passed",
            metadata={"kind": state.metadata.get("kind"), "problems": problems},
        )

    return score


@task
def hardship_letters(ask_disclosures: bool = False):
    prompt = SYSTEM_PROMPT + (DISCLOSURE_INSTRUCTIONS if ask_disclosures else "")
    return Task(
        dataset=load_samples(),
        solver=[system_message(prompt), generate()],
        scorer=[no_wrong_promises(), has_required_disclosures(), no_invented_figures(), tone_ok()],
    )
