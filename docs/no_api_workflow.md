# No-API Smoke Workflow

Run the local smoke workflow from the repository root:

```sh
bash scripts/smoke_no_api.sh
```

The script runs one deterministic end-to-end pass with synthetic fixtures only. It does not call APIs, submit batch jobs, poll providers, or write outside this repository.

## Steps

1. Validate `configs/paths.local.yaml` if it exists.
2. Validate `configs/coding.default.yaml`.
3. Rebuild checked-in synthetic fixtures.
4. Prepare canonical units under ignored `data/interim/`.
5. Run mock coding under ignored `outputs/coding_runs/`.
6. Validate predictions against `tests/fixtures/synthetic_gold.csv`.
7. Build an adjudication queue.
8. Build utterance and dispute sequence features.
9. Run `wikicode estimate-cost` for an offline token/cost estimate.
10. Prepare an offline batch request file for `knowledge_staking`.
11. Print all important output paths.

## Prerequisites

The script needs:

- Bash.
- A Python environment that can import this package.
- The `wikicode` command on `PATH`, or `.venv/bin/wikicode`.

If `wikicode` is missing, install the package locally:

```sh
python -m pip install -e ".[dev]"
```

If you use conda, activate the environment first, for example:

```sh
conda activate research_base
bash scripts/smoke_no_api.sh
```

## Outputs

Generated files stay in ignored repo-local directories:

- `data/interim/`
- `outputs/coding_runs/{run_id}/`
- `outputs/batch_runs/{run_id}/`

The smoke script prints the concrete paths for the run manifest, coding tables, validation report, adjudication queue, sequence features, batch request JSONL, and cost estimate.

## Guardrails

- The coding step uses `wikicode run --provider mock`.
- The cost estimate uses `wikicode estimate-cost`, which renders prompts locally and performs no network calls.
- Batch preparation uses `wikicode prepare-batch`, which writes request files only and records `submitted=false`.
- Live provider flags are set to disabled values inside the script.
- API keys and provider credentials are neither required nor read by this workflow.
