# WikiDisputes LLM Recoding

This is the active development repo for recoding utterance-level WikiDisputes and WikiTactics data. The tool codes utterances for knowledge staking, knowledge integration, and controls.

The parent `wikipedia_discourse/` directory is read-only source material for this repo. It contains raw and derived datasets, prior inventories and notes, paper artifacts, and funding materials. Those files are inputs for orientation and analysis only; this repo must not modify them.

Raw full-corpus data remain outside git. Keep data in the parent `../data` tree, and commit only source code, documentation, lightweight configuration examples, tests, and small synthetic fixtures.

All no-API work comes first. The repository should support local inspection, schema checks, deterministic transforms, sampling, test fixtures, and offline evaluation before any external API workflow is considered. There is no API code in this bootstrap.

The measurement basis is documented in [docs/literature_measurement_basis.md](docs/literature_measurement_basis.md). In short: LLM labels are fallible measurements, the human-authored codebook controls construct meaning, WikiTactics is a bridge/benchmark rather than final theory ground truth, and every run must preserve enough provenance for audit.

## Repository Boundaries

- Read from sibling resources only when they are explicitly relevant to the task.
- Never write outside this repo.
- Do not copy raw full-corpus data into this repo.
- Use scripts to summarize large files with row counts, columns, hashes, and tiny safe samples instead of manually dumping data.
- Keep outputs, caches, local paths, secrets, and raw data out of git.

See [docs/path_policy.md](docs/path_policy.md) for the detailed path policy and [configs/paths.example.yaml](configs/paths.example.yaml) for a safe local configuration template.

## Local Setup

Create a local paths file from the example when scripts need to locate sibling resources:

```sh
cp configs/paths.example.yaml configs/paths.local.yaml
```

Then edit `configs/paths.local.yaml` for your machine. The local file is ignored by git.

Install the package for local development:

```sh
python -m pip install -e ".[dev]"
```

## CLI

The package installs a `wikicode` command:

```sh
wikicode --help
wikicode doctor
wikicode validate-paths --paths-config configs/paths.local.yaml
wikicode validate-config --config configs/coding.default.yaml
wikicode prepare-units --config configs/coding.default.yaml
wikicode run --config configs/coding.default.yaml --provider mock
wikicode prepare-batch --config configs/coding.default.yaml --task knowledge_staking
wikicode parse-batch-results --batch-dir outputs/batch_runs/RUN_ID --results-jsonl provider_results.jsonl
wikicode validate-run --run-dir outputs/coding_runs/RUN_ID --gold tests/fixtures/synthetic_gold.csv
wikicode stability-report --runs outputs/coding_runs/RUN_A outputs/coding_runs/RUN_B
wikicode build-adjudication-queue --run-dir outputs/coding_runs/RUN_ID
wikicode build-features --run-dir outputs/coding_runs/RUN_ID
```

`wikicode doctor` reports the local offline/no-API mode. `wikicode validate-paths` checks that configured external sibling paths exist when `configs/paths.local.yaml` is present. Missing local path config is allowed so CI and fresh clones do not fail. `wikicode validate-config` checks coding configs for required codebook files, schemas, prompt files when configured, task model profiles, cost controls, write policy, and secret-like keys.
`wikicode prepare-units` writes canonical `coding_units.csv` and `gold_labels_long.csv` outputs under ignored repo-local `data/interim/`. See [docs/ingest.md](docs/ingest.md) for supported local source formats and guardrails.
`wikicode run` currently supports only the deterministic local `mock` provider. It performs no network calls and writes ignored run artifacts under `outputs/coding_runs/`.
`wikicode prepare-batch` writes offline provider JSONL request files plus a manifest and cost estimate without submitting anything. `wikicode parse-batch-results` validates completed provider JSONL and writes the same run tables as the normal runner, routing failures to `parse_failed/` and `adjudication_queue.jsonl`. See [docs/batch_mode.md](docs/batch_mode.md).
`wikicode validate-run`, `wikicode stability-report`, and `wikicode build-adjudication-queue` support offline quality checks and review queues for local run artifacts. WikiTactics-derived labels are bridge/benchmark signals, not final theory ground truth.
`wikicode build-features` creates deterministic utterance- and dispute-level sequence features from a local run directory.
Optional OpenAI-compatible and LiteLLM provider adapters are documented in [docs/providers.md](docs/providers.md). They are disabled by default, require explicit environment flags for live mode, and are not wired into the default mock runner.

A guarded API pilot checklist and preflight script are available for future live testing:

```sh
bash scripts/run_pilot_guarded.sh --i-understand-this-will-use-api-credits
```

The script performs offline batch/cost preflight and required env-var checks, then stops before any real API call. See [docs/api_pilot_checklist.md](docs/api_pilot_checklist.md).

For a one-command local verification pass, run:

```sh
bash scripts/smoke_no_api.sh
```

The smoke workflow rebuilds synthetic fixtures, prepares units, runs mock coding, validates against synthetic gold, builds adjudication and sequence-feature outputs, prepares an offline batch cost estimate, and prints the generated paths. See [docs/no_api_workflow.md](docs/no_api_workflow.md).

For a tiny sanitized real-data smoke pass, configure ignored local paths and run:

```sh
bash scripts/smoke_tiny_real_no_api.sh
```

This reads a tiny sample from sibling data when available, redacts usernames by default, runs the mock/no-API pipeline, and skips cleanly when local sibling paths or supported source files are absent. See [docs/tiny_real_workflow.md](docs/tiny_real_workflow.md).

## Current Stage

Package skeleton stage:

- Establish strict directory guardrails.
- Document the active development repo boundary.
- Keep parent material read-only.
- Prepare for no-API, local-first recoding workflows.
- Provide a minimal Python package, CLI, tests, and CI workflow.
