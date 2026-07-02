from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol


@dataclass(frozen=True)
class ProviderRequest:
    provider: str
    task: str
    unit_id: str
    prompt: str
    prompt_hash: str
    input_hash: str = ""
    context_hash: str = ""
    codebook_hash: str = ""
    schema_hash: str = ""
    model_profile: str = ""
    model_alias: str = ""
    temperature: float = 0.0
    max_output_tokens: int = 0


@dataclass(frozen=True)
class ProviderResponse:
    provider: str
    task: str
    unit_id: str
    prompt_hash: str
    response_text: str
    response_hash: str
    cache_key: str = ""
    cached: bool = False


class Provider(Protocol):
    name: str

    def complete(self, request: ProviderRequest) -> ProviderResponse:
        ...
