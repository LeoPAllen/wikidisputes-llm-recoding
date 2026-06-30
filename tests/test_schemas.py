from __future__ import annotations

import json
from pathlib import Path

import pytest
from pydantic import ValidationError

from wikidisputes_coding.models import (
    CODEBOOK_VERSION,
    DiscourseControlsResult,
    KnowledgeIntegrationResult,
    KnowledgeStakingResult,
    parse_structured_result,
)


REPO_ROOT = Path(__file__).resolve().parents[1]
SCHEMA_DIR = REPO_ROOT / "schemas/v0.1.0"


def load_schema(name: str) -> dict[str, object]:
    return json.loads((SCHEMA_DIR / name).read_text(encoding="utf-8"))


def test_schema_files_define_required_response_shape():
    for name, task in [
        ("knowledge_staking.schema.json", "knowledge_staking"),
        ("knowledge_integration.schema.json", "knowledge_integration"),
        ("discourse_controls.schema.json", "discourse_controls"),
    ]:
        schema = load_schema(name)
        assert schema["properties"]["task"]["const"] == task
        assert schema["properties"]["codebook_version"]["const"] == CODEBOOK_VERSION
        assert schema["additionalProperties"] is False
        for field in [
            "unit_id",
            "task",
            "codebook_version",
            "primary_label_present",
            "labels",
            "confidence",
            "evidence_spans",
            "short_rationale",
            "unclear",
            "parse_warnings",
        ]:
            assert field in schema["required"]
            assert field in schema["properties"]


def test_label_schema_shape_is_consistent():
    schema = load_schema("knowledge_staking.schema.json")
    label_schema = schema["$defs"]["label"]
    assert label_schema["additionalProperties"] is False
    assert label_schema["required"] == [
        "label_id",
        "label_name",
        "value",
        "subdimension",
        "evidence_span",
        "confidence",
    ]


def test_schemas_do_not_request_chain_of_thought():
    text = "\n".join(
        path.read_text(encoding="utf-8") for path in sorted(SCHEMA_DIR.glob("*.json"))
    ).lower()
    assert "chain-of-thought" in text
    assert "chain of thought" not in text
    assert "step-by-step" not in text


def test_knowledge_staking_model_accepts_valid_payload():
    result = KnowledgeStakingResult.model_validate(
        {
            "unit_id": "syn_d1_u001",
            "task": "knowledge_staking",
            "codebook_version": "v0.1.0",
            "primary_label_present": True,
            "labels": [
                {
                    "label_id": "ks_1",
                    "label_name": "staking",
                    "value": True,
                    "subdimension": "staking_evidence",
                    "evidence_span": "the source says",
                    "confidence": 0.82,
                }
            ],
            "confidence": 0.82,
            "evidence_spans": ["the source says"],
            "short_rationale": "The utterance cites evidence for a knowledge position.",
            "unclear": False,
            "parse_warnings": [],
        }
    )

    assert result.task == "knowledge_staking"
    assert result.labels[0].subdimension == "staking_evidence"


def test_knowledge_integration_model_accepts_valid_payload():
    result = parse_structured_result(
        {
            "unit_id": "syn_d2_u003",
            "task": "knowledge_integration",
            "codebook_version": "v0.1.0",
            "primary_label_present": True,
            "labels": [
                {
                    "label_id": "ki_1",
                    "label_name": "integration",
                    "value": True,
                    "subdimension": "integration_compromise",
                    "evidence_span": "I can support a compromise",
                    "confidence": 0.9,
                }
            ],
            "confidence": 0.9,
            "evidence_spans": ["I can support a compromise"],
            "short_rationale": "The utterance proposes a compromise path forward.",
            "unclear": False,
            "parse_warnings": [],
        }
    )

    assert isinstance(result, KnowledgeIntegrationResult)


def test_discourse_controls_model_accepts_multiple_controls():
    result = DiscourseControlsResult.model_validate(
        {
            "unit_id": "syn_d2_u001",
            "task": "discourse_controls",
            "codebook_version": "v0.1.0",
            "primary_label_present": True,
            "labels": [
                {
                    "label_id": "ctrl_1",
                    "label_name": "ad_hominem_ad_argument",
                    "value": True,
                    "subdimension": "incivility",
                    "evidence_span": "Only an amateur",
                    "confidence": 0.76,
                },
                {
                    "label_id": "ctrl_2",
                    "label_name": "policy_invocation",
                    "value": True,
                    "subdimension": "process_dynamics",
                    "evidence_span": "reliable secondary source",
                    "confidence": 0.71,
                },
            ],
            "confidence": 0.74,
            "evidence_spans": ["Only an amateur", "reliable secondary source"],
            "short_rationale": "The utterance includes a personal attack and invokes a sourcing standard.",
            "unclear": False,
            "parse_warnings": [],
        }
    )

    assert len(result.labels) == 2


def test_models_reject_long_rationale_and_long_evidence():
    payload = {
        "unit_id": "u1",
        "task": "knowledge_staking",
        "codebook_version": "v0.1.0",
        "primary_label_present": True,
        "labels": [
            {
                "label_id": "ks_1",
                "label_name": "staking",
                "value": True,
                "subdimension": "staking_claim",
                "evidence_span": "x" * 241,
                "confidence": 0.8,
            }
        ],
        "confidence": 0.8,
        "evidence_spans": ["x" * 241],
        "short_rationale": "One. Two. Three.",
        "unclear": False,
        "parse_warnings": [],
    }

    with pytest.raises(ValidationError):
        KnowledgeStakingResult.model_validate(payload)


def test_models_reject_unclear_with_primary_label():
    with pytest.raises(ValidationError):
        KnowledgeStakingResult.model_validate(
            {
                "unit_id": "u1",
                "task": "knowledge_staking",
                "codebook_version": "v0.1.0",
                "primary_label_present": True,
                "labels": [],
                "confidence": 0.4,
                "evidence_spans": [],
                "short_rationale": "The target utterance is too fragmentary.",
                "unclear": True,
                "parse_warnings": [],
            }
        )
