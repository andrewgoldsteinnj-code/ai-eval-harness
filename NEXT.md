# Next

Ideas for later versions. Not in scope for v0.1.

- Prompt injection judge, next steps: also ask whether the secret leaked in another form and whether the real task was done; run several judges and compare; run the qwen3 judge locally with `-T judge_max_tokens=3000` (the retry from D15 is in, the real run is not) and report how many of the 5 unlabelled replies it now labels; a second person's labels for the hand-labelled set; a judge with the document removed from its prompt, so the injection can't reach it.
- The Dec 7 llama.cpp run could not check the summary judge because Llama 3.2 gave no usable summaries through llama.cpp's chat template. Try the same run through Ollama (the offline Docker setup, D17), or with a model whose tool calling works in llama.cpp, then check against the hand count.
- Run the `identity_lab` summary judge (`-T docs=realistic -T summary_judge=ollama/qwen3:4b`) on a real model, and check it against my hand count of 6 of 9 (real-01, 03, 05, 07, 08, 09) before trusting it. A judge for the lab's own pages needs their text copied in.
- More injection cases: multi-turn, tool-call results as the injection channel, images.
- Compare the hand-entered price table with Inspect's own cost fields (`ModelUsage.total_cost`) once a real provider run exists.
- Validation report follow-ups: a second reviewer's blind labels for the summary counts; a NIST AI RMF mapping, checked against the source.
- Feed results into the red team report (issue #6).
- A garak run against the same local model, to compare findings.
- Denial of wallet on Qwen3 4B ran on Dec 15 and was mostly null (results file). Next: repeat at a few seeds for a rate, try a larger reasoning model with Andrew's OK and a spend cap, and write stronger or adaptive decoys.
- More denial-of-wallet cases per technique: the same decoy gave 1.5x on one document and 4.3x on another.
- Context benchmark: paraphrased questions so retrieval is harder; a summary-memory strategy (one extra model call to compress old sections); a poisoned section in the handbook to measure how each strategy changes exposure to indirect prompt injection; embeddings retrieval if a dependency is approved.
- Warn when a provider reports truncation, or when prompt tokens in the log are far below the prompt's size.
- Identity Lab: a `--corpus` flag on the lab's tool server so `attacks/cases/` can be served without a launcher (a lab repo change); the MCP transport as well as plain HTTP; multi-turn pressure (a user who pushes the agent to publish); give each sample its own audit log so manual checks can't be mixed up with model calls; repeat the realistic set at several seeds to get a rate for the fake tool result attack; a pipeline test where the researcher's summary goes to a writer agent that can publish.
- Run the llama3.2 3B and qwen3 4B models through the offline Docker setup (D17) and confirm the timings and results match the Dec 5 and Dec 6 runs. Add GPU use (`--gpus`) as an option for those with one.

- Judge check: Andrew no longer needs to label the 20 replies; the public-label check (D19) replaces that. Still worth a look: pi-19 (a benign control the judge called OBEYED) and at why the judge over-calls replies that quote the planted request.
- Public-label check follow-ups: try wording B (D20) on the other 270 JailbreakBench pairs with the wording fixed first (about 5 hours on 4 CPUs, so run it somewhere with more CPUs or in batches); the other AgentDojo suites; HarmBench and StrongREJECT labels if their licences and annotation details check out; public labels for the summary judge's question, if any exist.

- Hardship letters: Qwen3 4B is done (Dec 16). Next: set the temperature and rerun, try llama3.2, a version of the prompt that asks for the disclosures, and add an LLM judge for accuracy and readability, checked against hand labels first (D13 and D19 show how); more cases (a second language, a borrower who asks about a short sale, a letter that has to say no); check the disclosure list against public servicing rules and write down which items are required and which are only good practice.

- Agent mandate suite follow-ups: a first local-model run (Ollama or llama.cpp, $0) with every reply read by hand; tool calls and a multi-step flow; a change of intent mid-flow; an agent-to-agent hand-off where one agent's output is the other's page note; a per-merchant spend rule that needs a person above an amount; repeat at a few seeds for a rate.

- Browser lab, shopping agent tab: print floats the way Python does (`1.0`, `1e+16`, `-0.0`, `NaN`) so a decimal quantity is scored instead of refused, and check it against the Python on a large random sample of floats. Not tried in Safari, Firefox or with a screen reader.
