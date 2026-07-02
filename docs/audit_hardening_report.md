# Audit Hardening Report

This pass treated the project as a reproducible measurement-instrument pipeline.

## Fixed

- Canonical run tables now use `.jsonl` filenames, with CSV mirrors for inspection where useful. Older `.parquet`-named JSONL runs remain readable for compatibility.
- Run IDs are unique by default and explicit run IDs refuse to overwrite existing run directories.
- The response cache defaults to `outputs/cache/` and keys include unit, task, input/context, prompt, codebook, schema, model profile, provider/model, temperature, and max output tokens.
- Config parsing uses `yaml.safe_load`; secret-like keys and literal API-key-like values are rejected.
- Runner and batch preparation read context settings from config while preserving no-future-utterances behavior.
- Run rows and manifests preserve codebook, prompt, schema, model, cache, input hash, context hash, response hash, and no-API flags.
- `wikicode codebook-hash` computes the manifest-scoped codebook hash.
- `wikicode estimate-cost` provides offline request/token/cost estimates.
- `codex/24-resolve-cost-and-hardening` supersedes PR #15 by folding its dry-run EUR estimator behavior into this hardened no-API pipeline instead of keeping a duplicate cost module.
- Validation, adjudication, stability, batch parsing, and sequence features use the canonical output format.

## Intentionally Not Implemented

- No live provider execution path was wired into the default runner.
- No API jobs are submitted by batch mode.
- True parquet writing was not added; JSONL remains the no-API-stage table format.
- Full-corpus real-data workflows remain outside this repo and outside git.

## Remaining Follow-Up

- Add provider-specific live execution only after an explicit API task authorizes it.
- Revisit pricing files before any real pilot because provider prices can change.
- Expand human-coded gold labels before using model labels in paper analyses.
