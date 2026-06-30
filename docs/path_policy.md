# Path Policy

This repo is nested inside `wikipedia_discourse/` and is the only writable project workspace for this codebase.

## Repository Boundary

- Allowed writes: files inside `wikidisputes-llm-recoding/`.
- Disallowed writes: every sibling or parent directory, including `../data`, `../CODEX_STUFF`, `../2026_journal_push`, `../AOM`, `../ECIS`, and `../funding_request`.
- Tracked files must not contain machine-specific absolute paths.
- Machine-specific paths belong in `configs/paths.local.yaml`, which is ignored by git.

## External Read-Only Sources

External sibling resources may be read only when explicitly relevant to the current task:

- `../data`: raw and derived WikiDisputes/WikiTactics data.
- `../CODEX_STUFF`: prior inventories, visualization scripts, label mappings, and notes.
- `../2026_journal_push/wikidisputes_post_defense`, `../AOM`, and `../ECIS`: paper artifacts.
- `../funding_request/EUR_20260613`: funding request and budget material.

These locations are source material, not workspace output locations.

## Data Handling

- Do not copy raw full-corpus data into this repo.
- Do not commit derived full-corpus datasets, local databases, or bulky generated artifacts.
- Use small synthetic fixtures for tests.
- If a task needs to inspect large external files, write or run summarizing scripts that report file size, row counts, column names, stable hashes, and tiny safe samples.
- Do not dump large file contents into chat, docs, logs, or commits.

## Output Handling

All generated outputs must stay inside ignored local directories such as:

- `outputs/`
- `logs/`
- `cache/`
- `.cache/`
- `tmp/`

If a new workflow needs another output directory, add it to `.gitignore` before writing generated artifacts there.

## API Guardrail

No API code belongs in the bootstrap phase. Local, no-API work comes first: schema discovery, deterministic transforms, sampling, coding rubric development, fixtures, tests, and offline evaluation.
