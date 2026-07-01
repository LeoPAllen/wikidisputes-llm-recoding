# Safe Ingest

The ingest layer converts known local WikiDisputes and WikiTactics source formats into the canonical `coding_units` table, with optional WikiTactics bridge labels in `gold_labels_long`.

It is read-only with respect to sibling source data. Source files may live in `../data` or be passed explicitly in a local config, but derived outputs are written only under repo-local `data/interim/` or `data/processed/`.

## Supported Inputs

- `escalated.json`
- `not_escalated.json`
- `escalated_conversations_df.csv`
- `non_escalated_conversations_df.csv`
- `wikitactics.json`
- `wikitactics_df_full_clean.csv`
- `process_wikitactics_df.csv`

The ingesters infer the source family from filenames and preserve:

- `source_dataset`
- `source_file`
- per-dispute utterance order
- escalation labels when present or inferable from filename
- self-resolution/resolution markers when present
- deterministic `unit_id` values when the source lacks one
- `source_row_hash` without storing raw source records

WikiTactics columns are emitted as `wikitactics_bridge` labels only. They are benchmark/bridge labels, not final project theory labels.

## CLI

For the committed default config, the command copies the configured synthetic fixture units into an ignored interim output:

```sh
wikicode prepare-units --config configs/coding.default.yaml
```

Output files:

- `data/interim/coding_units.csv`
- `data/interim/gold_labels_long.csv`

To ingest explicit local sources, add an `ingest` block to a local coding config:

```yaml
ingest:
  source_paths:
    - ../data/escalated_conversations_df.csv
    - ../data/wikitactics_df_full_clean.csv
  output_dir: data/interim/my_local_run
```

The command rejects output directories outside `data/interim` and `data/processed`.
