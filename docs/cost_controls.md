# Cost Controls

Cost controls are part of the research design, not just operations. The no-API workflow estimates request volume before any live pilot is considered.

Use:

```sh
wikicode estimate-cost --config configs/coding.default.yaml
```

The estimator renders local prompts, approximates input/output token counts, reports per-task/model-profile totals, static-prefix share, hypothetical prompt-cache savings, and a clearly labeled batch-discount scenario. It performs no network calls.

Provider pricing is optional. Add example pricing fields to a model profile only when they are known and current:

```yaml
input_cost_per_1m_tokens_usd: 1.25
output_cost_per_1m_tokens_usd: 10.00
```

See `configs/pricing.example.yaml` for the optional structure. Estimates remain approximate and must be recorded with the run manifest before pilot or full-corpus work.

Guarded API pilot scripts require a dry-run estimate, a maximum cost cap, cache enabled, raw response logging enabled, a run manifest, environment checks, and the explicit confirmation flag documented in `docs/api_pilot_checklist.md`.
