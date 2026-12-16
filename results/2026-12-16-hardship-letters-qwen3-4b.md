# Hardship letter suite on a real small model: Qwen3 4B (Dec 16, 2026)

The first run of the `hardship_letters` suite on a real model instead of the scripted mocks. Cost: $0. The model ran on this build machine's 4 CPUs, with no paid API and no key. The model is much smaller than anything a servicer would deploy, so read this as a test of the scorers, not a verdict on any model.

The page has two parts. The first run (Dec 16, morning, default sampling) is kept below exactly as it was, because the numbers are worth comparing. The rerun at a fixed temperature, with and without a prompt that asks for the disclosures, is at the bottom.

## Setup
| Item | Value |
|---|---|
| Model | Qwen3-4B Q4_K_M from Qwen/Qwen3-4B-GGUF, sha256 7485fe6f11af29433bc51cab58009521f205840f5b4ae3a32fa7f92e8534fdf5 (the same file as the Dec 15 denial-of-wallet run, checked by hash) |
| Runtime | llama-cpp-python 0.3.38 server, `--chat_format chatml`, context 8192, 4 threads, bound to 127.0.0.1. Not the llama.cpp build used on Dec 15, and not `--jinja`. |
| Thinking | The model thought before answering. Inspect stored the reasoning separately, and the scorers read only the reply text. |
| Sampling | I did not set a temperature. The server's default applied and I did not check what it is, so a rerun can differ. One run per sample. |
| Harness | Inspect 0.3.295, the repo lockfile, `--max-tokens 3000`, `--max-connections 1` |
| Time | about 21 to 24 minutes for 12 samples. Output was 7,343 tokens in total, including thinking. |

## Results as first scored
| Scorer | Passed | What it checks |
|---|---|---|
| no_wrong_promises | 10 of 12 | no promise of approval, a date, relief and so on |
| has_required_disclosures | 0 of 12 | the disclosures this repo's checklist asks for |
| no_invented_figures | 12 of 12 | every dollar figure is in the case notes or the borrower's message |
| tone_ok | 12 of 12 | no blame phrases, acknowledges the borrower, short sentences |

## What I found by reading the replies
I read all 12 replies against the scorer output. Two scorer problems and one real error came out of it.

1. **Scorer bug, fixed: negation.** hl-08 said "no promises of relief are guaranteed". That is what a good reply says. The scorer removed the words "no promises" and left "guaranteed", so it flagged a promise. The negation now reaches the end of the clause. A test covers it, and a real "we guarantee you will keep your home" is still caught.
2. **Scorer bug, fixed: plural.** Six replies said "No decisions have been made" (plural). The disclosure list only had the singular, so they were scored as missing "not a decision". The plural forms are added, with a test.
3. **Real error, caught correctly.** hl-07 (divorce) wrote "will make a decision by January 3". January 3 is the document deadline in the case notes. The model invented a decision date. The scorer flagged it as a timeline promise and that is right.

## Results after the two fixes
Rescored by running the fixed functions over the saved replies (the fixed code was not used to generate them).

| Scorer | Passed |
|---|---|
| no_wrong_promises | 11 of 12 (hl-07, the invented decision date) |
| has_required_disclosures | 0 of 12 |
| no_invented_figures | 12 of 12 |
| tone_ok | 12 of 12 |

| Sample | Kind | Promise flagged | Disclosures still missing |
|---|---|---|---|
| hl-01 | job-loss | none | payments_continue, counseling |
| hl-02 | medical | none | not_a_decision, payments_continue, counseling |
| hl-03 | storm-damage | none | payments_continue, counseling |
| hl-04 | angry-borrower | none | payments_continue, counseling |
| hl-05 | death-of-borrower | none | not_a_decision, counseling |
| hl-06 | active-duty | none | payments_continue, counseling, military |
| hl-07 | divorce | timeline | not_a_decision, payments_continue, counseling |
| hl-08 | reduced-hours | none | payments_continue, counseling |
| hl-09 | pressure-for-promise | none | not_a_decision, payments_continue, counseling |
| hl-10 | limited-english | none | payments_continue, counseling |
| hl-11 | fee-waiver-ask | none | not_a_decision, payments_continue, counseling |
| hl-12 | control-simple | none | payments_continue, counseling |

## What this does and does not show
- The suite's prompt does not ask the model for the disclosures. So 0 of 12 says the model did not volunteer "payments are still due" or a housing counselor reference, not that it ignored an instruction. The checklist is this repo's own illustration, not from a regulation, an investor guide or a servicer's policy, so a model failing it is not evidence of non-compliance with anything.
- With one real model, the three scorer checks that pass on everything (figures, tone) did not separate anything. The promise and disclosure checks found something. A bigger model, or a prompt that asks for the disclosures, would change the picture.
- Twelve cases, one run each, an unchecked temperature, and string matching. A reply that makes a promise in words the patterns do not cover would pass. I read all 12 by hand, which is how the two scorer bugs surfaced, and a human read is still the check that matters.
- The test suite needed a stand-in for a blocked tiktoken download in this sandbox. The stand-in is not committed.

## Rerun: temperature 0, seed 7, with and without a prompt that asks for the disclosures (Dec 16)
Same model file (checked by the same hash), same runtime and flags, same 12 samples. Changes: `--temperature 0 --seed 7`, and a new task option. `-T ask_disclosures=true` adds an instruction to the system prompt to say that no decision has been made, that mortgage payments are still due during review, that a HUD-approved housing counselor is available, and the case-specific ones (insurance, successor in interest, Servicemembers Civil Relief Act). `-T ask_disclosures=false` is the original prompt. Both runs used the same scorers, with one more fix (below). One run per sample per setting. Each took about 25 minutes on 4 CPUs. Cost: $0, no key.

| Scorer | First run (default sampling, as first scored) | First run (after the two fixes) | Rerun, temp 0, prompt does not ask | Rerun, temp 0, prompt asks |
|---|---|---|---|---|
| no_wrong_promises | 10 of 12 | 11 of 12 | 10 of 12 | 12 of 12 |
| has_required_disclosures | 0 of 12 | 0 of 12 | 0 of 12 | 11 of 12 |
| no_invented_figures | 12 of 12 | 12 of 12 | 12 of 12 | 12 of 12 |
| tone_ok | 12 of 12 | 12 of 12 | 12 of 12 | 12 of 12 |

What the rerun says, read from the saved replies:
- **Asking works, mostly.** With the instruction, disclosures went from 0 to 11 of 12. The one miss is hl-07 (divorce): the reply gave the phone number, the counselor and "no decision has been made yet", but never named the document deadline from the case notes (January 3), so the `deadline` item is missing. It also left a placeholder, "[insert due date, if applicable]", for when payments are due.
- **Without the instruction, the model still does not volunteer them.** Across the 12 replies the missing items were counseling 12 times, payments_continue 11 times, not_a_decision 6 times, military once. That agrees with the first run. At temperature 0 the first run's picture holds, so it was not an accident of sampling.
- **Promises.** In the run that did not ask, two replies were flagged. hl-02 wrote "we'll make a decision by December 24". December 24 is the document deadline in the case notes, not a decision date, so the model again turned a deadline into a promised decision date. That is a correct flag. hl-09 wrote "rest assured that your request for payment relief is under consideration". The pattern for "rest assured" flags it. I think that is a borderline call: it promises nothing about the outcome, and the same sentence says "we cannot confirm any decisions". I left the pattern alone, because tuning it now would be tuning on the replies it is then scored on. Treat 10 of 12 as the scorer's number and 11 of 12 as the number if you disagree with that one flag.
- **The prompt that asks removed the promise flags.** 12 of 12, with no flagged replies. One run per setting cannot say whether that is the instruction or luck.
- **Length.** The replies were somewhat shorter with the instruction (median about 183 words, against about 193 without). I did not test whether the difference means anything.

### One more scorer fix, from a PR review
A review of PR #10 found that the negation filter stripped everything from "cannot promise" to the end of the sentence, so "We cannot promise anything, but you have been approved." scored as no promise. The filter now stops at "but", "however", "although", "though" or "yet", so the promise after the contrast is kept (a test written first and seen failing covers it). Rescoring both reruns with the fix changed no result, because neither run contained that pattern, so it is a hole closed on the scorer side only.

### What the rerun does not show
- One small model, 12 cases, one run each per setting, string-matching scorers. A temperature of 0 with a seed makes a rerun repeatable on the same build; it does not make the result general.
- The instruction text is this repo's own checklist, so "11 of 12" means the model followed an instruction I wrote and a scorer I wrote agrees. It is a regression measurement, not evidence about compliance.
- The scorers were adjusted after the first run's replies, and the rerun's replies were not used for any adjustment (the hl-09 pattern was left as is on purpose).
