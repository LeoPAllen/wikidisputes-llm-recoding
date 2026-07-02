# Provider Adapters

The default coding runner remains local-only:

```sh
wikicode run --config configs/coding.default.yaml --provider mock
```

The OpenAI-compatible and LiteLLM adapters are optional building blocks for a later API-enabled workflow. They are disabled unless live mode is explicitly requested in code/config and the required environment flags are present. Tests use dry-run mode only and make no network calls.

## OpenAI-Compatible

`OpenAICompatibleProvider` targets OpenAI chat-completions-compatible endpoints, including future local endpoints such as vLLM or Ollama shims.

Required for live mode:

- `dry_run=false` in the provider configuration.
- `WIKIDISPUTES_ENABLE_OPENAI_COMPATIBLE=1`.
- `OPENAI_API_KEY` set in the environment.

Optional:

- `OPENAI_BASE_URL` for local or self-hosted OpenAI-compatible endpoints.
- Model aliases, so a stable project-facing name can resolve to a concrete provider model.

Dry-run mode renders a sanitized request preview and never imports `openai`, creates a client, or sends a request.

## LiteLLM

`LiteLLMProvider` targets LiteLLM's Python completion interface and can route through LiteLLM model names or aliases.

Required for live mode:

- `dry_run=false` in the provider configuration.
- `WIKIDISPUTES_ENABLE_LITELLM=1`.
- `LITELLM_API_KEY` set in the environment.

Optional:

- `LITELLM_API_BASE` for local proxies or self-hosted compatible endpoints.
- Model aliases for stable project-facing model names.

Dry-run mode renders a sanitized request preview and never imports `litellm` or sends a request.

## Secret Handling

API credentials must come from environment variables. Do not put keys, tokens, authorization headers, or bearer values in tracked configs. Provider request logs include env var names and boolean presence flags, but never the secret values.

## Current Guardrail

These adapters are not wired into the default runner. `configs/coding.default.yaml` and `wikicode run --provider mock` remain deterministic, local, and no-API.

Dry-run provider previews are request-rendering diagnostics only. They are not parsed as coding results by the default runner or batch parser. Any future live path must require an explicit enable env var, credential env var, non-dry-run config, cost cap, cache/raw logging, run manifest, and CLI confirmation.
