# Development Workflow

This repo is the only writable workspace for WikiDisputes LLM recoding code. Sibling directories are read-only source material.

## Branches

Use short task branches with the `codex/` prefix:

```text
codex/NN-short-task-name
```

Examples:

- `codex/18-no-api-smoke-workflow`
- `codex/21-literature-measurement-basis`

Start from current `main`, confirm the tree is clean, then create the branch:

```sh
git status --short
git checkout main
git pull
git checkout -b codex/NN-task-name
```

## PR Expectations

Every PR should be scoped to one task. Review should check:

- No unrelated refactors or generated bulk artifacts.
- No writes outside this repo.
- No raw full-corpus data copied into git.
- No secrets, API keys, tokens, provider job ids, or machine-specific absolute paths.
- Docs updated when behavior, workflow, configs, or guardrails change.
- Tests added or updated for code/script changes.
- `PROJECT_HISTORY.md` updated before stopping.

## Tests To Run

For ordinary code or docs changes:

```sh
pytest -q
```

In this local shell, the repo venv may be needed:

```sh
.venv/bin/pytest -q
```

For workflow changes, also run the relevant script:

```sh
bash scripts/smoke_no_api.sh
bash scripts/smoke_tiny_real_no_api.sh
bash scripts/run_pilot_guarded.sh
```

The guarded pilot script should refuse without `--i-understand-this-will-use-api-credits`.

## Outputs

Generated outputs belong only in ignored repo-local paths:

- `outputs/`
- `data/interim/`
- `data/processed/`
- `logs/`
- `cache/`
- `.cache/`
- `tmp/`

The canonical local table format is JSONL with `.jsonl` filenames, plus CSV mirrors where useful for inspection. Do not introduce `.parquet` filenames unless true parquet writing is implemented and tested.

## Never Commit

Do not commit:

- `configs/paths.local.yaml`
- `.env` files or credentials
- API keys, bearer tokens, provider job ids, or secret-bearing logs
- Raw full-corpus data
- Derived full-corpus outputs
- Local databases
- Bulk generated outputs from `outputs/`, `data/interim/`, or `data/processed/`
- Machine-specific absolute paths in tracked configs

## Updating PROJECT_HISTORY.md

Add a new dated entry at the top for each task. Include:

- Branch name.
- Files touched.
- What changed.
- Tests and commands run.
- Test status, including PATH fallback details when relevant.
- Guardrail decisions.
- Any unresolved issues or intentionally deferred work.

Keep entries factual and useful for the next agent. Note when a requested file was absent, when a command failed because tooling was not on `PATH`, or when a workflow intentionally skipped a step.
