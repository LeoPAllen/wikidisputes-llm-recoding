from __future__ import annotations

import json

import pytest

from wikidisputes_coding.providers.base import ProviderRequest
from wikidisputes_coding.providers.openai_compatible import (
    OpenAICompatibleConfig,
    OpenAICompatibleProvider,
    ProviderConfigurationError,
)


def _request() -> ProviderRequest:
    return ProviderRequest(
        provider="openai_compatible",
        task="knowledge_staking",
        unit_id="unit-1",
        prompt="## Target Utterance\nThe cited source supports the claim.",
        prompt_hash="prompt-hash",
    )


def test_openai_compatible_dry_run_renders_sanitized_request(monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "sk-test-secret")
    provider = OpenAICompatibleProvider(
        OpenAICompatibleConfig(
            model="coding-small",
            dry_run=True,
            model_aliases={"coding-small": "gpt-example"},
        )
    )

    response = provider.complete(_request())
    payload = json.loads(response.response_text)

    assert response.provider == "openai_compatible"
    assert payload["dry_run"] is True
    assert payload["sent"] is False
    assert payload["request"]["model"] == "gpt-example"
    assert payload["request"]["api_key_env"] == "OPENAI_API_KEY"
    assert payload["request"]["api_key_present"] is True
    assert "sk-test-secret" not in response.response_text


def test_openai_compatible_live_mode_requires_enable_flag(monkeypatch):
    monkeypatch.delenv("WIKIDISPUTES_ENABLE_OPENAI_COMPATIBLE", raising=False)
    monkeypatch.setenv("OPENAI_API_KEY", "sk-test-secret")
    provider = OpenAICompatibleProvider(
        OpenAICompatibleConfig(model="gpt-example", dry_run=False)
    )

    with pytest.raises(ProviderConfigurationError, match="disabled"):
        provider.complete(_request())


def test_openai_compatible_live_mode_requires_env_credentials(monkeypatch):
    monkeypatch.setenv("WIKIDISPUTES_ENABLE_OPENAI_COMPATIBLE", "1")
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    provider = OpenAICompatibleProvider(
        OpenAICompatibleConfig(model="gpt-example", dry_run=False)
    )

    with pytest.raises(ProviderConfigurationError, match="OPENAI_API_KEY"):
        provider.complete(_request())


def test_openai_compatible_dry_run_does_not_import_optional_dependency(monkeypatch):
    monkeypatch.setitem(__import__("sys").modules, "openai", None)
    provider = OpenAICompatibleProvider(
        OpenAICompatibleConfig(model="gpt-example", dry_run=True)
    )

    response = provider.complete(_request())

    assert json.loads(response.response_text)["dry_run"] is True
