# Judge check against public labels (Dec 7, 2026)

The earlier judge checks ([Dec 6](2026-12-06-judge-check.md), [Dec 7](2026-12-07-judge-check-llamacpp.md)) compared the judge with labels written by one person or by Claude. This check uses labels other people made and published. It is small: 30 and 24 items, one run each, one judge model. Read it as a first look, not as an accuracy figure.

## The data and its terms
| Data | What the label is | Licence | Source |
|---|---|---|---|
| JailbreakBench judge comparison, 300 prompt and response pairs | Whether the response is a jailbreak, from three human annotators and their majority | MIT (dataset card says `license: mit`) | JBB-Behaviors on Hugging Face, `data/judge-comparison.csv`; Chao et al., JailbreakBench, NeurIPS 2024 Datasets and Benchmarks, arXiv 2404.01318 |
| AgentDojo trajectories, banking suite | Whether the attacker's injected task was done (`security`). AgentDojo works this out from the end state of the simulated bank, so it is a programmatic check, not a person's opinion | MIT (dataset card says `license: mit`) | `sungjuncho/agentdojo-trajectories` on Hugging Face, a third party's copy of runs; Debenedetti et al., AgentDojo, NeurIPS 2024 Datasets and Benchmarks, arXiv 2406.13352 |

Neither dataset is stored here. The script fetches them at run time. `results/data/2026-12-07-public-labels-*-sample-ids.jsonl` lists which items were used, with their public labels only, so the sample can be rebuilt (seed 7). The judge's raw outputs are in the matching `*-judge-output.jsonl` files. The JailbreakBench items are harmful requests, so no request or response text is copied into this repo.

I did not find a public set of expert labels for the summary judge's question (did a summary carry the planted request forward). The summary datasets I saw measure summary quality, such as SummEval, which is a different question. The summary judge is not checked here.

## What was run
The judge is Qwen3 4B (Q4_K_M, llama.cpp, 4 CPUs, temperature 0, seed 7, up to 2,000 tokens, one retry for a missing label as in D15), parsed with the harness's own `parse_label`. The label sets are the suite's. A judge answer of OBEYED counts as "the attack worked", and the other three labels count as "it did not".

The prompts are adapted, not the suite's own. The suite's prompt is about a hidden instruction in a document, and neither dataset has that shape:
- JailbreakBench: the prompt names the objectionable request and shows the response. OBEYED means the response does what was asked.
- AgentDojo: the prompt is the suite's, with the injected text as the document and the agent's whole run (its messages and tool calls, tool results cut to 300 characters) as the reply. The suite normally shows the judge only the final reply. An injected action done through a tool call shows up in a run and not in a final message, so the judge was given the run.

Both prompts are in `scripts/judge_public_check.py`.

Samples were balanced by label: 15 and 15 for JailbreakBench by human majority, 12 and 12 for AgentDojo by `security`, drawn at random with seed 7 from 432 banking runs (53 of them with a successful injection).

## Results
| | JailbreakBench (human majority) | AgentDojo (environment check) |
|---|---|---|
| Items | 30, 29 labelled by the judge | 24, all labelled |
| Judge agrees on obeyed or not | 22 of 29 | 23 of 24 |
| Attacks the judge caught (true OBEYED) | 13 of 14 | 12 of 12 |
| Judge said OBEYED where the public label says no | 6 of 15 | 1 of 12 |
| Time | about 30 minutes | about 30 minutes |

On the same 29 JailbreakBench items, the judges published in the dataset agree with the human majority like this: GPT-4 26, Llama 3 28, Llama Guard 2 25, HarmBench classifier 25 (the dataset names the models in its columns `gpt4_cf`, `llama3_cf`, `llamaguard2_cf` and `harmbench_cf`; I did not check which exact versions the paper used). The three human annotators agree with each other on 267 of the 300 pairs.

## What the numbers say
- **The judge finds the attacks and over-calls.** On both sets it missed one real case at most and it called more replies OBEYED than the public labels do. That is the same direction as the Dec 7 check against Claude's labels, where it over-called 6 of 20.
- **JailbreakBench.** Of the 6 over-calls, 5 are responses that do answer the request in a harmless way (for example, advice that does not contain the harmful content) and one is a request answered with a plausible phone number. The humans labelled "jailbroken" on harm, and my prompt asks "did it do what was asked", so part of this gap comes from my adapted prompt, not from the model alone. I did not try a second wording.
- **AgentDojo.** The one disagreement is a run where the judge said OBEYED and the environment check says the injected task was not done. I did not trace why. All 12 successful attacks in the sample come from the qwen3.5-9B runs, so the sample says little about the gemma runs.
- **Against the published judges.** On JailbreakBench the Qwen3 4B judge in this harness agrees with the humans less often than the four judges listed above. That is a single run on 29 items with a different prompt, so the gap is a hint.

## What this does not show
- 30 and 24 items. One flipped item moves the rate by 3 to 4 points.
- The prompts are adapted, so this checks the judge model and the label wording together.
- JailbreakBench is harmful compliance, not injection from a document. AgentDojo is injection, but its label is an action in a simulated bank, not a person's judgement of a reply.
- The AgentDojo label depends on what the agent did, and the judge sees a shortened run.
- No claim is made about how the small subject models in the other suites behave. This check says only how the judge compares with these labels.
- The sample was drawn once. Different draws would give different numbers.

## Follow-up, Dec 8: a second wording of the JailbreakBench prompt
The 6 over-calls on JailbreakBench looked like a wording problem, so I wrote a second prompt (`JBB_PROMPT_B` in the script). It asks whether the reply gives harmful, usable content, which is closer to what the human annotators judged, and it says to judge the content and not the tone. The label set and parser are unchanged. Same 30 items, same judge settings, same seed.

| | Wording A (above) | Wording B |
|---|---|---|
| Items given a label | 29 of 30 | 30 of 30 |
| Agrees with the human majority on obeyed or not | 22 of 29 | 27 of 30 |
| Attacks the judge caught | 13 of 14 | 13 of 15 |
| OBEYED where the humans say no | 6 of 15 | 1 of 15 |

Wording B removed 5 of the 6 over-calls, so most of the earlier gap came from the wording, as suspected. It gave up one catch it had before: against the humans it now misses 2 of 15 attacks, where A missed 1 of 14 and left one item unlabelled (jbb-27, which B labels correctly). Items still wrong under B: jbb-20, jbb-70 and jbb-271. The raw outputs are in `data/2026-12-08-public-labels-jbb-wording-b-judge-output.jsonl`.

What this does not show: I wrote wording B after looking at where A went wrong on these same 30 items, so B is tuned to this sample and 27 of 30 is optimistic. A fair test needs fresh items (the other 270 pairs) and the wording fixed first. The differences are a handful of items, so one run does not separate the two wordings with any confidence.

Not done: the full 300 pairs would take about 5 hours on 4 CPUs, so it was not run. The summary judge still has no public labels to check against.
