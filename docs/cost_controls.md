# Cost Controls

Cost controls are part of the research design, not just operations. The no-API workflow estimates request volume before any live pilot is considered.

Use:

```sh
wikicode estimate-cost --config configs/coding.default.yaml
wikicode estimate-cost --config configs/coding.default.yaml --pricing configs/pricing.example.yaml
```

The estimator renders local prompts, approximates input/output token counts, reports per-task/model-profile totals, static-prefix share, hypothetical prompt-cache savings, and a clearly labeled batch-discount scenario. It performs no network calls.

Provider pricing is optional and EUR-first. `cost_controls.max_estimated_cost_eur` is the primary guardrail. `max_estimated_cost_usd` is accepted only as a deprecated compatibility alias and produces a validation warning.

Pricing files use model aliases:

```yaml
models:
  example_remote_small:
    input_per_1m_eur: 0.14
    output_per_1m_eur: 0.56
    batch_discount: 0.5
    cache_discount: 0.75
    estimated_output_tokens_per_request: 220
```

Values in `configs/pricing.example.yaml` are illustrative placeholders, not provider quotes. Estimates remain approximate and must be recorded with the run manifest before pilot or full-corpus work. Use `--override-cost-limit` only when deliberately inspecting a blocked estimate; it does not authorize API use.

Guarded API pilot scripts require a dry-run estimate, a maximum cost cap, cache enabled, raw response logging enabled, a run manifest, environment checks, and the explicit confirmation flag documented in `docs/api_pilot_checklist.md`.
