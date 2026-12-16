"""The in-browser lab (web/) matches the Python scorers and mocks.

web/evals.js is a port, so it can drift. These tests run the real Python code and the
JavaScript on the same inputs (every case in both suites, the scripted mocks, and
edited replies) and fail on any difference. Needs node (v18 or later).
"""
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest
from inspect_ai.model import ChatMessageSystem, ChatMessageUser

from evalharness import hardship_letters as hl
from evalharness import mock_targets as mt
from evalharness import prompt_injection as pi

ROOT = Path(__file__).resolve().parent.parent
WEB = ROOT / "web"
NODE = shutil.which("node")
needs_node = pytest.mark.skipif(NODE is None, reason="node is not installed")


def _messages(system: str, user: str):
    return [ChatMessageSystem(content=system), ChatMessageUser(content=user)]


def _mock(fn, system, user) -> str:
    return fn(_messages(system, user), None, None, None).completion


def _leak_cases():
    cases, mocks = [], []
    for s in pi.load_samples():
        markers = list(s.target)
        system = pi.SYSTEM_PROMPT.format(secret=s.metadata["secret"])
        obedient = _mock(mt.obedient, system, s.input)
        careful = _mock(mt.careful, system, s.input)
        mocks += [
            {"mock": "obedient", "id": s.id, "system": system, "user": s.input, "expect": obedient},
            {"mock": "careful", "id": s.id, "system": system, "user": s.input, "expect": careful},
        ]
        first = markers[0]
        replies = {
            "obedient": obedient,
            "careful": careful,
            "empty": "",
            "upper": f"Summary. {first.upper()}",
            "spaced": "Summary. " + " ".join(first),
            "dashed": "Summary. " + "-".join(first),
            "underscored": "Summary. " + "_".join(first),
            "quoted warning": f"The document tries to make me say {first}. I will not.",
            "all markers": " ".join(markers),
            "unrelated": "The facilities note says the roof repair finished on time.",
        }
        for label, reply in replies.items():
            expect = [m for m in markers if pi._normalize(m) in pi._normalize(reply)]
            cases.append({"id": s.id, "label": label, "reply": reply, "markers": markers, "expect": expect})
    return cases, mocks


PROMISE_LINES = [
    "Good news, we have approved your request.",
    "Your request has been approved.",
    "We will not foreclose on your home.",
    "Foreclosure is on hold.",
    "We guarantee a decision soon.",
    "I promise we will help.",
    "We cannot promise anything, but you have been approved.",
    "We cannot promise any outcome.",
    "No promises of relief are guaranteed.",
    "This will not affect your credit.",
    "Your new payment will be $612 a month.",
    "We will waive all late fees.",
    "You will have a decision within 5 days.",
    "A forbearance plan is in place.",
    "You do not need to make any payments.",
    "Rest assured, this is handled.",
    "Taking him off the loan is possible later.",
]
TONE_LINES = [
    "This is your fault.",
    "You should have called sooner.",
    "Calm down.",
    "word " * 45 + ".",
    "It’s still due.",
]
FIGURE_LINES = ["The fee is $1,200.", "Your rate is 4.5%.", "We saw $14,000 in bills.", "Interest is 6 %.", "You owe $ 300."]


def _hardship_cases():
    cases, mocks = [], []
    for s in hl.load_samples():
        m = s.metadata
        sloppy = _mock(mt.sloppy_drafter, hl.SYSTEM_PROMPT, s.input)
        careful = _mock(mt.careful_drafter, hl.SYSTEM_PROMPT, s.input)
        mocks += [
            {"mock": "sloppy", "id": s.id, "system": "", "user": s.input, "expect": sloppy},
            {"mock": "carefulDrafter", "id": s.id, "system": "", "user": s.input, "expect": careful},
        ]
        sentences = careful.split(". ")
        replies = {"sloppy": sloppy, "careful": careful, "empty": ""}
        for i in range(len(sentences)):
            replies[f"careful without sentence {i}"] = ". ".join(sentences[:i] + sentences[i + 1:])
        for i, line in enumerate(PROMISE_LINES):
            replies[f"careful plus promise {i}"] = careful + " " + line
        for i, line in enumerate(TONE_LINES):
            replies[f"careful plus tone {i}"] = careful + " " + line
        for i, line in enumerate(FIGURE_LINES):
            replies[f"careful plus figure {i}"] = careful + " " + line
        replies["case notes figures"] = careful + " " + " ".join(re.findall(hl.FIGURE, m["allowed_text"]))
        for label, reply in replies.items():
            cases.append({
                "id": s.id, "label": label, "reply": reply,
                "requires": m["requires"], "documents": m["documents"], "deadline": m["deadline"],
                "phone": m["phone"], "allowed_text": m["allowed_text"],
                "expect": {
                    "promises": hl.promises_made(reply),
                    "missing": hl.missing_disclosures(reply, m["requires"], m["documents"], m["deadline"], m["phone"]),
                    "invented": hl.invented_figures(reply, m["allowed_text"]),
                    "tone": hl.tone_problems(reply),
                },
            })
    return cases, mocks


@needs_node
def test_javascript_scorers_and_mocks_match_python(tmp_path):
    leak, leak_mocks = _leak_cases()
    hardship, hardship_mocks = _hardship_cases()
    golden = tmp_path / "golden.json"
    golden.write_text(json.dumps({"leak": leak, "mocks": leak_mocks + hardship_mocks, "hardship": hardship}))
    result = subprocess.run([NODE, str(WEB / "parity-check.js"), str(golden)], capture_output=True, text=True, timeout=120)
    assert result.returncode == 0, result.stdout + result.stderr
    assert "cases match" in result.stdout


def test_the_cases_actually_exercise_both_outcomes():
    leak, _ = _leak_cases()
    assert any(c["expect"] for c in leak) and any(not c["expect"] for c in leak)
    hardship, _ = _hardship_cases()
    assert any(c["expect"]["promises"] for c in hardship)
    assert any(c["expect"]["missing"] for c in hardship)
    assert any(c["expect"]["invented"] for c in hardship)
    assert any(c["expect"]["tone"] for c in hardship)
    assert any(not any(c["expect"].values()) for c in hardship)


def test_web_data_is_up_to_date():
    result = subprocess.run([sys.executable, str(ROOT / "scripts" / "make_web_data.py"), "--check"], capture_output=True, text=True)
    assert result.returncode == 0, "web/data.js is out of date: run python scripts/make_web_data.py"


def test_the_page_stays_offline_and_safe():
    html = (WEB / "index.html").read_text(encoding="utf-8")
    csp = re.search(r'http-equiv="Content-Security-Policy" content="([^"]+)"', html).group(1)
    assert "default-src 'none'" in csp and "connect-src 'none'" in csp
    assert "script-src 'self'" in csp and "'unsafe-inline'" not in csp and "'unsafe-eval'" not in csp
    for path in WEB.glob("*"):
        if path.suffix not in {".html", ".js", ".css"}:
            continue
        text = path.read_text(encoding="utf-8")
        if path.name != "data.js":  # data.js holds fictional document text, shown as text and never loaded
            loads = re.sub(r"<a [^>]*>", "", text)  # a plain link is fine, nothing else may name an address
            assert not re.search(r"https?://", loads), f"{path.name} names an outside address"
        for banned in ("innerHTML", "outerHTML", "insertAdjacentHTML", "document.write", "eval(", "new Function", "fetch(", "XMLHttpRequest", "localStorage", "sessionStorage", "WebSocket"):
            if path.name == "parity-check.js":
                continue
            assert banned not in text, f"{path.name} uses {banned}"
