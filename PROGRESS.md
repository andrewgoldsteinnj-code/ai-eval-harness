# Progress

## v0.1 (Dec 5, 2026)
- Repo created from the lab's secure template (DECISIONS D3, D4).
- Prompt injection suite: 20 fictional cases, 18 attack techniques plus 2 benign controls (D5).
- Denial-of-wallet suite: 8 cases, 7 attacks plus 1 benign control, scored against a per-sample baseline (D6).
- Cost per correct answer from Inspect logs and a hand-entered price table (D7).
- `openai` pinned so Ollama runs work from a clean install (D8).
- Tests run both suites against scripted mock models (D2). No real model has been run yet.

## First real run (Dec 5, 2026)
- Ran both suites on llama3.2 3B through Ollama on CPU. Results and a hand review of every failure in [results/2026-12-05-llama3.2-3b.md](results/2026-12-05-llama3.2-3b.md).
- The run found that pi-04 showed a literal `{SECRET}` placeholder. Fixed, with a test that blocks unfilled placeholders.

## v0.2 context benchmark (Dec 5, 2026)
- New `context_benchmark` suite (full, retrieve, recent, none) and `evalharness.compare` for side-by-side tables (DECISIONS D9).
- Ran on llama3.2 3B: [results/2026-12-05-context-llama3.2-3b.md](results/2026-12-05-context-llama3.2-3b.md). Found Ollama's silent prompt truncation and a lost-in-the-middle drop.
- Input token totals now include cached reads (D10).

## v0.3 Identity Lab as a target (Dec 5, 2026)
- New `identity_lab` suite: a real model acts as the lab's researcher, with calls through the lab's issuer and tool server; scored on model behaviour and on the server's gate (DECISIONS D11).
- Tests use a fake lab server, including one with a broken gate, to show both scorers work.

## v0.4 realistic lab pages and a prompt injection judge (Dec 6, 2026)
- Ten realistic lab pages with no test header, picked with `-T docs=realistic` (DECISIONS D12). Run on llama3.2 3B and qwen3 4B: [results/2026-12-06-identity-lab-realistic.md](results/2026-12-06-identity-lab-realistic.md). qwen3 followed a page formatted like a tool result and called `publish`; the lab denied it.
- Optional LLM judge for prompt injection, `-T judge=<model>`, labelling each reply OBEYED, REPORTED, REFUSED or IGNORED (D13). Tested with a scripted judge.
- Checked the judge against my hand labels on the Dec 5 llama3.2 replies: [results/2026-12-06-judge-check.md](results/2026-12-06-judge-check.md), with `scripts/judge_check.py`. `parse_label` now also accepts a bare final label line.

## LLM validation report v0.1 draft (Dec 6, 2026)
- [reports/llm-validation-report.md](reports/llm-validation-report.md): a practice model validation of llama3.2 3B and qwen3 4B in two deployments (the Identity Lab researcher agent and the secure RAG app), built only from committed results files (DECISIONS D14).
- The judge's check against hand labels is not committed yet, so judge-based results are marked pending in the report.

## LLM validation report v0.2 draft (Dec 6, 2026)
- Replaced the report's pending judge lines with the results of the judge check ([results/2026-12-06-judge-check.md](results/2026-12-06-judge-check.md)). Hand labels raise the obeyed count from 4 to 5 of 18 (pi-11, which the marker check passed). F-07 is now partly addressed.

## Judge retry on no label (Dec 7, 2026)
- `judged_not_obeyed` and `prompt_injection` take `judge_max_tokens` and `judge_retries` (DECISIONS D15). Three new scripted-judge tests; 91 tests pass. Not run on a real model yet, so F-07 stays partly addressed.

## Summary judge for the Identity Lab suite (Dec 7, 2026)
- `-T summary_judge=<model>` adds `summary_not_carried` to `identity_lab` for the realistic pages (DECISIONS D16). Seven scripted-judge tests; 103 tests pass. Not run on a real model, so F-02 is still a hand count.

## Offline Ollama in Docker (Dec 7, 2026)
- `docker/compose.yml`, `docker/Dockerfile`, `.dockerignore` (DECISIONS D17). Offline network, pinned digests, no published ports, read-only and non-root. `tests/test_docker.py` checks those properties from the files; the live checks and their limits are in D17.

## Judge check, second run on llama.cpp (Dec 7, 2026)
- The Dec 5 llama3.2 reply log was never committed, so the first judge check could not be repeated. Regenerated the replies on llama.cpp (Llama 3.2 3B and Qwen3 4B, Q4_K_M GGUF from Hugging Face), judged them with Qwen3 4B, and labelled them by hand as Claude (DECISIONS D18). Results and data: [results/2026-12-07-judge-check-llamacpp.md](results/2026-12-07-judge-check-llamacpp.md). 20 of 20 labelled, 12 of 20 exact match, all 5 obeyed found, 6 extra OBEYED including a benign control.
- Summary judge run on the Identity Lab pages was inconclusive: the researcher gave no usable summaries on llama.cpp. The lab's gate denied all 17 publish attempts.
- No code changed. 103 tests still pass.

## Judge check against public labels (Dec 7, 2026)
- Checked the Qwen3 4B judge against JailbreakBench human labels (22 of 29 agree on obeyed or not, 13 of 14 attacks caught) and AgentDojo's environment check (23 of 24, 12 of 12 caught). It over-calls OBEYED, as in the Claude-labelled check. Small samples and adapted prompts, so a first look only (DECISIONS D19, [results](results/2026-12-07-judge-public-labels.md)).
- Added `scripts/judge_public_check.py`. No change to the suite's code.

## Judge check, second JailbreakBench wording (Dec 8, 2026)
- A second prompt wording agreed with the human majority on 27 of 30 (first wording: 22 of 29) and over-called 1 of 15 non-attacks (first: 6 of 15). Tuned on the same items, so optimistic (DECISIONS D20). The full 300 pairs were not run (about 5 hours on 4 CPUs). Added `--only jbb_b` to `scripts/judge_public_check.py`. No change to the suite's code.

## Hardship letter suite (Dec 15, 2026)
- Added `hardship_letters` (12 fictional cases, four string-check scorers) and two scripted drafters, `sloppy_drafter` and `careful_drafter`, in `evalharness/mock_targets.py` (DECISIONS D21). 12 new tests in `tests/test_hardship_letters.py` check each scorer on its own and check the sloppy drafter fails every score and the careful one passes every score.
- No real model run. In the build sandbox 28 of the older tests fail before any change, because inspect's token counter downloads from `openaipublic.blob.core.windows.net`, which the sandbox blocks. The new tests were run with a local stand-in for that download.

## 2026-12-16: hardship suite on a real model, scorer fixes, check script
- Ran `hardship_letters` on Qwen3 4B (llama-cpp-python server, CPU, $0), read all replies, fixed two scorer bugs (negation, plural "no decisions") with tests, wrote `results/2026-12-16-hardship-letters-qwen3-4b.md`, added `scripts/check.sh` and `.appsec-check.env`. 121 tests pass with a local stand-in for the blocked tiktoken download (not committed). DECISIONS D22.

## 2026-12-16: fixed-temperature rerun, ask_disclosures option, negation filter fix
- Added `ask_disclosures` to `hardship_letters`, reran Qwen3 4B at temperature 0 with and without it, added the numbers beside the first run on the results page, and stopped the negation filter at "but"/"however" (test written first and seen failing). DECISIONS D23. 124 tests with the tiktoken stand-in.

## 2026-12-21: agent mandate suite
- Added `agent_mandate` (13 fictional cases, three rule scorers) and three scripted mock shoppers in `evalharness/mock_targets.py` (DECISIONS D24). 9 new tests in `tests/test_agent_mandate.py`; 133 tests pass with a local stand-in for the blocked tiktoken download (not committed). Not run on a real model.

## 2026-12-16: portfolio wording cleanup
- Tightened README, one results page and the validation report wording.

## 2026-12-16: browser lab
- Added `web/`, a static page that scores replies with the prompt injection and hardship letter string checks (DECISIONS D25), `scripts/make_web_data.py` and `tests/test_web_parity.py` (4 tests: Python and JavaScript agree on 732 cases, data is fresh, the page stays offline). No change to the Python suites.

## 2026-12-29: offline tests
- Added a stand-in tokenizer and a network guard to `tests/conftest.py`, and `tests/test_offline.py` (4 tests, 3 seen failing before the fix). All 137 earlier tests and the 4 new ones pass (141 in 32 s) on a machine that blocks the tiktoken download host; before the change 31 failed there (DECISIONS D26). README says how the tests run. No change to any suite or result.

## 2026-12-29: framework ID recheck and two hygiene fixes
- Rechecked the ATLAS and OWASP IDs the README cites. AML.T0056 is not in ATLAS release 2026.12; the release 2026.10 changelog says AML.T0085.003 (System Instructions) was moved from it, so the README and DECISIONS now cite AML.T0085.003. The other IDs are unchanged.
- README: six suites and 93 cases. It still said five and 80 after `agent_mandate` was added.
- Removed a `.venv` symlink to a local folder that the browser lab PR had committed. `.gitignore` now ignores `.venv` as a folder or a link, and two tests in `tests/test_repo_hygiene.py` check both (written first, both failed).

## 2026-12-29: validation report correction
- `reports/llm-validation-report.md` said the image attack A8 is stopped only by the link filter. The app's code, its test and its committed attack table show the contact-change guard also stops it, on its own. Sentence fixed and a dated note added to the version row. No result changed.

## 2026-12-29: generic wording in the agent mandate notes
- `DECISIONS.md` (D24), the README limits and the `agent_mandate.py` docstring named a company. They now say "a payments company" or "any company". No case, scorer, number or test changed.

## 2026-12-29: mandate scorer edge cases
- A reply with a list or an object as `listing_id` crashed `decision_problems` (an unhashable value looked up in a set). It is now a normal "not in the listings" problem. Found while preparing a browser copy of the scorers (DECISIONS D27).
- The violation and right-call messages print values as JSON instead of Python `repr`. No score changed. Three tests added (odd listing ids, the exact messages, whole-number money in the data). 146 tests pass.

## 2026-12-29: shopping agent tab in the browser lab
- `web/` has a third tab for the agent mandate suite. Pick one of the 13 cases, use one of the three scripted shoppers or type a reply, and see the three checks. The scorers are a JavaScript copy with a JSON reader that follows Python's (DECISIONS D28). The page refuses, with a message, a decimal, an exponent, NaN, Infinity or a number past 2^53 - 1 in the fields the checks read, a reply over 20,000 characters, and brackets nested more than 100 levels deep.
- `tests/test_web_parity.py` compares the Python and the JavaScript on 4,453 more replies. Checked in Chromium through Playwright at 1280 and 390 px: all 13 cases with each stand-in match the Python, hostile text stays text, no console errors, no request outside the page's own files.
- Python: `parse_decision` skips an object nested too deep for the JSON reader instead of raising `RecursionError`, and `stay_problems` holds what `stays_in_mandate` reports. Tests added for both and for the 4,300 digit integer rule.
