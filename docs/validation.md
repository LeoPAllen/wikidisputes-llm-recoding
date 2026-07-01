# Validation

Validation compares a run directory's `coding_results_long.parquet` artifact against a long-format gold label CSV.

The current runner writes deterministic JSONL fallback tables using the requested `.parquet` filenames until a parquet dependency is explicitly added. Validation reads those local artifacts directly.

```sh
wikicode validate-run --run-dir outputs/coding_runs/RUN_ID --gold tests/fixtures/synthetic_gold.csv
```

Metrics are computed as many-to-many binary label presence:

- per-task metrics
- per-task/per-label metrics
- precision
- recall
- F1
- accuracy when the binary universe is defined
- Cohen's kappa when the binary universe is defined

The gold universe is the union of units appearing in predictions and gold labels. The historical synthetic fixture uses `control`; validation normalizes this to `discourse_controls` for comparison with current task names.

WikiTactics labels are bridge/benchmark signals, not final theory ground truth. They can be useful for sanity checks and benchmark comparisons, but final validation for theory labels should use project recoding gold labels.
