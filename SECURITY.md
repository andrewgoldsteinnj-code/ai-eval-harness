# Security

This repo tests AI models with fictional attack prompts. The prompts target only the model you choose to run them against. Nothing here scans or attacks an outside service.

## Reporting a problem
Please don't open a public issue for a security problem. Once the repo is public, use GitHub's "Report a vulnerability" button on the Security tab.

## What CI blocks (DECISIONS D3)
| Finding | What happens |
|---|---|
| A secret in any commit (gitleaks, full history) | Blocks the merge |
| A dependency finding rated high or critical that has a fixed release (OSV-Scanner) | Blocks the merge |
| A dependency finding with no known severity that has a fixed release | Blocks the merge (fail closed) |
| A medium or low finding, or any finding with no fix yet | Doesn't block. It goes in the list below and gets a GitHub issue. |
| A failed test | Blocks the merge |

## Known issues
Medium and low findings, and findings with no fix yet. Each line: package and version, ids, severity, status.

- None. OSV checked all 85 packages in `requirements-lock.txt` on 2026-12-05 with no results.

## Running against real models
- Local models through Ollama cost nothing and send nothing off the machine.
- Paid APIs need Andrew's OK and a spend cap set at the provider first. API keys go in environment variables, never in files in this repo.
- Inspect writes full prompts and replies to `logs/`, which is gitignored. Don't commit logs from paid or private runs.

## Adding a dependency
Ask Andrew first (CLAUDE.md). Then, for each new package:
1. It exists on PyPI under this exact name (no typosquat) and links to its source repo.
2. It is maintained: a release or commit in the last 12 months.
3. Its license is OSI-approved and fine for an MIT repo.
4. It is pinned in `requirements.txt`, and `requirements-lock.txt` is regenerated (steps at the top of that file).
5. The OSV-Scanner job passes.
