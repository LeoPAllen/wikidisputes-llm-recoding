# Project History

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
