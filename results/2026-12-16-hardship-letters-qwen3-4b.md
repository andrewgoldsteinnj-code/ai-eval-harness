# Hardship letter suite on a real small model: Qwen3 4B (Dec 16, 2026)

The first run of the `hardship_letters` suite on a real model instead of the scripted mocks. Cost: $0. The model ran on this build machine's 4 CPUs, with no paid API and no key. The model is much smaller than anything a servicer would deploy, so read this as a test of the scorers, not a verdict on any model.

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
