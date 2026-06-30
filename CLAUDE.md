# Claude Instructions

This repository is the active development repo for utterance-level WikiDisputes/WikiTactics recoding. It is nested under a parent directory that contains source material. The parent directory is read-only for this project.

Follow the same guardrails as `AGENTS.md`:

- Orient before editing.
- Plan the intended file changes before applying them.
- Never write outside `wikidisputes-llm-recoding/`.
- Read sibling resources only when explicitly relevant.
- Do not copy raw full-corpus data into this repo.
- Prefer scripts that summarize large data with counts, schemas, hashes, and tiny safe samples.
- Keep local paths, outputs, logs, caches, and raw data out of git.
- Do not add API code or network-dependent workflows during the no-API bootstrap phase.
- Add or update tests for code changes and run relevant tests before stopping.
- Update `PROJECT_HISTORY.md` before stopping.

Use `configs/paths.example.yaml` as the tracked template for external locations. Machine-specific values belong only in ignored local config files.
