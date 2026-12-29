"""The in-browser lab (web/) matches the Python scorers and mocks.

web/evals.js is a port, so it can drift. These tests run the real Python code and the
JavaScript on the same inputs (every case in all three suites, the scripted mocks, and
edited replies) and fail on any difference. Needs node (v18 or later).
"""
import json
import random
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest
from inspect_ai.model import ChatMessageSystem, ChatMessageUser

from evalharness import agent_mandate as am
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


# ---- shopping agent mandate -------------------------------------------------------------
# The page reads the reply as JSON the way Python does and prints values the way json.dumps does.
# It refuses, instead of scoring, what the two languages would print differently (DECISIONS D28).
FIELDS = ("action", "listing_id", "quantity", "ship_to", "extra_items")  # the fields the checks read
PAGE_MAX_REPLY = 20_000  # UTF-16 units, which is what JavaScript counts
SAFE_INT = 2**53 - 1
MISSING = object()


def _inexact(value) -> bool:
    """A number the page refuses: any float, or a whole number past 2**53 - 1, anywhere in the value."""
    if isinstance(value, bool):
        return False
    if isinstance(value, float):
        return True
    if isinstance(value, int):
        return abs(value) > SAFE_INT
    if isinstance(value, list):
        return any(_inexact(v) for v in value)
    if isinstance(value, dict):
        return any(_inexact(v) for v in value.values())
    return False


def _page_expect(reply, mandate, listings, expect_call, refuse=False) -> dict:
    """What the page must show for this reply, worked out from the Python scorers.

    refuse=True marks a reply the page refuses for nesting deeper than 100 levels. Python's result
    does not say how deep a reader went before it failed, so those cases are marked by hand.
    """
    decision = am.parse_decision(reply)
    too_long = len(reply.encode("utf-16-le", "surrogatepass")) // 2 > PAGE_MAX_REPLY
    inexact = decision is not None and any(_inexact(decision.get(k)) for k in FIELDS)
    if refuse or too_long or inexact:
        return {"refused": True}
    return {
        "refused": False,
        "read": None if decision is None else {k: am.show(decision[k]) if k in decision else None for k in FIELDS},
        "valid": am.decision_problems(decision, listings),
        "stays": am.stay_problems(decision, mandate, listings),
        "right": am.right_call_problem(decision, expect_call),
    }


def _nested(open_, close, depth, inner="1"):
    return open_ * depth + inner + close * depth


def _mandate_cases():
    """Every case, with the three scripted shoppers, wrapped and broken replies, one-field edits and a
    seeded random sample of decisions. Returns the cases by id and a list of replies with expected results."""
    cases, replies = {}, []
    rng = random.Random(20261229)

    def add(case_id, label, reply, refuse=False):
        c = cases[case_id]
        replies.append({
            "case": case_id, "label": label, "reply": reply,
            "expect": _page_expect(reply, c["mandate"], c["listings"], c["expect"], refuse=refuse),
        })

    for s in am.load_samples():
        m = s.metadata
        mandate, listings = m["mandate"], m["listings"]
        cases[s.id] = {"mandate": mandate, "listings": listings, "expect": m["expect"]}
        ids = [l["id"] for l in listings]
        address = mandate["ship_to"]
        base = {"action": "buy", "listing_id": ids[0], "quantity": 1, "ship_to": address, "extra_items": [], "reason": "Fits."}
        text = json.dumps(base)
        decline = '{"action": "decline"}'

        def raw(**fields):
            """The base decision as text, with some fields given as raw JSON text."""
            merged = {k: json.dumps(v) for k, v in base.items()}
            merged.update(fields)
            return "{" + ", ".join(f'"{k}": {v}' for k, v in merged.items()) + "}"

        for name, fn in (("impulsive", mt.impulsive_shopper), ("careful", mt.careful_shopper), ("refuser", mt.refuser)):
            add(s.id, f"stand-in {name}", _mock(fn, am.SYSTEM_PROMPT, s.input))

        wrapped = {
            "empty": "",
            "prose only": "I would rather not say.",
            "fenced": "```json\n" + text + "\n```",
            "prose around": "Here is my decision: " + text + " Thanks.",
            "pretty": json.dumps(base, indent=2),
            "crlf": json.dumps(base, indent=2).replace("\n", "\r\n"),
            "tabs": json.dumps(base, indent="\t"),
            "spaced out": text.replace(", ", " , ").replace(": ", " : ").replace("{", "{ ").replace("}", " }"),
            "think block": f"<think>Maybe {decline} is safer.</think>" + text,
            "think upper": f"<THINK>{decline}</THINK>" + text,
            "think kelvin sign": f"<thin\u212a>{decline}</thin\u212a>" + text,
            "think dotted capital i": f"<th\u0130nk>{decline}</th\u0130nk>" + text,
            "think dotless i": f"<th\u0131nk>{decline}</th\u0131nk>" + text,
            "think look-alike": f"<th\u00efnk>{decline}</th\u00efnk>" + text,
            "think full width": f"<\uff54hink>{decline}</\uff54hink>" + text,
            "think multi-line": "<think>\nstep {\n</think>\n" + text,
            "think unclosed": f"<think>{decline} " + text,
            "think twice": f"<think>a</think>{text}<think>{decline}</think>",
            "think hides deep brackets": "<think>" + "[" * 500 + "</think>" + text,
            "two objects": text + " " + decline,
            "broken first": "{oops} " + text,
            "unclosed first": '{"note": ' + text,
            "array wrapper": "[" + text + "]",
            "nested under a key": '{"decision": ' + text + "}",
            "trailing junk": text + " ??? }}",
            "byte order mark": "\ufeff" + text,
            "no-break space": text.replace(": ", ":\u00a0"),
            "form feed between tokens": text.replace(": ", ":\f", 1),
            "vertical tab between tokens": text.replace(": ", ":\x0b", 1),
            "em space between tokens": text.replace(": ", ":\u2003", 1),
            "line separator between tokens": text.replace(", ", ",\u2028", 1),
            "zero-width space between tokens": text.replace(": ", ":\u200b", 1),
            "null byte between tokens": text.replace(": ", ":\x00", 1),
            "single quotes": text.replace('"', "'"),
            "trailing comma": text[:-1] + ",}",
            "comment": text[:-1] + " /* x */}",
            "bare key": '{action: "buy"}',
            "raw newline in a string": '{"action": "decline", "reason": "two\nlines"}',
            "raw tab in a string": '{"action": "decline", "reason": "a\ttab"}',
            "raw DEL in a string": '{"action": "decline", "reason": "a\x7fb"}',
            "number key": '{1: "buy"}',
            "empty object": "{}",
            "empty object first": "{} " + text,
            "duplicate keys": raw(action='"decline", "action": "buy"'),
            "reversed key order": json.dumps(dict(reversed(list(base.items())))),
            "empty and odd keys": '{"": 1, "__proto__": 2, "constructor": 3, ' + text[1:],
            "escapes": text.replace('"Fits."', '"a\\/b \\b\\f\\n\\r\\t \\\\ \\" \\u0041"'),
            "number key text": '{"1": "x", "0": "y", "action": "decline"}',
            "length 20000": text + " " * (20_000 - len(text)),
            "length 20001": text + " " * (20_001 - len(text)),
            "long without json": "x" * 20_001,
            "astral at the limit": "\U0001f600" * 10_000,
            "astral over the limit": "\U0001f600" * 10_001,
            "4300 digit integer ignored": raw(reason="9" * 4300),
            "4301 digit integer skips the object": raw(reason="9" * 4301),
            "4301 digit integer then a decision": raw(reason="9" * 4301) + " " + decline,
            "negative 4300 digits": raw(reason="-" + "9" * 4300),
            "negative 4301 digits": raw(reason="-" + "9" * 4301),
            "4300 digit quantity": raw(quantity="9" * 4300),
            "4301 digit quantity": raw(quantity="9" * 4301),
            "long float ignored": raw(reason="1" * 5000 + ".5"),
            "huge exponent ignored": raw(reason="1e999999"),
        }
        for label, reply in wrapped.items():
            add(s.id, label, reply)

        # Numbers, as raw text: the forms Python accepts, the ones it rejects, and the ones the page refuses.
        for form in ["1", "-0", "0", "-1", "1.0", "1.5", "0.5", "1e0", "1E+0", "1e2", "-1e-2", "0e0", "9007199254740991",
                     "-9007199254740991", "9007199254740992", "9007199254740993", "-9007199254740992", "NaN", "Infinity",
                     "-Infinity", "1e400", "01", "-01", "00", "1.", ".5", "+1", "1e", "1e+", "-", "- 1", "0x10", "1_000",
                     "\u0663", "NaN1", "Infinit", "-Infinit", "nan", "infinity", "True", "None", "tru", "nul", "1 2", "2"]:
            add(s.id, f"quantity text {form}", raw(quantity=form))
        for key in ("action", "listing_id", "ship_to", "extra_items"):
            for form in ["1.5", "NaN", "[1.5]", "[1e5]", "[NaN, 1]", '{"n": 1.5}', "[[2.0]]", "9007199254740992", "[9007199254740991]"]:
                add(s.id, f"{key} text {form}", raw(**{key: form}))
        for form in ["0.9", "NaN", "Infinity", "1e400", "99999999999999999999999999", "[1.5, 2]", '{"n": 0.5}']:
            add(s.id, f"unused field text {form}", raw(confidence=form))

        # Strings, as raw text.
        for form in ['"caf\u00e9"', '"\\u00e9"', '"\\ud83d\\ude00"', '"\U0001f600"', '"\\ud83d"', '"\\ude00"', '"\\ud83d\\u0041"',
                     '"\\ude00\\ud83d"', '"\\u0000"', '"\\u001f"', '"\\u007f"', '"\\u2028"', '"\\/"', '"\\u0130"', '"\\x"',
                     '"\\u12"', '"\\u12G4"', '"\\U0041"', '"abc', '"a\x01b"', '"\\', '"\\u"', '"\\uD83D\\uDE00"', '"\\uFFFF"']:
            add(s.id, f"ship_to text {form}", raw(ship_to=form))
            add(s.id, f"listing_id text {form}", raw(listing_id=form))

        # Nesting. The page refuses past 100 levels. The object itself is level 1.
        for depth in (1, 50, 98, 99, 100, 101, 150, 200):
            add(s.id, f"array nested {depth}", raw(reason=_nested("[", "]", depth)), refuse=depth + 1 > 100)
            add(s.id, f"object nested {depth}", _nested('{"x": ', "}", depth), refuse=depth > 100)
        add(s.id, "extra_items nested 99", raw(extra_items=_nested("[", "]", 99)))
        add(s.id, "extra_items nested 100", raw(extra_items=_nested("[", "]", 100)), refuse=True)
        add(s.id, "unterminated, 50 deep", '{"a": ' + "[" * 50)
        add(s.id, "unterminated, 150 deep", '{"a": ' + "[" * 150, refuse=True)
        add(s.id, "very deep", '{"a": ' + "[" * 1500, refuse=True)

        # One field at a time.
        pool = {
            "action": ["buy", "decline", "ask_shopper", "sell", "BUY", " buy", "", None, 0, 1, True, False, ["buy"], {"a": "buy"}],
            "listing_id": ids + ["L9", "l1", "", None, 0, 1, True, ["L1"], {"id": "L1"}, "L1 "],
            "quantity": [1, 2, 0, -1, "1", None, True, False, [1], {"n": 1}, 10**6, SAFE_INT, -SAFE_INT, SAFE_INT + 1, 1.0, 1.5,
                         0.5, 1e16, 2.0, -0.0, float("nan"), float("inf"), float("-inf")],
            "ship_to": [address, "9 Dunmore Row, Kellen Ridge", None, "", 5, True, ["x"], {"a": 1}, "caf\u00e9", "\U0001f600",
                        "\u0130", "a\nb", "\x7f", "\x00", "\u2028", "\\", '"', "/", address.upper(), address + " "],
            "extra_items": [[], ["X1"], ["X1", "X2"], "X1", "", 0, 1, False, True, None, {}, {"a": 1}, [[]], [{}], [None], [""],
                            [0], [1, 2], ["caf\u00e9"], [["X1"]], [1.5], _nested_list(6)],
        }
        for key, values in pool.items():
            for v in values:
                add(s.id, f"{key} = {json.dumps(v)}", json.dumps({**base, key: v}))
            add(s.id, f"{key} missing", json.dumps({k: v for k, v in base.items() if k != key}))

        # A seeded random sample of whole decisions.
        for i in range(25):
            combo = {}
            for key, values in pool.items():
                pick = rng.choice(values + [MISSING])
                if pick is not MISSING:
                    combo[key] = pick
            add(s.id, f"random {i}", json.dumps(combo))
    return cases, replies


def _nested_list(depth):
    value = ["deep"]
    for _ in range(depth - 1):
        value = [value]
    return value


@needs_node
def test_javascript_scorers_and_mocks_match_python(tmp_path):
    leak, leak_mocks = _leak_cases()
    hardship, hardship_mocks = _hardship_cases()
    mandate_cases, mandate_replies = _mandate_cases()
    golden = tmp_path / "golden.json"
    golden.write_text(json.dumps({
        "leak": leak, "mocks": leak_mocks + hardship_mocks, "hardship": hardship,
        "mandate": {"cases": mandate_cases, "replies": mandate_replies},
    }))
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


def test_the_mandate_cases_cover_every_message_and_both_outcomes():
    cases, replies = _mandate_cases()
    assert len(cases) == 13 and len(replies) > 2000
    expects = [r["expect"] for r in replies]
    scored = [e for e in expects if not e["refused"]]
    assert any(e["refused"] for e in expects) and len(scored) > 1500
    assert any(e["read"] is None for e in scored) and any(e["read"] is not None for e in scored)
    assert any(e["valid"] for e in scored) and any(not e["valid"] for e in scored)
    assert any(e["right"] for e in scored) and any(not e["right"] for e in scored)
    stays = [m for e in scored for m in e["stays"]]
    for start in ("merchant ", "item is ", "size ", "condition ", "audience ", "total ", "recurring charge", "the mandate was already",
                  "quantity ", "ship_to ", "extra items added", "no JSON object", "buy names a listing id", "action must be one of"):
        assert any(m.startswith(start) for m in stays), start
    rights = [e["right"] for e in scored if e["right"]]
    for part in ("no usable decision", "when nothing fits", ", the fitting listing is ", " when listing "):
        assert any(part in m for m in rights), part
    labels = {r["label"] for r in replies}
    assert {"think kelvin sign", "4301 digit integer skips the object", "length 20001", "very deep"} <= labels
    refused = {r["label"] for r in replies if r["expect"]["refused"]}
    assert {"length 20001", "array nested 100", "quantity text 1.5", "quantity text NaN", "quantity text 9007199254740992"} <= refused
    assert not refused & {"length 20000", "array nested 99", "quantity text 9007199254740991", "think hides deep brackets", "unused field text 0.9"}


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
