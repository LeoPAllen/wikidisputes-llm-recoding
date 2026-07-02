from __future__ import annotations

import json
import hashlib
from pathlib import Path
from typing import Any

from wikidisputes_coding.providers.base import ProviderRequest, ProviderResponse


class ResponseCache:
    def __init__(self, cache_dir: Path) -> None:
        self.cache_dir = cache_dir
        self.cache_dir.mkdir(parents=True, exist_ok=True)

    def get(self, request: ProviderRequest) -> ProviderResponse | None:
        path = self._path(request)
        if not path.exists():
            return None
        payload = json.loads(path.read_text(encoding="utf-8"))
        return ProviderResponse(
            provider=str(payload["provider"]),
            task=str(payload["task"]),
            unit_id=str(payload["unit_id"]),
            prompt_hash=str(payload["prompt_hash"]),
            response_text=str(payload["response_text"]),
            response_hash=str(payload["response_hash"]),
            cache_key=str(payload.get("cache_key") or self.cache_key(request)),
            cached=True,
        )

    def set(self, response: ProviderResponse, request: ProviderRequest | None = None) -> None:
        cache_key = response.cache_key or (self.cache_key(request) if request else "")
        path = self._path_from_key(cache_key or self._legacy_key(response.provider, response.task, response.prompt_hash))
        payload = {
            "provider": response.provider,
            "task": response.task,
            "unit_id": response.unit_id,
            "prompt_hash": response.prompt_hash,
            "response_text": response.response_text,
            "response_hash": response.response_hash,
            "cache_key": cache_key,
        }
        path.write_text(json.dumps(payload, sort_keys=True, indent=2), encoding="utf-8")

    def _path(self, request: ProviderRequest) -> Path:
        return self._path_from_key(self.cache_key(request))

    def cache_key(self, request: ProviderRequest) -> str:
        payload: dict[str, Any] = {
            "unit_id": request.unit_id,
            "task": request.task,
            "input_hash": request.input_hash,
            "context_hash": request.context_hash,
            "prompt_hash": request.prompt_hash,
            "codebook_hash": request.codebook_hash,
            "schema_hash": request.schema_hash,
            "model_profile": request.model_profile,
            "provider": request.provider,
            "model_alias": request.model_alias,
            "temperature": request.temperature,
            "max_output_tokens": request.max_output_tokens,
        }
        return hashlib.sha256(json.dumps(payload, sort_keys=True).encode("utf-8")).hexdigest()

    def _path_from_key(self, cache_key: str) -> Path:
        return self.cache_dir / f"{cache_key}.json"

    def _legacy_key(self, provider: str, task: str, prompt_hash: str) -> str:
        return hashlib.sha256(f"{provider}|{task}|{prompt_hash}".encode("utf-8")).hexdigest()
