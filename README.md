# WikiDisputes LLM Recoding

This repository is the active development workspace for recoding utterance-level WikiDisputes and WikiTactics data. The project builds local-first tooling for knowledge staking, knowledge integration, and discourse-control measurement.

LLM labels are treated as fallible measurements, not theoretical truth. The human-authored codebook controls construct meaning; WikiTactics labels are bridge/benchmark signals; validation for theory claims must use human-coded project labels. See [docs/literature_measurement_basis.md](docs/literature_measurement_basis.md).

## Repo Layout

- `src/wikidisputes_coding/`: package code and CLI commands.
- `configs/`: tracked example/default configs. Machine-specific paths belong only in ignored `configs/paths.local.yaml`.
- `codebooks/`: versioned theory and bridge codebooks.
- `schemas/`: structured-output schemas.
- `prompts/`: deterministic prompt templates.
- `scripts/`: local workflow scripts.
- `tests/`: pytest suite and small synthetic/tiny fixtures.
- `docs/`: workflow, data, validation, provider, and release guidance.
- `outputs/`, `data/interim/`, `data/processed/`: generated local artifacts, ignored by git.

## Path Policy

The parent `wikipedia_discourse/` directory is read-only source material. Do not write to `../data`, `../CODEX_STUFF`, paper directories, funding directories, or any other sibling path. Raw full-corpus data stay outside this repo.

Generated outputs, caches, logs, local path configs, secrets, and full-corpus derivatives must stay ignored. See [docs/path_policy.md](docs/path_policy.md).

## Setup

Install the package for local development:

```sh
python -m pip install -e ".[dev]"
```

If using local sibling data, create an ignored local paths file:

```sh
cp configs/paths.example.yaml configs/paths.local.yaml
```

Then edit `configs/paths.local.yaml` for your machine.

## No-API Quickstart

Run the deterministic local smoke workflow:

```sh
bash scripts/smoke_no_api.sh
```

It rebuilds synthetic fixtures, validates config, prepares units, runs the mock provider, validates against synthetic gold, builds adjudication and sequence-feature artifacts, estimates cost offline, prepares a no-submit batch file, and prints output paths. It performs no API calls.

Manual equivalent:

```sh
wikicode validate-config --config configs/coding.default.yaml
wikicode prepare-units --config configs/coding.default.yaml
wikicode codebook-hash --manifest codebooks/manifest.yaml
wikicode estimate-cost --config configs/coding.default.yaml
wikicode estimate-cost --config configs/coding.default.yaml --pricing configs/pricing.example.yaml
wikicode run --config configs/coding.default.yaml --provider mock
wikicode validate-run --run-dir outputs/coding_runs/RUN_ID --gold tests/fixtures/synthetic_gold.csv
wikicode build-adjudication-queue --run-dir outputs/coding_runs/RUN_ID
wikicode build-features --run-dir outputs/coding_runs/RUN_ID
wikicode prepare-batch --config configs/coding.default.yaml --task knowledge_staking
```

See [docs/no_api_workflow.md](docs/no_api_workflow.md).

## Tiny-Real Workflow

When `configs/paths.local.yaml` points to sibling data, run:

```sh
bash scripts/smoke_tiny_real_no_api.sh
```

This reads a tiny sibling-data sample, redacts usernames by default, writes sanitized fixtures inside this repo, runs the mock/no-API pipeline, and skips cleanly if local paths or supported source files are absent. See [docs/tiny_real_workflow.md](docs/tiny_real_workflow.md).

## Codebook Versioning

All theory and bridge labels are governed by versioned codebooks. Output rows that use codebook interpretation should preserve `codebook_version` and codebook hash. Do not change construct meaning in place; create a new codebook version for ontology or measurement changes. See [docs/codebook_versioning.md](docs/codebook_versioning.md).

## Validation Workflow

Validation compares `coding_results_long.jsonl` against long-format gold labels:

```sh
wikicode validate-run --run-dir outputs/coding_runs/RUN_ID --gold tests/fixtures/synthetic_gold.csv
```

Use bridge labels for engineering checks only. Theory validation requires human-coded project labels. Prompt/model sensitivity and downstream sequence robustness should be reported. See [docs/validation.md](docs/validation.md), [docs/adjudication.md](docs/adjudication.md), and [docs/sequence_features.md](docs/sequence_features.md).

## Provider Setup Overview

The default runner is local and mock-only. Optional OpenAI-compatible and LiteLLM adapters exist as disabled-by-default library surfaces. Live mode requires explicit env flags and credential env vars; secrets must never be committed. See [docs/providers.md](docs/providers.md).

Offline batch preparation is available and does not submit jobs:

```sh
wikicode prepare-batch --config configs/coding.default.yaml --task knowledge_staking
```

See [docs/batch_mode.md](docs/batch_mode.md).

## Guarded API Pilot Warning

The guarded pilot script is a preflight checklist, not a live execution path:

```sh
bash scripts/run_pilot_guarded.sh --i-understand-this-will-use-api-credits
```

It validates the pilot config, runs an offline EUR cost estimate, checks cost caps and required env vars, prints provider/model/cost details, and stops before any real API call. Live provider execution remains unwired until explicitly authorized. See [docs/api_pilot_checklist.md](docs/api_pilot_checklist.md).

## Current Readiness Status

Ready for no-API smoke testing, synthetic/tiny-real fixture workflows, codebook/prompt/schema validation, mock coding, cost estimation, validation, adjudication, and sequence-feature export. Not yet wired for live API execution or full-corpus production recoding.

## Common Commands

```sh
wikicode --help
wikicode doctor
wikicode validate-paths --paths-config configs/paths.local.yaml
wikicode validate-config --config configs/coding.default.yaml
wikicode codebook-hash --manifest codebooks/manifest.yaml
wikicode estimate-cost --config configs/coding.default.yaml
wikicode estimate-cost --config configs/coding.default.yaml --pricing configs/pricing.example.yaml
wikicode readiness-report --config configs/coding.default.yaml
wikicode prepare-units --config configs/coding.default.yaml
wikicode run --config configs/coding.default.yaml --provider mock
wikicode validate-run --run-dir outputs/coding_runs/RUN_ID --gold tests/fixtures/synthetic_gold.csv
wikicode stability-report --runs outputs/coding_runs/RUN_A outputs/coding_runs/RUN_B
wikicode build-adjudication-queue --run-dir outputs/coding_runs/RUN_ID
wikicode build-features --run-dir outputs/coding_runs/RUN_ID
wikicode prepare-batch --config configs/coding.default.yaml --task knowledge_staking
wikicode parse-batch-results --batch-dir outputs/batch_runs/RUN_ID --results-jsonl provider_results.jsonl
bash scripts/smoke_no_api.sh
bash scripts/run_pilot_guarded.sh
pytest -q
```

## Developer Workflow

See [docs/development_workflow.md](docs/development_workflow.md) for branch naming, PR expectations, tests, output handling, commit hygiene, and `PROJECT_HISTORY.md` updates.

See [docs/release_checklist.md](docs/release_checklist.md) before changing codebooks, running an API pilot, running full-corpus jobs, or using labels in paper analyses.
