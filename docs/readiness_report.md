# Readiness Report

The readiness report is a machine-readable no-API status summary for advisor-facing review and pre-pilot checks.

```sh
wikicode readiness-report --config configs/coding.default.yaml
```

By default it writes:

```text
outputs/readiness/readiness_report.json
```

The JSON report includes:

- `config_valid`
- `codebook_hash_status`
- `no_api_smoke_available`
- `provider_live_execution_enabled`
- `batch_submission_enabled`
- `cost_estimator_available`
- `validation_available`
- `adjudication_available`
- `sequence_features_available`
- `remaining_manual_requirements`

`provider_live_execution_enabled` and `batch_submission_enabled` are intentionally `false`. The report is a readiness summary, not authorization for live API use or full-corpus production recoding.
