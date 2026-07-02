from __future__ import annotations

import hashlib
import json
import re

from wikidisputes_coding.models import CODEBOOK_VERSION
from wikidisputes_coding.providers.base import ProviderRequest, ProviderResponse


class MockProvider:
    name = "mock"

    def complete(self, request: ProviderRequest) -> ProviderResponse:
        target_text = _target_text(request.prompt)
        payload = _mock_payload(request.task, request.unit_id, target_text)
        response_text = json.dumps(payload, sort_keys=True, indent=2)
        return ProviderResponse(
            provider=self.name,
            task=request.task,
            unit_id=request.unit_id,
            prompt_hash=request.prompt_hash,
            response_text=response_text,
            response_hash=_sha256(response_text),
            cache_key="",
            cached=False,
        )


def _mock_payload(task: str, unit_id: str, target_text: str) -> dict[str, object]:
    lower = target_text.lower()
    label_name, subdimension, present = _label_for_task(task, lower)
    evidence_span = _evidence_span(target_text)
    labels = []
    if present:
        labels.append(
            {
                "label_id": f"{unit_id}:{task}:mock:{label_name}",
                "label_name": label_name,
                "value": True,
                "subdimension": subdimension,
                "evidence_span": evidence_span,
                "confidence": 0.72,
            }
        )
    return {
        "unit_id": unit_id,
        "task": task,
        "codebook_version": CODEBOOK_VERSION,
        "primary_label_present": present,
        "labels": labels,
        "confidence": 0.72 if present else 0.42,
        "evidence_spans": [evidence_span] if present and evidence_span else [],
        "short_rationale": _rationale(task, present),
        "unclear": False,
        "parse_warnings": [],
    }


def _label_for_task(task: str, text: str) -> tuple[str, str, bool]:
    if task == "knowledge_staking":
        present = any(
            token in text
            for token in ["source", "citation", "cited", "claim", "evidence", "policy"]
        )
        return "staking", "staking_evidence" if present else "staking_claim", present
    if task == "knowledge_integration":
        present = any(
            token in text
            for token in ["agree", "compromise", "wording", "align", "updated", "support"]
        )
        return "integration", "integration_compromise" if present else "integration_clarification", present
    if task == "discourse_controls":
        if any(token in text for token in ["amateur", "ridiculous", "biased"]):
            return "ad_hominem_ad_argument", "incivility", True
        if "already said" in text or "same point" in text:
            return "repeated_argument", "argument_dynamics", True
        if "?" in text:
            return "genuine_clarification_question", "argument_dynamics", True
        return "process_complaint", "process_dynamics", False
    raise ValueError(f"unsupported mock task: {task}")


def _target_text(prompt: str) -> str:
    match = re.search(r"## Target Utterance\s*(.*)\Z", prompt, flags=re.DOTALL)
    if not match:
        return ""
    lines = [line for line in match.group(1).strip().splitlines() if line.strip()]
    if not lines:
        return ""
    if lines[0].startswith("[TARGET"):
        return " ".join(lines[1:]).strip()
    return " ".join(lines).strip()


def _evidence_span(text: str) -> str:
    compact = " ".join(text.split())
    if len(compact) <= 160:
        return compact
    return compact[:157].rstrip() + "..."


def _rationale(task: str, present: bool) -> str:
    if present:
        return f"Mock provider found deterministic lexical evidence for {task}."
    return f"Mock provider found no deterministic lexical evidence for {task}."


def _sha256(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()
