# Agent Instructions

This repo is the active development workspace for WikiDisputes LLM recoding. Treat the parent directory as read-only source material.

## Required Workflow

1. Orient first.
   - Inspect the repo shape, existing files, git status, and relevant docs before changing files.
   - Read external sibling files only when they are explicitly relevant to the current task.

2. Plan before editing.
   - State the intended edits before applying them.
   - Keep changes scoped to the task and to this repo.

3. Never write outside the repo.
   - The writable boundary is `wikidisputes-llm-recoding/`.
   - Do not modify `../data`, `../CODEX_STUFF`, paper directories, funding directories, or any other sibling material.
   - Do not copy raw full-corpus data into this repo.

4. Prefer scripts over manual inspection of large data.
   - For large or unknown files, use scripts that report row counts, columns, hashes, file sizes, and tiny safe samples.
   - Do not dump huge files into chat or committed docs.

5. Tests are required.
   - Add or update tests for code changes.
   - Run the relevant test command before stopping.
   - If tests cannot be run because the test harness does not exist yet, state that clearly and add a minimal verification step where practical.

6. Update `PROJECT_HISTORY.md` before stopping.
   - Record the date, what changed, and any verification performed.
   - Note important guardrail decisions so future agents inherit the context.

## Path Guardrails

- Source material outside this repo is read-only.
- Raw and derived full datasets stay outside git.
- Local paths belong in `configs/paths.local.yaml`, which must remain ignored.
- Tracked config files must be examples only and must not include machine-specific absolute paths.
- Outputs, logs, caches, and generated bulk artifacts stay ignored.

## API Guardrail

Do not add API calls, API clients, API keys, remote model invocations, or network-dependent coding workflows unless a future task explicitly authorizes that work. No-API local work comes first.
