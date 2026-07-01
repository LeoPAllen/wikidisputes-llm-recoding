from __future__ import annotations

import json
from pathlib import Path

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
            cached=True,
        )

    def set(self, response: ProviderResponse) -> None:
        path = self._path_from_parts(response.provider, response.task, response.prompt_hash)
        payload = {
            "provider": response.provider,
            "task": response.task,
            "unit_id": response.unit_id,
            "prompt_hash": response.prompt_hash,
            "response_text": response.response_text,
            "response_hash": response.response_hash,
        }
        path.write_text(json.dumps(payload, sort_keys=True, indent=2), encoding="utf-8")

    def _path(self, request: ProviderRequest) -> Path:
        return self._path_from_parts(request.provider, request.task, request.prompt_hash)

    def _path_from_parts(self, provider: str, task: str, prompt_hash: str) -> Path:
        return self.cache_dir / f"{provider}_{task}_{prompt_hash}.json"
