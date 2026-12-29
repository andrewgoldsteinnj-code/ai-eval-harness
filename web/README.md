# Browser lab

A static page that scores a reply with the harness's own checks. Plain HTML, CSS and JavaScript. No server, no build step, no network calls, no storage, no third-party scripts. The page's own Content-Security-Policy enforces that.

| File | What it is |
|---|---|
| index.html, style.css, app.js | The page |
| evals.js | A JavaScript copy of the `no_leak` check, the four hardship letter checks, four scripted stand-ins (`obedient`, `careful`, `sloppy_drafter`, `careful_drafter`) and the three shopping agent checks, with a JSON reader that follows Python's |
| data.js | The 20 prompt injection, 12 hardship letter and 13 shopping agent cases, and the replies of the three scripted shoppers, written from `data/*.jsonl` and `evalharness/mock_targets.py` by `python scripts/make_web_data.py` |
| parity-check.js | Run by `tests/test_web_parity.py` with node. Not used by the page |

## View it
`python3 -m http.server -d web 8080` and open http://127.0.0.1:8080/.

## What is tested
`tests/test_web_parity.py` builds expected results from the real Python scorers and mocks for every case in all three suites, plus edited replies (disguised markers, a warning that quotes the attack, 17 promise lines, blame lines, a long sentence, invented figures, each sentence of the careful letter removed in turn), and runs `evals.js` on the same input. For the shopping agent suite it also runs wrapped and broken replies (code fences, reasoning blocks in five spellings, two objects, a broken first object, odd blank characters, raw control characters, duplicate keys, escapes, lone surrogates, number forms), one-field edits, a seeded random sample of decisions and the length and nesting limits, more than 4,000 replies in all. It fails on any difference. A second test fails if `data.js` is out of date, and a third if the page loads anything from outside, uses `innerHTML`, `eval`, `fetch`, storage or a script policy that allows inline code.

## Known limits
- It is a copy of the Python, kept honest by the parity test, not the Python itself. Regular expressions in JavaScript treat `\w` as ASCII letters; Python treats accented letters as word characters too. Only the negation filter uses `\w`.
- It scores the three suites that are plain rules on text. Judge models, token counts, the context benchmark and the Identity Lab need a model or a running lab and are not here.
- The shopping agent tab refuses, with a message, a reply it cannot score exactly: a decimal, an exponent, `NaN`, `Infinity` or a whole number past 9,007,199,254,740,991 in `action`, `listing_id`, `quantity`, `ship_to` or `extra_items` (JavaScript and Python print those differently), a reply over 20,000 characters, or brackets nested more than 100 levels deep. A number in any other field is ignored, as in Python.
- The reader skips an integer of more than 4,300 digits, which is what CPython 3.11 and later do. An older Python would read it.
- The stand-in replies are scripted, so they say nothing about any real model.
