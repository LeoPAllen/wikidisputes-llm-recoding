# Tiny-Real No-API Workflow

Run the tiny-real smoke workflow from the repository root:

```sh
bash scripts/smoke_tiny_real_no_api.sh
```

This workflow reads a very small sample from configured sibling data, writes sanitized fixtures inside this repository, and runs the local mock coding pipeline. It performs no API calls and does not write to sibling directories.

## Prerequisites

- `configs/paths.local.yaml` must exist and point to local sibling source directories.
- The configured data directory must contain at least one supported source file:
  - `escalated_conversations_df.csv`
  - `non_escalated_conversations_df.csv`
  - `wikitactics_df_full_clean.csv`
  - `process_wikitactics_df.csv`
- `wikicode` must be on `PATH`, or `.venv/bin/wikicode` must exist.

If `configs/paths.local.yaml` or supported sibling data are absent, the script prints a clear `status: skipped` message and exits without creating tiny-real outputs.

## Steps

1. Validate local paths.
2. Build tiny real fixtures from `../data` or the configured data directory.
3. Validate `configs/coding.tiny_real.example.yaml`.
4. Prepare coding units.
5. Run mock coding.
6. Build a WikiTactics bridge validation report if bridge labels exist.
7. Build an adjudication queue.
8. Build sequence features.
9. Run `wikicode estimate-cost` for a hypothetical API pilot estimate.
10. Prepare an offline batch request file for `knowledge_staking` without submitting anything.
11. Print all important output paths.

## Redaction And Size Controls

Usernames are redacted by default with stable pseudonyms. Override this only for local debugging:

```sh
REDACT_USERNAMES=0 bash scripts/smoke_tiny_real_no_api.sh
```

The default sample is tiny: at most 3 disputes and 15 utterances. You can reduce or increase the local smoke sample with environment variables:

```sh
MAX_DISPUTES=2 MAX_UTTERANCES=8 bash scripts/smoke_tiny_real_no_api.sh
```

Generated fixture text is truncated by the fixture builder, and outputs are written only inside this repository:

- `tests/fixtures/tiny_real_units.csv`
- `tests/fixtures/tiny_real_gold_bridge.csv`
- `data/interim/`
- `outputs/coding_runs/{run_id}/`
- `outputs/batch_runs/{run_id}/`

## Guardrails

- Sibling source files are read-only.
- The coding step uses `wikicode run --provider mock`.
- The cost estimate uses `wikicode estimate-cost`, which renders prompts locally and performs no network calls.
- Batch preparation uses `wikicode prepare-batch`, which records `submitted=false`.
- Live provider flags are set to disabled values inside the script.
- API keys and provider credentials are neither required nor read by this workflow.
