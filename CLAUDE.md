# AI Eval Harness: rules for Claude Code

Read DECISIONS.md before starting work. Log finished work in PROGRESS.md.

## Rules
- Build fresh. No code, prompts, data or client details from any company or college. Companies, people and systems in test cases are fictional.
- No secrets ever. Never commit keys, tokens or .env files. The secrets in test cases are fake and made per sample.
- Free by default. CI and tests use scripted mock models only. Local models (Ollama) are fine. Any run against a paid API needs Andrew's OK and a spend cap first.
- Prices in prices.json are entered by hand with the date checked. Never guess a price.
- Plain writing: no em dashes, no filler. `tests/test_content.py` checks the em dash rule.
- Framework IDs (NIST, OWASP, MITRE ATLAS) are checked against the source before they go in. If not checked, say so in the file.
- The README says it was built with Claude Code and reviewed by Andrew Goldstein, and lists known limits.
- Andrew reviews and merges every change. Ask before adding any dependency or anything that costs money.
- Small and done beats big. New ideas go in NEXT.md.

## Workflow
- Work on a feature branch and open a draft PR. Never push to main.
- One suite or one issue per session.
- Tests must pass before finishing (a Stop hook runs `pytest -q`).
- Setup: `python3.12 -m venv .venv && .venv/bin/pip install -r requirements-lock.txt -r requirements-dev.txt`.
