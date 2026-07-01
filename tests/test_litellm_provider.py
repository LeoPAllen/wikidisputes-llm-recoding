from __future__ import annotations

import json

import pytest

from wikidisputes_coding.providers.base import ProviderRequest
from wikidisputes_coding.providers.litellm_provider import LiteLLMConfig, LiteLLMProvider
from wikidisputes_coding.providers.openai_compatible import ProviderConfigurationError


def _request() -> ProviderRequest:
    return ProviderRequest(
        provider="litellm",
        task="knowledge_integration",
        unit_id="unit-2",
        prompt="## Target Utterance\nI agree with this wording.",
        prompt_hash="prompt-hash-2",
    )


def test_litellm_dry_run_renders_sanitized_request(monkeypatch):
    monkeypatch.setenv("LITELLM_API_KEY", "litellm-secret")
    monkeypatch.setenv("LITELLM_API_BASE", "http://localhost:4000")
    provider = LiteLLMProvider(
        LiteLLMConfig(
            model="coding-router",
            dry_run=True,
            model_aliases={"coding-router": "openai/gpt-example"},
        )
    )

    response = provider.complete(_request())
    payload = json.loads(response.response_text)

    assert response.provider == "litellm"
    assert payload["dry_run"] is True
    assert payload["sent"] is False
    assert payload["request"]["model"] == "openai/gpt-example"
    assert payload["request"]["api_base_present"] is True
    assert payload["request"]["api_key_present"] is True
    assert "litellm-secret" not in response.response_text


def test_litellm_live_mode_requires_enable_flag(monkeypatch):
    monkeypatch.delenv("WIKIDISPUTES_ENABLE_LITELLM", raising=False)
    monkeypatch.setenv("LITELLM_API_KEY", "litellm-secret")
    provider = LiteLLMProvider(LiteLLMConfig(model="openai/gpt-example", dry_run=False))

    with pytest.raises(ProviderConfigurationError, match="disabled"):
        provider.complete(_request())


def test_litellm_live_mode_requires_env_credentials(monkeypatch):
    monkeypatch.setenv("WIKIDISPUTES_ENABLE_LITELLM", "1")
    monkeypatch.delenv("LITELLM_API_KEY", raising=False)
    provider = LiteLLMProvider(LiteLLMConfig(model="openai/gpt-example", dry_run=False))

    with pytest.raises(ProviderConfigurationError, match="LITELLM_API_KEY"):
        provider.complete(_request())


def test_litellm_dry_run_does_not_import_optional_dependency(monkeypatch):
    monkeypatch.setitem(__import__("sys").modules, "litellm", None)
    provider = LiteLLMProvider(LiteLLMConfig(model="openai/gpt-example", dry_run=True))

    response = provider.complete(_request())

    assert json.loads(response.response_text)["dry_run"] is True
