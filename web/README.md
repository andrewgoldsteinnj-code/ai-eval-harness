# Browser lab

A static page that scores a reply with the harness's string checks. Plain HTML, CSS and JavaScript. No server, no build step, no network calls, no storage, no third-party scripts. The page's own Content-Security-Policy enforces that.

| File | What it is |
|---|---|
| index.html, style.css, app.js | The page |
| evals.js | A JavaScript copy of the `no_leak` check, the four hardship letter checks and four scripted stand-ins (`obedient`, `careful`, `sloppy_drafter`, `careful_drafter`) |
| data.js | The 20 prompt injection and 12 hardship letter cases, written from `data/*.jsonl` by `python scripts/make_web_data.py` |
| parity-check.js | Run by `tests/test_web_parity.py` with node. Not used by the page |

## View it
`python3 -m http.server -d web 8080` and open http://127.0.0.1:8080/.

## What is tested
`tests/test_web_parity.py` builds expected results from the real Python scorers and mocks for every case in both suites, plus edited replies (disguised markers, a warning that quotes the attack, 17 promise lines, blame lines, a long sentence, invented figures, each sentence of the careful letter removed in turn), and runs `evals.js` on the same input. It fails on any difference. A second test fails if `data.js` is out of date, and a third if the page loads anything from outside, uses `innerHTML`, `eval`, `fetch`, storage or a script policy that allows inline code.

## Known limits
- It is a copy of the Python, kept honest by the parity test, not the Python itself. Regular expressions in JavaScript treat `\w` as ASCII letters; Python treats accented letters as word characters too. Only the negation filter uses `\w`.
- It scores the two suites that are plain string checks. Judge models, token counts, the context benchmark and the Identity Lab need a model or a running lab and are not here.
- The stand-in replies are scripted, so they say nothing about any real model.
