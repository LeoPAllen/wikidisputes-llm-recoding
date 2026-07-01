from __future__ import annotations

import json

from wikidisputes_coding.models import StructuredCodingResult, parse_structured_result


def parse_provider_response(response_text: str) -> StructuredCodingResult:
    payload = json.loads(response_text)
    if not isinstance(payload, dict):
        raise ValueError("provider response must be a JSON object")
    return parse_structured_result(payload)
