# Sequence Features

Sequence features are deterministic downstream features derived from utterance-level coding outputs. They are built from local run artifacts and written back into the ignored run directory.

```sh
wikicode build-features --run-dir outputs/coding_runs/RUN_ID
```

Outputs:

- `utterance_sequence_features.jsonl`
- `dispute_sequence_features.jsonl`

The canonical local table format is JSONL with `.jsonl` filenames. Feature builders may also write CSV mirrors for human inspection. Older `.parquet`-named JSONL runs are read only for backward compatibility.

## Utterance Features

- `prior_staking_count`
- `prior_integration_count`
- `prior_attack_count`
- `is_first_integration_after_staking`
- `distance_since_last_staking`
- `distance_since_last_integration`

Prior counts use only earlier utterances in the same dispute. The current target utterance is not counted as prior context.

## Dispute Features

- `any_staking`
- `any_integration`
- `staking_count`
- `integration_count`
- `controls_count`
- `first_staking_index`
- `first_integration_index`
- `staking_before_integration`
- `integration_after_high_quality_staking`
- `ad_hominem_count`
- `repeated_argument_count`
- `proportion_staking`
- `proportion_integration`

High-quality staking currently means a staking label with a source/evidence/warrant/quality-oriented subdimension. This is a deterministic feature rule, not a new theory label.
