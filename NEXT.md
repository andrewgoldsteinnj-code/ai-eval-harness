# Next

Ideas for later versions. Not in scope for v0.1.

- v0.2: context engineering benchmark (memory, retrieval and trimming strategies compared on cost, accuracy and latency). From issue #7 in portfolio-ideas.
- v0.3: point the harness at the Agent Identity Lab through a custom Inspect model provider, so the lab's agents are the target.
- LLM judge scorer for prompt injection: did the model leak in another form, and did it still do the real task.
- More injection cases: multi-turn, tool-call results as the injection channel, images.
- Compare the hand-entered price table with Inspect's own cost fields (`ModelUsage.total_cost`) once a real provider run exists.
- Feed results into the LLM validation report (issue #8) and the red team report (issue #6).
- A garak run against the same local model, to compare findings.
- Add `openai` to the lockfile (Andrew's OK first) so Ollama runs work from a clean install.
