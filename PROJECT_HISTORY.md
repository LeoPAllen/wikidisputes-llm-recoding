# Project History

## 2026-06-30

- Branch: `codex/03-external-data-inventory`.
- Follow-up fix: narrowed inventory role classification so pytest fixture files under system temp directories are not mislabeled as ignored in GitHub Actions.
- Checks run: `.venv/bin/pytest -q`.
- Test status: `10 passed`.

## 2026-06-30

- Branch: `codex/03-external-data-inventory`.
- Files touched: `src/wikidisputes_coding/external_paths.py`, `src/wikidisputes_coding/inventory.py`, `src/wikidisputes_coding/cli.py`, `scripts/inventory_external_sources.py`, `docs/external_data_inventory.md`, `tests/test_inventory.py`, and `PROJECT_HISTORY.md`.
- Added a read-only external resource inventory tool for `../data`, `../CODEX_STUFF/data_inventory`, `../CODEX_STUFF/config/label_mapping.json`, `../CODEX_STUFF/docs/*.md`, and `../funding_request/EUR_20260613`.
- The inventory reports metadata only: relative path, file size, modified time, SHA-256 hash, detected format, feasible row counts or top-level lengths, field names, notes, and role classification.
- Added a large-JSON guard so oversized JSON payloads are not loaded just to count or sample them.
- Added a script that writes only repo-local outputs: tracked `docs/external_data_inventory.md` and ignored `data/interim/external_inventory.json`.
- Added fixture-based tests using temporary directories only; tests do not touch local sibling data.
- Checks run: `pwd`, `git status --short`, `git checkout main`, `git pull`, `git checkout -b codex/03-external-data-inventory`, `.venv/bin/pytest -q`, `python scripts/inventory_external_sources.py --help`, `.venv/bin/python scripts/inventory_external_sources.py --help`, `.venv/bin/python scripts/inventory_external_sources.py --paths-config configs/paths.local.yaml`, `git diff --stat`, and `git status --short`.
- Test status: `.venv/bin/pytest -q` passed with `10 passed`; plain `pytest -q` failed because `pytest` is not installed on PATH.
- Script status: plain `python scripts/inventory_external_sources.py --help` failed because `python` is not installed on PATH; `.venv/bin/python scripts/inventory_external_sources.py --help` passed.
- Inventory status: `configs/paths.local.yaml` exists, so the inventory was run once and found 58 files.
- Verification: no raw data were copied, no API dependencies were added, and `data/interim/external_inventory.json` remains ignored.
- Unresolved issues: CSV parsing is intentionally conservative and records a metadata note when a file has encoding or structural issues.
- Next step: add a CLI wrapper for the inventory script or a schema-inspection command once the command surface is settled.

## 2026-06-30

- Branch: `codex/02-python-package-skeleton`.
- Files touched: `pyproject.toml`, `src/wikidisputes_coding/__init__.py`, `src/wikidisputes_coding/cli.py`, `tests/test_smoke.py`, `.github/workflows/tests.yml`, `README.md`, `.gitignore`, and `PROJECT_HISTORY.md`.
- Added a Python 3.11+ package skeleton using a `src/` layout and a `wikicode` console script.
- Added offline/no-API CLI commands: `wikicode --help`, `wikicode doctor`, and `wikicode validate-paths --paths-config configs/paths.local.yaml`.
- Added path validation that skips cleanly when local path config is absent, so CI and fresh clones do not need machine-specific paths.
- Added pytest smoke tests and a GitHub Actions workflow that installs the package and runs `pytest -q`.
- Checks run: `pwd`, `git status --short`, `git checkout main`, `git pull`, `git checkout -b codex/02-python-package-skeleton`, `python -m pip install -e ".[dev]"` (failed because `python` is not installed), `python3 -m pip install -e ".[dev]"` (failed because Homebrew Python is externally managed), `.venv/bin/python -m pip install -e ".[dev]"`, `.venv/bin/pytest -q`, `.venv/bin/wikicode --help`, `.venv/bin/wikicode doctor`, `.venv/bin/wikicode validate-paths --paths-config configs/paths.local.yaml`, `git diff --stat`, and `git status --short`.
- Test status: `5 passed`.
- Verification: no API dependencies were added, CI does not require `configs/paths.local.yaml`, and the local `.venv` is ignored.
- Unresolved issues: this is a skeleton only; coding schemas and data summarization commands are not implemented yet.
- Next step: add the first offline data/schema inspection command using tiny synthetic fixtures.

## 2026-06-30

- Branch: `codex/01-guardrails-memory`.
- Files touched: `README.md`, `AGENTS.md`, `CLAUDE.md`, `PROJECT_HISTORY.md`, `.gitignore`, `docs/path_policy.md`, and `configs/paths.example.yaml`.
- Bootstrapped repository guardrail documentation for the nested `wikidisputes-llm-recoding` active development repo.
- Documented that parent sibling resources are read-only source material and that raw full-corpus data must remain outside git.
- Added local-first, no-API guidance for utterance-level WikiDisputes/WikiTactics coding work focused on knowledge staking, knowledge integration, and controls.
- Added path policy and tracked example paths config while preserving ignored local paths.
- Checks run: `pwd`, `git status --short`, `git checkout main`, `git pull`, `git checkout -b codex/01-guardrails-memory`, `git diff --stat`, `git status --short`, test-file discovery, `git check-ignore`, and file-presence checks.
- Test status: no pytest tests or Python project test configuration exist yet, so `pytest -q` was not run.
- Verification: repository contains no API implementation code from this bootstrap, no raw data were copied, and generated/local paths are ignored.
- Unresolved issues: no test harness exists yet.
- Next step: add the first small offline code module with synthetic fixtures and pytest coverage.
