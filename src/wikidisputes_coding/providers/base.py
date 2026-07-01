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


@dataclass(frozen=True)
class ProviderResponse:
    provider: str
    task: str
    unit_id: str
    prompt_hash: str
    response_text: str
    response_hash: str
    cached: bool = False


class Provider(Protocol):
    name: str

    def complete(self, request: ProviderRequest) -> ProviderResponse:
        ...
