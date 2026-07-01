from __future__ import annotations

import hashlib
import json
import os
from dataclasses import dataclass, field
from typing import Any

from wikidisputes_coding.providers.base import ProviderRequest, ProviderResponse


TRUTHY_ENV_VALUES = {"1", "true", "yes", "on"}


class ProviderConfigurationError(RuntimeError):
    """Raised when an optional provider is not explicitly configured."""


@dataclass(frozen=True)
class OpenAICompatibleConfig:
    model: str
    dry_run: bool = True
    enabled_env: str = "WIKIDISPUTES_ENABLE_OPENAI_COMPATIBLE"
    api_key_env: str = "OPENAI_API_KEY"
    base_url_env: str = "OPENAI_BASE_URL"
    model_aliases: dict[str, str] = field(default_factory=dict)
    temperature: float = 0.0


class OpenAICompatibleProvider:
    """Provider for OpenAI-compatible chat-completions endpoints.

    The provider is intentionally inert unless dry_run is disabled and the
    explicit enable flag plus credential env var are both present.
    """

    name = "openai_compatible"

    def __init__(self, config: OpenAICompatibleConfig) -> None:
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
            "base_url_env": self.config.base_url_env,
            "base_url_present": bool(os.environ.get(self.config.base_url_env)),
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
            from openai import OpenAI
        except ImportError as exc:  # pragma: no cover - dependency is optional
            raise ProviderConfigurationError(
                "openai package is required for live OpenAI-compatible requests"
            ) from exc

        client_kwargs: dict[str, Any] = {"api_key": os.environ[self.config.api_key_env]}
        base_url = os.environ.get(self.config.base_url_env)
        if base_url:
            client_kwargs["base_url"] = base_url
        client = OpenAI(**client_kwargs)
        completion = client.chat.completions.create(
            model=self.resolve_model(),
            messages=[{"role": "user", "content": request.prompt}],
            temperature=self.config.temperature,
            response_format={"type": "json_object"},
        )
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
