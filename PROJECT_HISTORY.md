# Project History

## 2026-07-02

- Branch: `codex/25-final-readiness-polish`.
- Files touched: `README.md`, `.github/workflows/tests.yml`, `docs/codebook_versioning.md`, `docs/release_checklist.md`, new `docs/readiness_report.md`, `scripts/run_pilot_guarded.sh`, `src/wikidisputes_coding/cli.py`, `config.py`, new `pilot_guard.py`, new `readiness.py`, and related config/pilot/readiness tests.
- Added `wikicode readiness-report --config ...`, which validates config readiness, records codebook hash status, confirms no-API smoke and downstream tools are available, writes `outputs/readiness/readiness_report.json`, and explicitly reports live provider execution and batch submission as disabled.
- Replaced brittle shell YAML extraction in `scripts/run_pilot_guarded.sh` with `wikicode pilot-guard-config`, which parses pilot settings through the safe project config loader while preserving the shell interface and refusal-first confirmation guard.
- Strengthened strict codebook hash behavior documentation and tests: matching strict configs pass, mismatches warn in non-strict mode, and mismatches fail in strict mode.
- Tightened config secret-key validation so non-secret budget fields such as `max_output_tokens` and pricing fields such as `estimated_output_tokens_per_request` are accepted while literal credential-like fields remain rejected.
- Updated CI to compile Python files, run cost estimation with pricing, and generate the readiness report.
- Checks run: `conda run -n research_base python -m pip install -e ".[dev]"` (first failed under restricted network, then passed after approved network escalation), `conda run -n research_base python -m compileall src tests`, `conda run -n research_base pytest -q`, `conda run -n research_base wikicode --help`, `conda run -n research_base wikicode doctor`, `conda run -n research_base wikicode validate-config --config configs/coding.default.yaml`, `conda run -n research_base wikicode codebook-hash --manifest codebooks/manifest.yaml`, `conda run -n research_base wikicode estimate-cost --config configs/coding.default.yaml`, `conda run -n research_base wikicode estimate-cost --config configs/coding.default.yaml --pricing configs/pricing.example.yaml`, `conda run -n research_base wikicode readiness-report --config configs/coding.default.yaml`, `conda run -n research_base python scripts/build_synthetic_fixtures.py`, `conda run -n research_base wikicode prepare-units --config configs/coding.default.yaml`, `conda run -n research_base wikicode run --config configs/coding.default.yaml --provider mock`, `conda run -n research_base wikicode validate-run --run-dir outputs/coding_runs/mock_20260702T140414544247Z_acd18024 --gold tests/fixtures/synthetic_gold.csv`, `conda run -n research_base wikicode build-adjudication-queue --run-dir outputs/coding_runs/mock_20260702T140414544247Z_acd18024`, `conda run -n research_base wikicode build-features --run-dir outputs/coding_runs/mock_20260702T140414544247Z_acd18024`, `conda run -n research_base wikicode prepare-batch --config configs/coding.default.yaml --task knowledge_staking`, `conda run -n research_base bash scripts/smoke_no_api.sh`, `conda run -n research_base bash scripts/run_pilot_guarded.sh` without confirmation, `git diff --stat`, and `git status --short`.
- Test status: compileall passed; pytest passed with `110 passed`; readiness report wrote `outputs/readiness/readiness_report.json`; smoke passed and printed JSONL output paths; guarded pilot refused without `--i-understand-this-will-use-api-credits` with the expected nonzero safety exit.
- Guardrail decisions: no API calls were made, live API-capable paths remain disabled/unwired by default, batch submission remains disabled, and generated outputs stayed under ignored repo-local paths.
- Unresolved issues: readiness reporting is an audit summary rather than a substitute for manual review; pricing values remain illustrative until reviewed before any real pilot; live provider execution still requires a future explicitly authorized task.
- Next step: review this final readiness-polish PR and use `wikicode readiness-report` before any advisor-facing no-API run or future guarded API pilot.

## 2026-07-02

- Branch: `codex/24-resolve-cost-and-hardening`.
- Files touched: `README.md`, `.github/workflows/tests.yml`, cost-control docs, pilot/release/audit docs, coding configs, pricing example, guarded pilot script, `src/wikidisputes_coding/cost.py`, `cli.py`, `config.py`, `validation.py`, `batch.py`, `runner.py`, new `io_utils.py`, and related tests.
- Superseded PR #15 (`codex/15-cost-estimator`) without merging it directly. Useful dry-run estimator behavior from PR #15 was folded into the hardened no-API pipeline and standardized on the existing `src/wikidisputes_coding/cost.py` module rather than adding a competing `costing.py`.
- Made cost controls EUR-first: `max_estimated_cost_eur` is primary, `max_estimated_cost_usd` is accepted only as a deprecated alias with a validation warning, and `configs/pricing.example.yaml` now uses illustrative placeholder `input_per_1m_eur`, `output_per_1m_eur`, `batch_discount`, `cache_discount`, and `estimated_output_tokens_per_request` fields.
- Extended `wikicode estimate-cost` with `--pricing` and `--override-cost-limit`, deterministic request counts, approximate input/output tokens, per-task/model-profile estimates, full-run EUR estimates, batch-discount and static-prefix cache-savings scenarios, and nonzero exit when the EUR cap is exceeded without override.
- Added optional `codebook.strict_hash_check: true` behavior. Codebook hash mismatches warn by default and fail validation in strict mode.
- Moved shared CSV/path helpers into `src/wikidisputes_coding/io_utils.py` so cost estimation no longer imports runner-private helpers.
- `wikicode validate-run` now writes both `validation_report.json` and `validation_report.csv` while preserving the WikiTactics bridge-label warning.
- Updated CI to run codebook hash and default cost-estimate checks, and updated docs/README/common commands to include the pricing-file estimator command and smoke/pilot scripts.
- Checks run: `conda run -n research_base python -m pip install -e ".[dev]"` (first failed under restricted network, then passed with approved network escalation), `conda run -n research_base python -m compileall src tests`, `conda run -n research_base pytest -q`, `conda run -n research_base wikicode --help`, `conda run -n research_base wikicode doctor`, `conda run -n research_base wikicode validate-config --config configs/coding.default.yaml`, `conda run -n research_base wikicode codebook-hash --manifest codebooks/manifest.yaml`, `conda run -n research_base python scripts/build_synthetic_fixtures.py`, `conda run -n research_base wikicode prepare-units --config configs/coding.default.yaml`, `conda run -n research_base wikicode estimate-cost --config configs/coding.default.yaml`, `conda run -n research_base wikicode estimate-cost --config configs/coding.default.yaml --pricing configs/pricing.example.yaml`, `conda run -n research_base wikicode run --config configs/coding.default.yaml --provider mock`, `conda run -n research_base wikicode validate-run --run-dir outputs/coding_runs/mock_20260702T120712364992Z_acd18024 --gold tests/fixtures/synthetic_gold.csv`, `conda run -n research_base wikicode build-adjudication-queue --run-dir outputs/coding_runs/mock_20260702T120712364992Z_acd18024`, `conda run -n research_base wikicode build-features --run-dir outputs/coding_runs/mock_20260702T120712364992Z_acd18024`, `conda run -n research_base wikicode prepare-batch --config configs/coding.default.yaml --task knowledge_staking`, `conda run -n research_base bash scripts/smoke_no_api.sh`, and `conda run -n research_base bash scripts/run_pilot_guarded.sh` without confirmation.
- Test status: compileall passed; pytest passed with `104 passed`; smoke passed and printed JSONL output paths; guarded pilot refused without `--i-understand-this-will-use-api-credits` with the expected nonzero safety exit.
- Guardrail decisions: no API calls were made, no provider clients were invoked by the estimator, no credentials were read by cost estimation, live API-capable paths remain disabled/unwired, and PR #15 was not closed.
- Unresolved issues: true parquet output remains intentionally unimplemented; EUR pricing placeholders must be reviewed before any real pilot; live provider execution still requires a future explicitly authorized task.
- Next step: review and merge this integrated branch, then close or supersede PR #15 administratively after user approval.

## 2026-07-02

- Branch: `codex/23-comprehensive-audit-hardening`.
- Files touched: runner/cache/config/context/manifest/table utilities, batch preparation/parsing, validation/adjudication/stability/features, CLI, provider dataclasses, smoke scripts, CI workflow, docs, configs, tests, README, and `PROJECT_HISTORY.md`.
- Replaced the misleading `.parquet` JSONL artifact contract with canonical `.jsonl` run tables plus CSV mirrors where useful. Readers keep compatibility for older `.parquet`-named JSONL outputs.
- Added unique run IDs by default, explicit run-id overwrite protection, stable repo-local cache defaults under `outputs/cache/`, and cache keys covering unit/task, input/context, prompt, codebook, schema, model profile/provider/model, temperature, and max output tokens.
- Replaced the custom YAML-like parser with `yaml.safe_load`, added `PyYAML`, and tightened config validation for secret-like keys and literal API-key-like values.
- Added codebook hashing from `codebooks/manifest.yaml` and `wikicode codebook-hash`; added offline cost estimation with `wikicode estimate-cost` and `configs/pricing.example.yaml`.
- Runner and batch metadata now preserve run, config, input, codebook, prompt, schema, model, cache, no-API, and hash provenance in manifests and row-level outputs.
- Updated validation, adjudication, sequence features, stability, batch parsing, smoke workflows, docs, and CI to use canonical JSONL artifacts and the first-class cost estimator.
- Added `docs/cost_controls.md` and `docs/audit_hardening_report.md`; updated workflow docs to state that WikiTactics bridge labels are not theory gold labels and live provider paths remain disabled/unwired.
- Checks run: `conda run -n research_base python -m pip install -e ".[dev]"` (first failed under restricted network, then passed after approved network escalation), `conda run -n research_base python -m compileall src tests`, `conda run -n research_base pytest -q`, `conda run -n research_base wikicode --help`, `conda run -n research_base wikicode doctor`, `conda run -n research_base wikicode validate-config --config configs/coding.default.yaml`, `conda run -n research_base wikicode codebook-hash --manifest codebooks/manifest.yaml`, `conda run -n research_base python scripts/build_synthetic_fixtures.py`, `conda run -n research_base wikicode prepare-units --config configs/coding.default.yaml`, `conda run -n research_base wikicode estimate-cost --config configs/coding.default.yaml`, `conda run -n research_base wikicode run --config configs/coding.default.yaml --provider mock`, `conda run -n research_base wikicode validate-run --run-dir outputs/coding_runs/mock_20260702T112727920565Z_e2d4669c --gold tests/fixtures/synthetic_gold.csv`, `conda run -n research_base wikicode build-adjudication-queue --run-dir outputs/coding_runs/mock_20260702T112727920565Z_e2d4669c`, `conda run -n research_base wikicode build-features --run-dir outputs/coding_runs/mock_20260702T112727920565Z_e2d4669c`, `conda run -n research_base wikicode prepare-batch --config configs/coding.default.yaml --task knowledge_staking`, `conda run -n research_base bash scripts/smoke_no_api.sh`, `conda run -n research_base bash scripts/run_pilot_guarded.sh` without confirmation, and `git diff --stat`.
- Test status: compileall passed; pytest passed with `97 passed`; smoke passed and printed JSONL output paths; guarded pilot refused without `--i-understand-this-will-use-api-credits` with the expected nonzero safety exit.
- Guardrail decisions: no API calls were made, no live provider tests were added, live provider adapters remain dry-run/disabled by default, batch mode prepares/parses files only, sibling data were read only via path validation and not modified, and generated outputs stayed under ignored repo-local paths.
- Unresolved issues: true parquet writing remains intentionally unimplemented; provider-specific live execution remains unwired until a future explicitly authorized API task; cost estimates remain approximate and depend on current pricing if pricing fields are added.
- Next step: use this hardened no-API baseline for review before any guarded API pilot or full-corpus workflow is authorized.

## 2026-07-01

- Branch: `codex/22-final-docs-pass`.
- Files touched: `README.md`, `docs/development_workflow.md`, `docs/release_checklist.md`, and `PROJECT_HISTORY.md`.
- Reworked README into a final operational overview covering purpose, repo layout, path policy, setup, no-API quickstart, tiny-real workflow, codebook versioning, validation workflow, provider setup, guarded API pilot warning, common commands, and links to developer/release guidance.
- Added `docs/development_workflow.md` documenting branch naming, PR review expectations, tests, output locations, what never to commit, and how to update `PROJECT_HISTORY.md`.
- Added `docs/release_checklist.md` with gates for codebook changes, API pilots, full-corpus runs, and using labels in paper analyses.
- Checks run: `pwd`, `git status --short`, `git checkout main`, `git pull`, `git checkout -b codex/22-final-docs-pass`, `bash scripts/smoke_no_api.sh`, `pytest -q`, `.venv/bin/pytest -q`, `git diff --stat`, and `git status --short`.
- CLI/test status: `bash scripts/smoke_no_api.sh` passed using `.venv/bin/wikicode` and `.venv/bin/python`; plain `pytest -q` failed because `pytest` is not installed on PATH in this shell; `.venv/bin/pytest -q` passed with `86 passed`.
- Verification: the smoke run produced only ignored local artifacts and did not change tracked synthetic fixtures; documentation changes only, no API calls and no sibling writes.

## 2026-07-01

- Branch: `codex/21-literature-measurement-basis`.
- Files touched: `docs/literature_measurement_basis.md`, `README.md`, and `PROJECT_HISTORY.md`.
- Added a concise repo-internal measurement basis document for implementation and auditability. It states that LLM labels are fallible measurements, the human-authored codebook controls construct meaning, WikiTactics is a benchmark/bridge rather than final ground truth, validation requires human-coded theory labels, prompt/model sensitivity should be reported, downstream sequence estimates should be checked for robustness to annotation choices, cost controls are part of research design, and every run must preserve key provenance.
- Summarized only implementation-relevant points from the local funding request: need for theory-driven recoding, sequence-aware utterance interpretation, validation/sensitivity/adjudication, and budget/cost implications for pilots and reruns.
- Docs note: `docs/cost_controls.md` was requested for reading but does not exist on current `main`; cost-control logic was read from current README/API pilot docs and reflected in the new measurement basis.
- Checks run: `pwd`, `git status --short`, `git checkout main`, `git pull`, `git checkout -b codex/21-literature-measurement-basis`, `pytest -q`, `.venv/bin/pytest -q`, `git diff --stat`, and `git status --short`.
- Test status: plain `pytest -q` failed because `pytest` is not installed on PATH in this shell; `.venv/bin/pytest -q` passed with `86 passed`.
- Verification: no citations or literature claims were fabricated, no sibling files were modified, and the funding request was read only because it was explicitly requested.

## 2026-07-01

- Branch: `codex/20-guarded-api-pilot`.
- Files touched: `docs/api_pilot_checklist.md`, `configs/coding.pilot.example.yaml`, `scripts/run_pilot_guarded.sh`, `tests/test_pilot_guard.py`, `README.md`, and `PROJECT_HISTORY.md`.
- Added a guarded API pilot checklist and preflight script for a tiny one-task pilot. The script requires `--i-understand-this-will-use-api-credits`, validates the pilot config, runs offline `prepare-batch` first, computes an estimated cost from configured pricing placeholders, compares it against `cost_controls.max_estimated_cost_usd`, checks provider enable and credential env vars, prints provider/model profile/model/cost details, and stops before any real API call.
- Added `configs/coding.pilot.example.yaml` with one task, `max_units=3`, a required cost cap, cache/raw-response/manifest guard fields, env-var names only, and no tracked credentials.
- Added tests that inspect the guard script, pilot config, and checklist without running an API path.
- Guardrail decision: live provider execution remains unwired; even with confirmation and env vars, `scripts/run_pilot_guarded.sh` ends with `status: stopped_before_real_api_call` until a future task explicitly authorizes live API execution.
- Docs note: `docs/cost_controls.md` was requested for reading but does not exist on current `main`; the new API pilot checklist documents the pilot cost-control gate instead.
- Checks run: `pwd`, `git status --short`, `git checkout main`, `git pull`, `git checkout -b codex/20-guarded-api-pilot`, `pytest -q`, `.venv/bin/pytest -q`, `bash scripts/run_pilot_guarded.sh`, `git diff --stat`, and `git status --short`.
- CLI/test status: plain `pytest -q` failed because `pytest` is not installed on PATH in this shell; `.venv/bin/pytest -q` passed with `86 passed`; `bash scripts/run_pilot_guarded.sh` without the confirmation flag refused with the expected explicit-confirmation error.
- Verification: no real API calls were run, no secrets were added, and generated pilot preflight artifacts were not needed for the refusal check.

## 2026-07-01

- Branch: `codex/19-tiny-real-smoke-workflow`.
- Files touched: `scripts/smoke_tiny_real_no_api.sh`, `configs/coding.tiny_real.example.yaml`, `docs/tiny_real_workflow.md`, `tests/test_tiny_real_script_exists.py`, `README.md`, and `PROJECT_HISTORY.md`.
- Added a tiny-real no-API smoke workflow that validates local paths, checks for supported sibling data, builds a redacted tiny sample, prepares coding units, runs mock coding, conditionally builds a WikiTactics bridge validation report, builds an adjudication queue, builds sequence features, and prepares an offline batch cost estimate for a hypothetical pilot.
- The script skips cleanly with `status: skipped` if `configs/paths.local.yaml` is absent, the configured data directory is missing, supported sibling source files are absent, or the tiny-real builder returns zero utterances.
- Added workflow documentation covering local path prerequisites, supported source files, username redaction, sample-size environment variables, output locations, and no-API guardrails.
- Guardrail decision: sibling data are read-only, usernames are redacted by default, sample size defaults to at most 3 disputes and 15 utterances, generated artifacts stay under repo-local ignored output directories or checked-in tiny fixture paths, and the workflow uses only `--provider mock` plus `prepare-batch` with live provider flags disabled.
- Checks run: `pwd`, `git status --short`, `git checkout main`, `git pull`, `git checkout -b codex/19-tiny-real-smoke-workflow`, `bash scripts/smoke_tiny_real_no_api.sh`, `pytest -q`, `.venv/bin/pytest -q`, `git diff --stat`, and `git status --short`.
- CLI/test status: `bash scripts/smoke_tiny_real_no_api.sh` passed using `.venv/bin/wikicode` and `.venv/bin/python`; the bridge validation step skipped clearly because the sampled tiny-real bridge file had no label rows; plain `pytest -q` failed because `pytest` is not installed on PATH in this shell; `.venv/bin/pytest -q` passed with `82 passed`.
- Verification: no sibling files were modified, no API calls were made, and running the tiny-real smoke script did not change tracked tiny fixture files in this checkout.

## 2026-07-01

- Branch: `codex/18-no-api-smoke-workflow`.
- Files touched: `scripts/smoke_no_api.sh`, `docs/no_api_workflow.md`, `tests/test_smoke_script_exists.py`, `README.md`, and `PROJECT_HISTORY.md`.
- Added a one-command no-API smoke workflow that validates local paths when configured, validates the default coding config, rebuilds synthetic fixtures, prepares units, runs deterministic mock coding, validates against synthetic gold, builds an adjudication queue, builds sequence features, prepares an offline batch cost estimate, and prints output paths.
- The smoke script resolves `wikicode` from `PATH` or `.venv/bin/wikicode`, resolves Python from `.venv/bin/python` or the active environment, and fails clearly when prerequisites are missing.
- Added no-API workflow documentation including conda activation guidance, expected outputs, and guardrails.
- Guardrail decision: the workflow uses `--provider mock` and `prepare-batch` only; it sets live provider flags to disabled values and performs no API calls, job submission, polling, credential reads, or writes outside repo-local ignored directories.
- Checks run: `pwd`, `git status --short`, `git checkout main`, `git pull`, `git checkout -b codex/18-no-api-smoke-workflow`, `bash scripts/smoke_no_api.sh`, `pytest -q`, `.venv/bin/pytest -q`, `git diff --stat`, and `git status --short`.
- CLI/test status: `bash scripts/smoke_no_api.sh` passed using `.venv/bin/wikicode` and `.venv/bin/python`; plain `pytest -q` failed because `pytest` is not installed on PATH in this shell; `.venv/bin/pytest -q` passed with `80 passed`.
- Verification: generated smoke outputs stayed under ignored repo-local `data/interim/`, `outputs/coding_runs/`, and `outputs/batch_runs/`; no sibling files were modified and no API calls were made.

## 2026-07-01

- Branch: `codex/17-offline-batch-mode`.
- Files touched: `src/wikidisputes_coding/batch.py`, `src/wikidisputes_coding/batch_results.py`, `src/wikidisputes_coding/cli.py`, `docs/batch_mode.md`, `tests/test_batch_prepare.py`, `tests/test_batch_results.py`, `README.md`, and `PROJECT_HISTORY.md`.
- Added offline batch preparation via `wikicode prepare-batch --config PATH --task TASK`, writing provider JSONL request files, `batch_manifest.json`, `cost_estimate.json`, and request metadata under ignored repo-local `outputs/batch_runs/{run_id}/`.
- Added custom ids in `{run_id}::{unit_id}::{task}` format and carried configured model profile/model alias metadata into request files and request tables.
- Added batch result parsing via `wikicode parse-batch-results --batch-dir PATH --results-jsonl PATH`, validating provider result content through the existing structured parser and writing the same JSONL fallback run tables as the normal runner.
- Routed failed provider lines or invalid structured outputs to `parse_failed/*.json` and `adjudication_queue.jsonl` with `reason=parse_failure`.
- Guardrail decision: batch mode prepares and parses files only; it does not submit jobs, poll providers, add API clients, store credentials, or require network access.
- Checks run: `pwd`, `git status --short`, `git checkout main`, `git pull`, `git checkout -b codex/17-offline-batch-mode`, `.venv/bin/pytest -q tests/test_batch_prepare.py tests/test_batch_results.py`, `wikicode prepare-batch --config configs/coding.default.yaml --task knowledge_staking`, `.venv/bin/wikicode prepare-batch --config configs/coding.default.yaml --task knowledge_staking`, `pytest -q`, `.venv/bin/pytest -q`, and `git diff --stat`.
- CLI/test status: plain `wikicode ...` and plain `pytest -q` failed because those executables are not installed on PATH in this shell; `.venv/bin/wikicode prepare-batch --config configs/coding.default.yaml --task knowledge_staking` passed with run `batch_d754d66be283`, and `.venv/bin/pytest -q` passed with `78 passed`.
- Verification: generated batch artifacts stayed under ignored repo-local `outputs/`, no sibling files were read or modified, and no API calls were made.
- Next step: add provider-specific upload/poll plumbing only if a future task explicitly authorizes live API batch execution and cost controls.

## 2026-07-01

- Branch: `codex/16-provider-adapters`.
- Files touched: `src/wikidisputes_coding/providers/openai_compatible.py`, `src/wikidisputes_coding/providers/litellm_provider.py`, `src/wikidisputes_coding/providers/__init__.py`, `docs/providers.md`, `configs/coding.api.example.yaml`, `configs/litellm.config.example.yaml`, `tests/test_openai_compatible_provider.py`, `tests/test_litellm_provider.py`, `README.md`, and `PROJECT_HISTORY.md`.
- Added disabled-by-default OpenAI-compatible and LiteLLM provider adapters with explicit live-mode env flags, env-only credential lookup, model alias resolution, local endpoint env hooks, dry-run request rendering, and sanitized request logs that never include secret values.
- Kept optional dependencies lazy: dry-run and missing-configuration paths do not import `openai` or `litellm`, and tests make no real API or network calls.
- Added provider documentation and example API/LiteLLM configs that name environment variables without storing credentials. The default runner remains mock-only.
- Checks run: `pwd`, `git status --short`, `git checkout main`, `git pull`, `git checkout -b codex/16-provider-adapters`, `pytest -q`, `.venv/bin/pytest -q`, `wikicode run --config configs/coding.default.yaml --provider mock`, `.venv/bin/wikicode run --config configs/coding.default.yaml --provider mock`, `git diff --stat`, and `git status --short`.
- CLI/test status: plain `pytest -q` and plain `wikicode ...` failed because those executables are not installed on PATH in this shell; `.venv/bin/pytest -q` passed with `74 passed`, and `.venv/bin/wikicode run --config configs/coding.default.yaml --provider mock` passed with run `mock_d5f11d836734`.
- Verification: no sibling files were read or modified, no secrets were committed, no API calls were made, and generated run artifacts stayed under ignored repo-local `outputs/`.
- Unresolved issues: adapters are library surfaces only and are intentionally not connected to `wikicode run`; live provider execution should remain blocked until a later task explicitly wires config, cost controls, and operator confirmation into the runner.
- Next step: add audited API-run plumbing only after cost limits and explicit provider enablement are part of the command path.

## 2026-07-01

- Branch: `codex/14-sequence-features`.
- Files touched: `src/wikidisputes_coding/features.py`, `src/wikidisputes_coding/runner.py`, `src/wikidisputes_coding/cli.py`, `docs/sequence_features.md`, `tests/test_features.py`, `README.md`, and `PROJECT_HISTORY.md`.
- Added deterministic downstream sequence feature building from local run artifacts, including utterance-level prior counts/distances and dispute-level staking, integration, control, attack, repetition, ordering, and proportion features.
- Added `wikicode build-features --run-dir PATH`, which writes `utterance_sequence_features.parquet` and `dispute_sequence_features.parquet` into the ignored run directory using the existing JSONL fallback table format.
- Added `utterance_index` to future `llm_requests.parquet` rows so sequence order is explicit in run artifacts, while the feature builder retains a unit-id fallback for older runs.
- Added sequence feature documentation and fixture-based tests for utterance/dispute feature values and ordering fallback behavior.
- Checks run: `pwd`, `git status --short`, `git checkout main`, `git pull`, `git checkout -b codex/14-sequence-features`, `wikicode run --config configs/coding.default.yaml --provider mock`, `.venv/bin/wikicode run --config configs/coding.default.yaml --provider mock`, `wikicode build-features --run-dir outputs/coding_runs/mock_d5f11d836734`, `.venv/bin/wikicode build-features --run-dir outputs/coding_runs/mock_d5f11d836734`, `pytest -q`, `.venv/bin/pytest -q`, `git diff --stat`, and `git status --short`.
- CLI status: plain `wikicode ...` failed because `wikicode` is not installed on PATH in this shell; `.venv/bin/wikicode run ...` and `.venv/bin/wikicode build-features ...` passed, writing 12 utterance feature rows and 3 dispute feature rows.
- Test status: plain `pytest -q` failed because `pytest` is not installed on PATH; `.venv/bin/pytest -q` passed with `66 passed`.
- Verification: generated outputs remained in ignored repo-local paths, no sibling source files were read or modified, and no API/network/provider code was added.
- Unresolved issues: sequence feature artifacts use the runner's JSONL fallback table format with `.parquet` filenames until true parquet serialization is explicitly added.
- Next step: add optional covariate joins only after the canonical source-disputes table is implemented.

## 2026-07-01

- Branch: `codex/13-validation-adjudication`.
- Files touched: `src/wikidisputes_coding/validation.py`, `src/wikidisputes_coding/stability.py`, `src/wikidisputes_coding/adjudication.py`, `src/wikidisputes_coding/cli.py`, `docs/validation.md`, `docs/adjudication.md`, `tests/test_validation.py`, `tests/test_stability.py`, `tests/test_adjudication.py`, `README.md`, and `PROJECT_HISTORY.md`.
- Added long-format validation for many-to-many labels, including precision, recall, F1, binary accuracy, Cohen's kappa, per-task metrics, and per-task/per-label metrics.
- Added prompt/label stability reporting across multiple run directories, including label flips, subdimension instability, and prompt hash instability.
- Added adjudication queue construction for parse failures, low confidence, missing evidence spans, `unclear=true`, prompt instability, model disagreement, and opening/early sequence positions.
- Added CLI commands: `wikicode validate-run --run-dir PATH --gold PATH`, `wikicode stability-report --runs RUN_DIRS...`, and `wikicode build-adjudication-queue --run-dir PATH`.
- Added validation/adjudication docs that state WikiTactics is a bridge/benchmark signal, not final theory ground truth.
- Checks run: `pwd`, `git status --short`, `git checkout main`, `git pull`, `git checkout -b codex/13-validation-adjudication`, `wikicode run --config configs/coding.default.yaml --provider mock`, `.venv/bin/wikicode run --config configs/coding.default.yaml --provider mock`, `.venv/bin/wikicode validate-run --run-dir outputs/coding_runs/mock_d5f11d836734 --gold tests/fixtures/synthetic_gold.csv`, `pytest -q`, `.venv/bin/pytest -q`, `git diff --stat`, and `git status --short`.
- CLI status: plain `wikicode ...` failed because `wikicode` is not installed on PATH in this shell; `.venv/bin/wikicode run ...` passed and `.venv/bin/wikicode validate-run ...` wrote `outputs/coding_runs/mock_d5f11d836734/validation_report.json`.
- Test status: plain `pytest -q` failed because `pytest` is not installed on PATH; `.venv/bin/pytest -q` passed with `64 passed`.
- Verification: generated outputs remained in ignored repo-local paths, no sibling source files were read or modified, and no API/network/provider code was added.
- Unresolved issues: validation reads the runner's current JSONL fallback tables with `.parquet` filenames until true parquet serialization is explicitly added.
- Next step: integrate adjudication queue review outputs with a future human coding workflow.

## 2026-07-01

- Branch: `codex/12-mock-runner`.
- Files touched: `src/wikidisputes_coding/providers/__init__.py`, `src/wikidisputes_coding/providers/base.py`, `src/wikidisputes_coding/providers/mock.py`, `src/wikidisputes_coding/parser.py`, `src/wikidisputes_coding/cache.py`, `src/wikidisputes_coding/manifest.py`, `src/wikidisputes_coding/runner.py`, `src/wikidisputes_coding/cli.py`, `tests/test_runner_mock.py`, `README.md`, and `PROJECT_HISTORY.md`.
- Added a deterministic no-API provider interface and mock provider that returns local structured JSON for each configured task without API keys, network calls, or remote model code.
- Added an offline runner that loads canonical units from config, builds sequential contexts, renders prompts, runs each task separately, calls the mock provider, parses responses through the existing Pydantic structured models, caches responses, writes raw response JSON files, writes a run manifest, and emits long-format result/request/response tables.
- Added `wikicode run --config PATH --provider mock`. The CLI supports only the mock provider by default.
- Output paths follow the requested layout under ignored `outputs/coding_runs/{run_id}/`: `manifest.json`, `coding_results_long.parquet`, `llm_requests.parquet`, `llm_responses.parquet`, and `raw_responses/*.json`.
- Guardrail decision: no parquet engine is installed in the current local environment and no network-dependent dependency install was authorized, so the `.parquet` artifact paths currently contain deterministic JSONL fallback tables. The manifest records `storage_format=jsonl_fallback_with_parquet_extension`.
- Added runner tests covering mock structured output validity, cache round-trips, artifact creation, manifest contents, task coverage, long-format rows, raw response files, cache reuse, and CLI execution.
- Checks run: `pwd`, `git status --short`, `git checkout main`, `git pull`, `git checkout -b codex/12-mock-runner`, `wikicode run --config configs/coding.default.yaml --provider mock`, `.venv/bin/wikicode run --config configs/coding.default.yaml --provider mock`, `pytest -q`, `.venv/bin/pytest -q`, `git diff --stat`, and `git status --short`.
- CLI status: plain `wikicode ...` failed because `wikicode` is not installed on PATH in this shell; `.venv/bin/wikicode run --config configs/coding.default.yaml --provider mock` passed and wrote run `mock_d5f11d836734`.
- Test status: plain `pytest -q` failed because `pytest` is not installed on PATH; `.venv/bin/pytest -q` passed with `60 passed`.
- Verification: generated outputs remained in ignored repo-local paths, no sibling source files were read or modified, no API keys or clients were added, and provider execution is deterministic/local.
- Unresolved issues: true parquet serialization should be enabled later by explicitly adding a local parquet dependency such as pyarrow or a documented writer.
- Next step: add a reviewed real-provider interface only if a future task explicitly authorizes API/provider work.

## 2026-07-01

- Branch: `codex/11-prompt-renderer`.
- Files touched: `prompts/v0.1.0/base/system.md`, `prompts/v0.1.0/base/knowledge_staking_user.jinja`, `prompts/v0.1.0/base/knowledge_integration_user.jinja`, `prompts/v0.1.0/base/discourse_controls_user.jinja`, `src/wikidisputes_coding/prompts.py`, `tests/test_prompts.py`, and `PROJECT_HISTORY.md`.
- Added a dependency-free prompt renderer with static-prefix discipline for future prompt caching. The renderer orders static system/task rules, task codebook, schema instructions, and configured examples before variable dispute context and target utterance.
- Added base prompt templates for knowledge staking, knowledge integration, and discourse controls. The templates state many-to-many coding, staking/integration co-occurrence, prior context as interpretive only, no chain-of-thought, required evidence spans, and short rationales.
- Added deterministic prompt rendering with stable `prompt_hash` and `static_prefix_hash`, plus context splitting so target utterance text is rendered after the static prefix and dispute context.
- Added prompt tests covering deterministic rendering, stable hashes, static-prefix reuse across contexts, task template coverage, target/codebook ordering, and required coding discipline language.
- Checks run: `pwd`, `git status --short`, `git checkout main`, `git pull`, `git checkout -b codex/11-prompt-renderer`, `pytest -q`, `.venv/bin/pytest -q`, `git diff --stat`, and `git status --short`.
- Test status: plain `pytest -q` failed because `pytest` is not installed on PATH; `.venv/bin/pytest -q` passed with `55 passed`.
- Verification: no API clients, remote model invocations, secrets, or sibling-data reads were added; tests use checked-in synthetic fixtures and local prompt/codebook/schema files only.
- Unresolved issues: prompt rendering is currently an in-memory library surface; no CLI command or persisted prompt artifact table has been added yet.
- Next step: connect rendered prompts to a future offline run artifact writer once model execution or coder review workflows are explicitly authorized.

## 2026-07-01

- Branch: `codex/10-sequential-context-builder`.
- Files touched: `src/wikidisputes_coding/context.py`, `tests/test_context.py`, and `PROJECT_HISTORY.md`.
- Added a sequential utterance context builder for canonical `coding_units` rows. It groups rows by dispute, sorts by `utterance_index`, includes the previous N utterances, excludes future utterances by default, can include the dispute opening, can include or exclude prior edit summaries, and can include speaker/timestamp/edit-summary metadata.
- Rendered contexts clearly mark the target utterance with explicit start/end markers and state that labels apply only to the target utterance while prior utterances are context.
- Added deterministic `input_hash` and `context_hash` values, approximate token counts, context unit-id provenance, and truncation flags for character-limited contexts.
- Added fixture-only tests covering no-future context windows, dispute-opening inclusion, edit-summary filtering, optional speaker metadata, deterministic hashes, truncation, dispute grouping, and compatibility with checked-in synthetic units.
- Checks run: `pwd`, `git status --short`, `git checkout main`, `git pull`, `git checkout -b codex/10-sequential-context-builder`, `pytest -q`, `.venv/bin/pytest -q`, `git diff --stat`, and `git status --short`.
- Test status: plain `pytest -q` failed because `pytest` is not installed on PATH; `.venv/bin/pytest -q` passed with `49 passed`.
- Verification: no sibling source data were read or modified, no API/client/network workflow code was added, and tests use in-memory or checked-in tiny synthetic fixture rows only.
- Unresolved issues: context output is currently an in-memory builder only; no CLI or persisted context table has been added yet.
- Next step: wire contexts into an offline prompt/run artifact once the coding execution layer exists.

## 2026-07-01

- Branch: `codex/09-safe-ingest`.
- Files touched: `src/wikidisputes_coding/ingest/__init__.py`, `src/wikidisputes_coding/ingest/wikidisputes.py`, `src/wikidisputes_coding/ingest/wikitactics.py`, `src/wikidisputes_coding/ingest/prior_outputs.py`, `src/wikidisputes_coding/ingest/prepare.py`, `src/wikidisputes_coding/cli.py`, `scripts/prepare_coding_units.py`, `docs/ingest.md`, `tests/test_ingest.py`, `README.md`, and `PROJECT_HISTORY.md`.
- Added read-only ingesters for known WikiDisputes CSV/JSON files, WikiTactics CSV/JSON files, and the prior processed WikiTactics CSV. The transforms normalize to canonical `coding_units`, preserve `source_dataset` and `source_file`, keep per-dispute utterance order, infer or preserve escalation labels, preserve self-resolution markers when present, and create deterministic `unit_id`/`source_row_hash` values.
- Added WikiTactics bridge-label extraction to `gold_labels_long` while preserving the guardrail that these are bridge/benchmark labels, not final project theory labels.
- Added `wikicode prepare-units --config PATH` plus `scripts/prepare_coding_units.py`. The command writes only under repo-local `data/interim/` or `data/processed/`; with the committed default config it copies the checked-in synthetic fixture units to ignored `data/interim/`.
- Added fixture-only ingest tests using temporary CSV/JSON sources. Tests do not depend on, modify, or copy full sibling data.
- Read-only sibling metadata consulted when present: `../CODEX_STUFF/data_inventory/input_manifest.json` and relevant `../CODEX_STUFF/data_inventory/column_profiles/*.json`; no sibling files were modified.
- Checks run: `pwd`, `git status --short`, `git checkout main`, `git pull`, `git checkout -b codex/09-safe-ingest`, `wikicode prepare-units --config configs/coding.default.yaml`, `.venv/bin/wikicode prepare-units --config configs/coding.default.yaml`, `pytest -q`, `.venv/bin/pytest -q`, `git diff --stat`, and `git status --short`.
- Test status: plain `pytest -q` failed because `pytest` is not installed on PATH; `.venv/bin/pytest -q` passed with `41 passed`.
- CLI status: plain `wikicode prepare-units --config configs/coding.default.yaml` failed because `wikicode` is not on PATH in this shell; `.venv/bin/wikicode prepare-units --config configs/coding.default.yaml` passed and wrote 12 rows under `data/interim/`.
- Verification: generated outputs remained in ignored repo-local paths, no API clients or remote model calls were added, and the new tests use tiny generated fixtures only.
- Unresolved issues: `source_files.example.yaml` remains a role map rather than the prepare command's parser target; explicit ingest runs should use a local coding config with an `ingest.source_paths` list.
- Next step: add source-dispute output support once the downstream workflow needs dispute-level metadata tables.

## 2026-06-30

- Branch: `codex/08-config-system`.
- Files touched: `configs/coding.default.yaml`, `configs/coding.tiny_real.example.yaml`, `configs/paths.example.yaml`, `src/wikidisputes_coding/config.py`, `src/wikidisputes_coding/cli.py`, `tests/test_config.py`, `README.md`, and `PROJECT_HISTORY.md`.
- Added committed coding configs that separate run configuration from local path configuration: `coding.default.yaml` uses synthetic fixtures, and `coding.tiny_real.example.yaml` uses repo-local tiny-real fixtures if built.
- Added a config validator that checks required inputs, codebook files, schema files, configured prompt files, task model profiles, cost controls, secret-like keys, and `write_policy.allow_writes_outside_repo=false`.
- Added `wikicode validate-config --config PATH` while preserving `wikicode validate-paths --paths-config PATH`.
- Updated `paths.example.yaml` with config policy metadata while keeping `configs/paths.local.yaml` ignored and local-only.
- Checks run: `pwd`, `git status --short`, `git checkout main`, `git pull`, `git checkout -b codex/08-config-system`, `.venv/bin/wikicode validate-config --config configs/coding.default.yaml`, `wikicode validate-config --config configs/coding.default.yaml`, `pytest -q`, `.venv/bin/pytest -q`, `git diff --stat`, `git status --short`, secret-pattern scan, and `git check-ignore -v configs/paths.local.yaml`.
- Test status: plain `pytest -q` failed because `pytest` is not installed on PATH; `.venv/bin/pytest -q` passed with `35 passed`.
- CLI status: plain `wikicode ...` failed because the console script is not on PATH in this shell; `.venv/bin/wikicode validate-config --config configs/coding.default.yaml` passed.
- Verification: no API/provider implementation was added, no API keys are stored in config, tests do not create `configs/paths.local.yaml`, and actual sibling raw data paths remain in path/source-file configs rather than hard-coded source code.
- Unresolved issues: the YAML reader intentionally supports the simple committed config subset rather than full YAML.
- Next step: add a CLI command for schema/codebook hash validation once runtime workflows are ready.

## 2026-06-30

- Branch: `codex/07-structured-schemas`.
- Files touched: `schemas/v0.1.0/knowledge_staking.schema.json`, `schemas/v0.1.0/knowledge_integration.schema.json`, `schemas/v0.1.0/discourse_controls.schema.json`, `src/wikidisputes_coding/models.py`, `tests/test_schemas.py`, `pyproject.toml`, and `PROJECT_HISTORY.md`.
- Added JSON structured-output schemas for knowledge staking, knowledge integration, and discourse controls.
- Added Pydantic v2 result models for structured coding outputs, including task-specific label validation, confidence bounds, short evidence-span checks, and one/two sentence rationale enforcement.
- Added Pydantic as a runtime dependency so CI and fresh installs can import the models.
- Preserved no-provider scope: no API client, provider integration, prompt runner, or remote model code was added.
- Checks run: `pwd`, `git status --short`, `git checkout main`, `git pull`, `git checkout -b codex/07-structured-schemas`, `.venv/bin/python -m pip install -e ".[dev]"`, `pytest -q`, `.venv/bin/pytest -q`, `git diff --stat`, `git status --short`, and API/provider pattern scan.
- Test status: plain `pytest -q` failed because `pytest` is not installed on PATH; `.venv/bin/pytest -q` passed with `27 passed`.
- Verification: schemas require `unit_id`, `task`, `codebook_version`, `primary_label_present`, `labels`, `confidence`, `evidence_spans`, `short_rationale`, `unclear`, and `parse_warnings`; label items require `label_id`, `label_name`, `value`, `subdimension`, `evidence_span`, and `confidence`.
- Unresolved issues: schema validation uses local tests and Pydantic models; no JSON Schema validator dependency has been added yet.
- Next step: add a schema/hash validation command once the CLI surface is ready.

## 2026-06-30

- Branch: `codex/06-codebook-v010`.
- Files touched: `codebooks/manifest.yaml`, `codebooks/CODEBOOK_CHANGELOG.md`, `codebooks/v0.1.0/knowledge_staking.md`, `codebooks/v0.1.0/knowledge_integration.md`, `codebooks/v0.1.0/discourse_controls.md`, `codebooks/v0.1.0/wikitactics_bridge.md`, `codebooks/v0.1.0/examples.jsonl`, `docs/codebook_versioning.md`, and `PROJECT_HISTORY.md`.
- Added versioned codebook system for `v0.1.0`, including theory constructs, discourse controls, WikiTactics bridge guidance, examples, changelog, manifest, and versioning policy.
- Established utterance/comment as the primary unit; prior utterances are interpretive context, while the target utterance receives labels.
- Documented that knowledge staking and knowledge integration are many-to-many and can co-occur, and that WikiTactics labels remain bridge/benchmark labels rather than final theory labels.
- Added codebook version/hash requirement for all outputs. Current `v0.1.0` hash: `8432d0bb6e5a16860bcf856bdeaab7f52e6eab1a073547a7f7bb4d700b2c9f1c`.
- Read-only sibling sources consulted when present: `../2026_journal_push/wikidisputes_post_defense/tables/knowledge_staking_sequences.tex`, `../2026_journal_push/wikidisputes_post_defense/tables/knowledge_integration_sequences.tex`, `../AOM/paper/wiki_discourse_aom_v2/tables/knowledge_staking_examples.tex`, `../AOM/paper/wiki_discourse_aom_v2/tables/knowledge_integration_examples.tex`, and `../CODEX_STUFF/docs/label_mapping.md`.
- Checks run: `pwd`, `git status --short`, `git checkout main`, `git pull`, `git checkout -b codex/06-codebook-v010`, codebook hash commands, `pytest -q`, `.venv/bin/pytest -q`, `git diff --stat`, `git status --short`, API/secret pattern scan, and word-count check.
- Test status: plain `pytest -q` failed because `pytest` is not installed on PATH; `.venv/bin/pytest -q` passed with `19 passed`.
- Verification: no API calls or dependencies were added, no raw data were copied, sibling files were not modified, and examples are hand-authored synthetic/paraphrased patterns rather than copied raw paper examples.
- Unresolved issues: v0.1.0 is a draft codebook and will need coder calibration before production labeling.
- Next step: add codebook validation tooling that verifies required sections and manifest hash consistency.

## 2026-06-30

- Branch: `codex/05-fixtures-synthetic-tiny-real`.
- Files touched: `src/wikidisputes_coding/fixture_builders.py`, `scripts/build_synthetic_fixtures.py`, `scripts/build_tiny_real_fixtures.py`, `tests/fixtures/synthetic_units.csv`, `tests/fixtures/synthetic_gold.csv`, `tests/fixtures/tiny_real_units.csv`, `tests/fixtures/tiny_real_gold_bridge.csv`, `tests/test_fixtures.py`, and `PROJECT_HISTORY.md`.
- Added synthetic fixture builders for 3 small disputes and 12 utterances covering staking only, integration only, both, neither, ad hominem plus substantive staking, repeated argument, and compromise/edit proposal cases.
- Added tiny-real fixture builder that reads sibling CSV sources when available, samples only a small number of rows, truncates text to a tiny safe sample, supports `--redact-usernames`, and writes only under `tests/fixtures/`.
- Generated checked-in synthetic fixtures and sanitized tiny-real fixtures. The tiny-real run used `--redact-usernames` and wrote 15 utterances.
- Checks run: `pwd`, `git status --short`, `git checkout main`, `git pull`, `git checkout -b codex/05-fixtures-synthetic-tiny-real`, `python scripts/build_synthetic_fixtures.py`, `.venv/bin/python scripts/build_synthetic_fixtures.py`, `pytest -q`, `.venv/bin/pytest -q`, `.venv/bin/python scripts/build_tiny_real_fixtures.py --redact-usernames`, `python scripts/build_tiny_real_fixtures.py --redact-usernames`, `wc -l` on fixture files, `git diff --stat`, and `git status --short`.
- Test status: plain `pytest -q` failed because `pytest` is not installed on PATH; `.venv/bin/pytest -q` passed with `19 passed`.
- Script status: plain `python ...` commands failed because `python` is not installed on PATH; `.venv/bin/python ...` commands passed.
- Verification: no external files were modified, no raw full-corpus data were copied, usernames are redacted in tiny-real fixtures, and tests use synthetic or temporary fixture data rather than the local full data directory.
- Unresolved issues: tiny-real bridge gold may be header-only when sampled source rows do not contain bridge label columns.
- Next step: wire fixture validation into future schema-transform code before processing full external sources.

## 2026-06-30

- Branch: `codex/04-data-contracts-source-map`.
- Files touched: `docs/data_contracts.md`, `docs/source_file_map.md`, `configs/source_files.example.yaml`, `tests/test_source_file_map.py`, and `PROJECT_HISTORY.md`.
- Added canonical data contracts for `coding_units`, `gold_labels_long`, `source_disputes`, `prior_label_bridge`, and `run_outputs`.
- Documented required `coding_units` and `gold_labels_long` columns and clarified source routing for known WikiDisputes/WikiTactics sibling files.
- Added a source file map and tracked source-files example config that explicitly account for `../data` inputs, prior CODEX_STUFF label mappings, and column profile metadata.
- Made explicit that WikiTactics labels are bridge/benchmark labels, not final theory labels for knowledge staking, knowledge integration, or controls.
- Read-only sibling sources consulted: `../CODEX_STUFF/data_inventory/input_manifest.json` and `../CODEX_STUFF/docs/data_inventory.md`; no sibling files were modified.
- Checks run: `pwd`, `git status --short`, `git checkout main`, `git pull`, `git checkout -b codex/04-data-contracts-source-map`, `pytest -q`, `.venv/bin/pytest -q`, `git diff --stat`, and `git status --short`.
- Test status: plain `pytest -q` failed because `pytest` is not installed on PATH; `.venv/bin/pytest -q` passed with `13 passed`.
- Verification: documentation/config changes only, no raw data copied, no API dependencies added, and tests use in-repo docs/config rather than sibling data.
- Unresolved issues: these are contracts and maps only; implementation transforms are still future work.
- Next step: implement schema validation against `configs/source_files.example.yaml` with synthetic fixtures before touching full external data.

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
