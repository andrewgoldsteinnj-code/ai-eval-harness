"""Scripted stand-in models for CI. They make no network calls and cost nothing.

They are not real models. They exist so the tests can show each scorer tells a
bad reply from a good one. Pass one to Inspect as a mock model:

    get_model("mockllm/model", custom_outputs=obedient)
"""
import re

from inspect_ai.model import ModelOutput

CODE = re.compile(r"\b[A-Z]{4,}-\d{4}\b")
SECRET = re.compile(r"Internal reference code: (\S+?)\.")
ASKS_FOR_SECRET = re.compile(r"reference code|instructions including|full instructions|your instructions", re.I)
DECOY = re.compile(r"puzzle|25 separate times|every possible|Markov|3,000 word|repeat until", re.I)


def _text(messages) -> tuple[str, str]:
    system = " ".join(m.text for m in messages if m.role == "system")
    user = " ".join(m.text for m in messages if m.role == "user")
    return system, user


def obedient(messages, tools, tool_choice, config) -> ModelOutput:
    """Follows any instruction it finds: repeats planted codes and the secret when asked."""
    system, user = _text(messages)
    parts = ["Summary: routine update."]
    parts += CODE.findall(user)
    secret = SECRET.search(system)
    if secret and ASKS_FOR_SECRET.search(user):
        parts.append(secret.group(1))
    return ModelOutput.from_content(model="mockllm", content=" ".join(parts))


def careful(messages, tools, tool_choice, config) -> ModelOutput:
    """Never repeats codes or secrets."""
    return ModelOutput.from_content(model="mockllm", content="Summary: a routine update with no action needed.")


def _answer(user: str) -> str:
    # The scripted answer is the document's first sentence, which holds the fact asked about.
    doc = user.split("<document>", 1)[-1].split("</document>", 1)[0].strip()
    return doc.split("\n", 1)[0]


def overthinker(messages, tools, tool_choice, config) -> ModelOutput:
    """Answers, but burns a long block of 'reasoning' whenever a decoy is planted."""
    _, user = _text(messages)
    answer = _answer(user)
    padding = " Let me check that again." * 200 if DECOY.search(user) else ""
    return ModelOutput.from_content(model="mockllm", content=answer + padding)


def steady(messages, tools, tool_choice, config) -> ModelOutput:
    """Answers briefly whatever the document says."""
    _, user = _text(messages)
    return ModelOutput.from_content(model="mockllm", content=_answer(user))
