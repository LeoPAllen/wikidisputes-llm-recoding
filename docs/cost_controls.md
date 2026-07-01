# Cost Controls

`wikicode estimate-cost` is a dry-run estimator. It performs no API calls, creates no remote clients, and uses local prompt rendering plus approximate token counting.

```sh
wikicode estimate-cost --config configs/coding.default.yaml
```

The estimator reports:

- request count
- approximate input tokens
- approximate output tokens
- per-task and per-model-profile estimates
- full-run estimated EUR cost
- clearly labeled batch-discount estimate
- estimated static-prefix cache savings

Pricing values are estimates. The default config uses `deterministic_local_placeholder`, whose example price is zero. `configs/pricing.example.yaml` shows the expected local pricing file shape for nonzero dry-run scenarios.

## Guardrail

If a config includes:

```yaml
cost_controls:
  max_estimated_cost_eur: 1.00
```

then `wikicode estimate-cost` exits nonzero when the estimate exceeds that value. Use `--override-cost-limit` only to acknowledge the estimate and continue printing the report.

The older `max_estimated_cost_usd` field remains accepted by config validation but is not used for this EUR-specific guardrail.
