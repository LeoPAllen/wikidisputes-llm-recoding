# Release Checklist

Use this checklist before changing measurement definitions, running costly workflows, or using labels in paper analyses.

## Before Changing Codebook

- Confirm the change is necessary for construct meaning, edge-case handling, or coder consistency.
- Decide whether the change is patch, minor, or major under [codebook_versioning.md](codebook_versioning.md).
- Do not rewrite old versions except for recorded patch-level corrections.
- Update codebook files, examples, schemas, prompts, and tests together when the output contract changes.
- Recompute and record the codebook hash.
- Run `wikicode validate-config --config CONFIG` with `codebook.strict_hash_check: true` before using changed codebooks in a run.
- Confirm downstream outputs preserve `codebook_version` and codebook hash.
- Run prompt/schema/model tests affected by the change.
- Update docs and `PROJECT_HISTORY.md`.

## Before Running API Pilot

- Confirm no-API smoke workflow passes.
- Run `wikicode readiness-report --config configs/coding.default.yaml` and review remaining manual requirements.
- Confirm tiny-real smoke workflow passes or skips with a clear local-path message.
- Use a tiny sample and one task unless explicitly reviewed.
- Run `wikicode estimate-cost` first, then `wikicode prepare-batch` and inspect request JSONL.
- Confirm the cost estimate is below `cost_controls.max_estimated_cost_eur`.
- Confirm provider, model profile, model alias, pricing assumptions, and max output tokens.
- Confirm required env vars are set locally and no secrets are in tracked files.
- Confirm cache, raw response logging, and run manifest are enabled.
- Run `scripts/run_pilot_guarded.sh` and verify it stops before real API execution until live mode is explicitly authorized.

## Before Full-Corpus Run

- Do not start from a notebook or ad hoc command. Use reviewed scripts/configs.
- Confirm codebook, schema, prompt, model profile, and cost controls are frozen for the run.
- Confirm full-corpus source paths are read-only and outputs are ignored repo-local paths.
- Confirm raw full-corpus data will not be copied into git.
- Run a tiny-real smoke workflow immediately before scaling up.
- Confirm batch files, manifests, request tables, response tables, raw-response paths, parse-failure routing, and adjudication queue paths.
- Confirm canonical outputs use `.jsonl` filenames, with CSV mirrors only for inspection.
- Confirm retry limits and cache behavior.
- Confirm budget/cost cap and operator approval.
- Plan validation, stability, adjudication, and rerun strategy before launch.

## Before Using Labels In Paper Analyses

- Confirm labels were produced under the intended codebook version and hash.
- Confirm prompt version/hash, schema version/hash, model profile, provider, and run manifest are preserved.
- Confirm parse failures and adjudication queue items were reviewed or explicitly filtered.
- Confirm validation used human-coded project theory labels, not only WikiTactics bridge labels.
- Report prompt/model sensitivity or explain why only one measurement condition was used.
- Check sequence estimates for robustness to annotation choices, confidence thresholds, and adjudication status.
- Preserve analysis inputs as reproducible run artifact references rather than undocumented local files.
- Document any exclusions, recodes, or label merges.
