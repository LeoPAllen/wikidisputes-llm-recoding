from __future__ import annotations

import hashlib
import json
import os
from dataclasses import dataclass, field
from typing import Any

from wikidisputes_coding.providers.base import ProviderRequest, ProviderResponse
from wikidisputes_coding.providers.openai_compatible import (
    TRUTHY_ENV_VALUES,
    ProviderConfigurationError,
)


@dataclass(frozen=True)
class LiteLLMConfig:
    model: str
    dry_run: bool = True
    enabled_env: str = "WIKIDISPUTES_ENABLE_LITELLM"
    api_key_env: str = "LITELLM_API_KEY"
    api_base_env: str = "LITELLM_API_BASE"
    model_aliases: dict[str, str] = field(default_factory=dict)
    temperature: float = 0.0


class LiteLLMProvider:
    """Provider adapter for LiteLLM, disabled unless explicitly configured."""

    name = "litellm"

    def __init__(self, config: LiteLLMConfig) -> None:
        self.config = config

    def complete(self, request: ProviderRequest) -> ProviderResponse:
        if self.config.dry_run:
            return self._dry_run_response(request)
        self._require_live_configuration()
        return self._live_response(request)

    def resolve_model(self) -> str:
        return self.config.model_aliases.get(self.config.model, self.config.model)

    def sanitized_request_log(self, request: ProviderRequest) -> dict[str, Any]:
        return {
            "provider": self.name,
            "task": request.task,
            "unit_id": request.unit_id,
            "prompt_hash": request.prompt_hash,
            "model": self.resolve_model(),
            "dry_run": self.config.dry_run,
            "enabled_env": self.config.enabled_env,
            "enabled": _env_truthy(self.config.enabled_env),
            "api_key_env": self.config.api_key_env,
            "api_key_present": bool(os.environ.get(self.config.api_key_env)),
            "api_base_env": self.config.api_base_env,
            "api_base_present": bool(os.environ.get(self.config.api_base_env)),
            "temperature": self.config.temperature,
        }

    def _dry_run_response(self, request: ProviderRequest) -> ProviderResponse:
        payload = {
            "dry_run": True,
            "sent": False,
            "provider": self.name,
            "request": self.sanitized_request_log(request),
        }
        response_text = json.dumps(payload, sort_keys=True, indent=2)
        return ProviderResponse(
            provider=self.name,
            task=request.task,
            unit_id=request.unit_id,
            prompt_hash=request.prompt_hash,
            response_text=response_text,
            response_hash=_sha256(response_text),
            cached=False,
        )

    def _require_live_configuration(self) -> None:
        if not _env_truthy(self.config.enabled_env):
            raise ProviderConfigurationError(
                f"{self.name} is disabled; set {self.config.enabled_env}=1 and disable dry_run explicitly"
            )
        if not os.environ.get(self.config.api_key_env):
            raise ProviderConfigurationError(
                f"{self.name} requires API credentials in env var {self.config.api_key_env}"
            )

    def _live_response(self, request: ProviderRequest) -> ProviderResponse:
        try:
            import litellm
        except ImportError as exc:  # pragma: no cover - dependency is optional
            raise ProviderConfigurationError(
                "litellm package is required for live LiteLLM requests"
            ) from exc

        kwargs: dict[str, Any] = {
            "model": self.resolve_model(),
            "messages": [{"role": "user", "content": request.prompt}],
            "temperature": self.config.temperature,
            "api_key": os.environ[self.config.api_key_env],
        }
        api_base = os.environ.get(self.config.api_base_env)
        if api_base:
            kwargs["api_base"] = api_base
        completion = litellm.completion(**kwargs)
        response_text = completion.choices[0].message.content or ""
        return ProviderResponse(
            provider=self.name,
            task=request.task,
            unit_id=request.unit_id,
            prompt_hash=request.prompt_hash,
            response_text=response_text,
            response_hash=_sha256(response_text),
            cached=False,
        )


def _env_truthy(name: str) -> bool:
    return os.environ.get(name, "").strip().lower() in TRUTHY_ENV_VALUES


def _sha256(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()
