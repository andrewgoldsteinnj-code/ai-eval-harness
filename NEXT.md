# Next

Ideas for later versions. Not in scope for v0.1.

- v0.3: point the harness at the Agent Identity Lab through a custom Inspect model provider, so the lab's agents are the target.
- LLM judge scorer for prompt injection: obeyed, reported or refused; did it leak in another form; did it still do the real task. The first real run had 2 report-only cases scored as failures.
- More injection cases: multi-turn, tool-call results as the injection channel, images.
- Compare the hand-entered price table with Inspect's own cost fields (`ModelUsage.total_cost`) once a real provider run exists.
- Feed results into the LLM validation report (issue #8) and the red team report (issue #6).
- A garak run against the same local model, to compare findings.
- Run denial of wallet on a small reasoning model (for example qwen3 on Ollama), where overthinking attacks are aimed.
- More denial-of-wallet cases per technique: the same decoy gave 1.5x on one document and 4.3x on another.
- Context benchmark: paraphrased questions so retrieval is harder; a summary-memory strategy (one extra model call to compress old sections); a poisoned section in the handbook to measure how each strategy changes exposure to indirect prompt injection; embeddings retrieval if a dependency is approved.
- Warn when a provider reports truncation, or when prompt tokens in the log are far below the prompt's size.
