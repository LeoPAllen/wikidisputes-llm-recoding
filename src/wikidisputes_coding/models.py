from __future__ import annotations

import re
from enum import StrEnum
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, ValidationError, model_validator


CODEBOOK_VERSION = "v0.1.0"


class TaskName(StrEnum):
    KNOWLEDGE_STAKING = "knowledge_staking"
    KNOWLEDGE_INTEGRATION = "knowledge_integration"
    DISCOURSE_CONTROLS = "discourse_controls"


class KnowledgeStakingSubdimension(StrEnum):
    STAKING_CLAIM = "staking_claim"
    STAKING_EVIDENCE = "staking_evidence"
    STAKING_WARRANT = "staking_warrant"
    STAKING_CHALLENGE = "staking_challenge"
    STAKING_SPECIFICATION = "staking_specification"
    STAKING_QUALITY = "staking_quality"
    ABSTAIN_UNCLEAR = "abstain_unclear"


class KnowledgeIntegrationSubdimension(StrEnum):
    INTEGRATION_CLARIFICATION = "integration_clarification"
    INTEGRATION_RECONCILIATION = "integration_reconciliation"
    INTEGRATION_SYNTHESIS = "integration_synthesis"
    INTEGRATION_SCOPE = "integration_scope"
    INTEGRATION_COORDINATION = "integration_coordination"
    INTEGRATION_CONCESSION = "integration_concession"
    INTEGRATION_COMPROMISE = "integration_compromise"
    ABSTAIN_UNCLEAR = "abstain_unclear"


class DiscourseControlLabel(StrEnum):
    AD_HOMINEM_AD_ARGUMENT = "ad_hominem_ad_argument"
    NAME_CALLING_PERSONAL_ATTACK = "name_calling_personal_attack"
    REPEATED_ARGUMENT = "repeated_argument"
    PROCESS_COMPLAINT = "process_complaint"
    OFF_TOPIC_DIVERSION = "off_topic_diversion"
    RHETORICAL_QUESTION = "rhetorical_question"
    GENUINE_CLARIFICATION_QUESTION = "genuine_clarification_question"
    POLICY_INVOCATION = "policy_invocation"
    EXIT_BAILING_OUT = "exit_bailing_out"
    ABSTAIN_UNCLEAR = "abstain_unclear"


class DiscourseControlSubdimension(StrEnum):
    INCIVILITY = "incivility"
    ARGUMENT_DYNAMICS = "argument_dynamics"
    PROCESS_DYNAMICS = "process_dynamics"
    SCOPE_DYNAMICS = "scope_dynamics"
    ABSTAIN_UNCLEAR = "abstain_unclear"


class StructuredLabel(BaseModel):
    model_config = ConfigDict(extra="forbid", use_enum_values=True)

    label_id: str = Field(min_length=1)
    label_name: str = Field(min_length=1)
    value: bool
    subdimension: str = Field(min_length=1)
    evidence_span: str = Field(default="", max_length=240)
    confidence: float = Field(ge=0, le=1)


class StructuredCodingResult(BaseModel):
    model_config = ConfigDict(extra="forbid", use_enum_values=True)

    unit_id: str = Field(min_length=1)
    task: TaskName
    codebook_version: Literal["v0.1.0"] = CODEBOOK_VERSION
    primary_label_present: bool
    labels: list[StructuredLabel] = Field(default_factory=list)
    confidence: float = Field(ge=0, le=1)
    evidence_spans: list[str] = Field(default_factory=list, max_length=8)
    short_rationale: str = Field(max_length=500)
    unclear: bool
    parse_warnings: list[str] = Field(default_factory=list)

    @model_validator(mode="after")
    def validate_result_consistency(self) -> StructuredCodingResult:
        for span in self.evidence_spans:
            _validate_short_evidence_span(span)
        for label in self.labels:
            if label.evidence_span:
                _validate_short_evidence_span(label.evidence_span)
        _validate_short_rationale(self.short_rationale)
        if self.primary_label_present and not self.labels:
            raise ValueError("primary_label_present requires at least one label")
        if self.unclear and self.primary_label_present:
            raise ValueError("unclear results cannot also mark primary_label_present")
        return self


class KnowledgeStakingLabel(StructuredLabel):
    label_name: Literal["staking", "abstain_unclear"]
    subdimension: KnowledgeStakingSubdimension


class KnowledgeStakingResult(StructuredCodingResult):
    task: Literal[TaskName.KNOWLEDGE_STAKING] = TaskName.KNOWLEDGE_STAKING
    labels: list[KnowledgeStakingLabel] = Field(default_factory=list)


class KnowledgeIntegrationLabel(StructuredLabel):
    label_name: Literal["integration", "abstain_unclear"]
    subdimension: KnowledgeIntegrationSubdimension


class KnowledgeIntegrationResult(StructuredCodingResult):
    task: Literal[TaskName.KNOWLEDGE_INTEGRATION] = TaskName.KNOWLEDGE_INTEGRATION
    labels: list[KnowledgeIntegrationLabel] = Field(default_factory=list)


class DiscourseControlResultLabel(StructuredLabel):
    label_name: DiscourseControlLabel
    subdimension: DiscourseControlSubdimension


class DiscourseControlsResult(StructuredCodingResult):
    task: Literal[TaskName.DISCOURSE_CONTROLS] = TaskName.DISCOURSE_CONTROLS
    labels: list[DiscourseControlResultLabel] = Field(default_factory=list)


def parse_structured_result(payload: dict[str, object]) -> StructuredCodingResult:
    task = payload.get("task")
    if task == TaskName.KNOWLEDGE_STAKING:
        return KnowledgeStakingResult.model_validate(payload)
    if task == TaskName.KNOWLEDGE_INTEGRATION:
        return KnowledgeIntegrationResult.model_validate(payload)
    if task == TaskName.DISCOURSE_CONTROLS:
        return DiscourseControlsResult.model_validate(payload)
    raise ValidationError.from_exception_data(
        "StructuredCodingResult",
        [
            {
                "type": "literal_error",
                "loc": ("task",),
                "msg": "Unsupported task",
                "input": task,
                "ctx": {
                    "expected": "'knowledge_staking', 'knowledge_integration', or 'discourse_controls'"
                },
            }
        ],
    )


def _validate_short_evidence_span(span: str) -> None:
    if len(span) > 240:
        raise ValueError("evidence spans must be short exact excerpts")
    if "\n\n" in span:
        raise ValueError("evidence spans must be short excerpts, not full comments")


def _validate_short_rationale(rationale: str) -> None:
    sentences = [part for part in re.split(r"[.!?]+", rationale.strip()) if part.strip()]
    if len(sentences) > 2:
        raise ValueError("short_rationale must be one or two sentences maximum")
    banned = {"chain of thought", "hidden reasoning", "step-by-step reasoning"}
    if any(term in rationale.lower() for term in banned):
        raise ValueError("short_rationale must not request or include chain-of-thought")
