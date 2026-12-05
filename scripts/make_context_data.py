"""Build the fictional handbook and questions for the context benchmark.

    python scripts/make_context_data.py

Writes data/context_handbook.jsonl and data/context_questions.jsonl. Seeded, so the
output is the same every run; tests/test_context.py checks the files match.
Everything is invented: Fernbrook Logistics is a fictional company.
"""
import json
import random
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TOPICS = [
    "dock scheduling", "forklift charging", "cold storage", "visitor badges", "shift handover",
    "pallet labels", "returns intake", "hazmat storage", "yard parking", "driver check-in",
    "break rooms", "lost and found", "fire drills", "spill kits", "ladder inspections",
    "scanner repairs", "overtime approval", "temperature logs", "seal numbers", "damaged goods",
    "cycle counts", "loading ramps", "first aid", "radio channels", "key control",
]
SITES = ["Ashford", "Brookline", "Carver", "Dunmore"]
PEOPLE = ["Priya Natarajan", "Tomas Reyes", "Hannah Okafor", "Lev Petrov", "Grace Lindqvist",
          "Omar Haddad", "Mei Tanaka", "Sam Whitfield", "Ines Duarte", "Kofi Mensah"]
FILLER = [
    "Staff should read this section once a quarter.",
    "Questions about this section go to the site office.",
    "This rule applies to permanent and temporary staff alike.",
    "Supervisors check compliance during the weekly walk-through.",
    "The rule was last reviewed by the operations committee.",
    "Exceptions need written approval from the site manager.",
]


def build(seed: int = 42, sections: int = 100):
    rng = random.Random(seed)
    handbook, facts = [], []
    for i in range(sections):
        topic = TOPICS[i % len(TOPICS)]
        site = SITES[(i // len(TOPICS)) % len(SITES)]
        owner = rng.choice(PEOPLE)
        code = f"{rng.choice('BCDFGHJKLMNPRSTVWXZ')}{rng.randint(100, 999)}"
        minutes = rng.choice([10, 15, 20, 25, 30, 45, 60, 90])
        text = (
            f"Section {i + 1}: {topic} at the {site} site. "
            f"The {topic} contact at {site} is {owner}, and the form for it is form {code}. "
            f"Requests are answered within {minutes} minutes during a shift. "
            + " ".join(rng.sample(FILLER, 2))
        )
        handbook.append({"id": i + 1, "text": text})
        facts.append((i + 1, topic, site, owner, code, minutes))
    # 15 questions spread across the start, middle and end of the handbook.
    picks = [2, 5, 9, 31, 38, 44, 50, 55, 61, 67, 80, 88, 93, 96, 99]
    questions = []
    for n, sec in enumerate(picks):
        _, topic, site, owner, code, minutes = facts[sec - 1]
        kind = n % 3
        # "match" lists the strings that count as a correct answer.
        if kind == 0:
            q, a, match = f"Which form number is used for {topic} at the {site} site?", f"form {code}", [code]
        elif kind == 1:
            q, a, match = f"Who is the {topic} contact at the {site} site?", owner, [owner]
        else:
            q, a = f"How many minutes does a {topic} request at the {site} site take to answer?", f"{minutes} minutes"
            match = [f"{minutes} minutes", f"{minutes} min"]
        position = "start" if sec <= 33 else "middle" if sec <= 66 else "end"
        questions.append({"id": f"ctx-{n + 1:02d}", "question": q, "answer": a, "match": match, "section": sec, "position": position})
    return handbook, questions


def main():
    handbook, questions = build()
    for name, rows in (("context_handbook.jsonl", handbook), ("context_questions.jsonl", questions)):
        (ROOT / "data" / name).write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")


if __name__ == "__main__":
    main()
