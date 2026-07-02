# Guarded API Pilot Checklist

This checklist is for a future tiny API pilot. It does not authorize full-scale API coding.

The current guard script performs preflight checks, runs an offline EUR cost estimate, verifies required environment variables, and stops before any real API call.

```sh
bash scripts/run_pilot_guarded.sh --i-understand-this-will-use-api-credits
```

## Required Scope

- Use `configs/coding.pilot.example.yaml` or a local copy with the same guardrails.
- Run one task only unless a later review explicitly expands scope.
- Keep `cost_controls.max_units` tiny. The guard script refuses values above 5.
- Use a tiny real or synthetic sample only.
- Run `wikicode estimate-cost` first. Then run `wikicode prepare-batch` and inspect request JSONL if a pilot is still justified.

## Required Cost Controls

- `cost_controls.max_estimated_cost_eur` must be present. `max_estimated_cost_usd` is deprecated and should not be used for new pilot configs.
- The computed estimate must be less than or equal to the cap.
- The script prints provider, model profile, model, estimate, and cap before any possible live call.
- Pricing in `configs/coding.pilot.example.yaml` and `configs/pricing.example.yaml` is illustrative placeholder material and must be reviewed before a real pilot.

## Required Runtime Guards

- Explicit confirmation flag:
  - `--i-understand-this-will-use-api-credits`
- Provider enable flag:
  - `WIKIDISPUTES_ENABLE_OPENAI_COMPATIBLE=1` for the OpenAI-compatible example.
- Credential env var:
  - `OPENAI_API_KEY`
- No credentials in tracked configs.
- Cache required.
- Raw response logging required.
- Run manifest required.

## Operator Checklist

Before any future live pilot:

- Confirm the branch and diff contain no unrelated changes.
- Confirm the sample has no more than the intended tiny unit count.
- Confirm only one task is enabled.
- Confirm the model profile and provider are correct.
- Confirm the pricing assumptions are current.
- Confirm estimated cost is below the cap.
- Confirm generated request JSONL contains no secrets.
- Confirm output directories are ignored repo-local paths.
- Confirm raw response logging and manifest writing are enabled.

## Current Stop Point

`scripts/run_pilot_guarded.sh` intentionally stops with:

```text
status: stopped_before_real_api_call
```

Live provider execution remains unwired until a later task explicitly authorizes it.
