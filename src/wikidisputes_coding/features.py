from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from wikidisputes_coding.tables import (
    CODING_RESULTS_JSONL,
    DISPUTE_FEATURES_JSONL,
    LLM_REQUESTS_JSONL,
    UTTERANCE_FEATURES_JSONL,
    read_jsonl_table,
    write_csv_mirror,
    write_jsonl_table,
)


STAKING_TASK = "knowledge_staking"
INTEGRATION_TASK = "knowledge_integration"
CONTROLS_TASK = "discourse_controls"
ATTACK_LABELS = {"ad_hominem_ad_argument", "name_calling_personal_attack", "ad_hominem"}
REPEATED_LABELS = {"repeated_argument"}
HIGH_QUALITY_STAKING_SUBDIMENSIONS = {
    "staking_evidence",
    "staking_warrant",
    "staking_quality",
    "evidence_reference",
    "source_quality",
    "citation_retained",
}


@dataclass(frozen=True)
class FeatureArtifacts:
    run_dir: Path
    utterance_features_path: Path
    dispute_features_path: Path
    utterance_count: int
    dispute_count: int


def build_sequence_features(run_dir: Path) -> FeatureArtifacts:
    requests = read_jsonl_table(run_dir / LLM_REQUESTS_JSONL)
    results = read_jsonl_table(run_dir / CODING_RESULTS_JSONL)
    unit_meta = _unit_metadata(requests)
    labels = _label_index(results)

    utterance_rows: list[dict[str, Any]] = []
    dispute_rows: list[dict[str, Any]] = []
    for dispute_id, units in _units_by_dispute(unit_meta).items():
        units.sort(key=lambda row: (row["utterance_index"], row["unit_id"]))
        utterance_rows.extend(_utterance_features(units, labels))
        dispute_rows.append(_dispute_features(dispute_id, units, labels))

    utterance_path = run_dir / UTTERANCE_FEATURES_JSONL
    dispute_path = run_dir / DISPUTE_FEATURES_JSONL
    write_jsonl_table(utterance_path, utterance_rows)
    write_jsonl_table(dispute_path, dispute_rows)
    write_csv_mirror(utterance_path, utterance_rows)
    write_csv_mirror(dispute_path, dispute_rows)
    return FeatureArtifacts(
        run_dir=run_dir,
        utterance_features_path=utterance_path,
        dispute_features_path=dispute_path,
        utterance_count=len(utterance_rows),
        dispute_count=len(dispute_rows),
    )


def _utterance_features(
    units: list[dict[str, Any]],
    labels: dict[str, dict[str, Any]],
) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    prior_staking = 0
    prior_integration = 0
    prior_attack = 0
    last_staking_index: int | None = None
    last_integration_index: int | None = None

    for position, unit in enumerate(units):
        unit_id = unit["unit_id"]
        unit_labels = labels.get(unit_id, {})
        has_staking = bool(unit_labels.get("staking"))
        has_integration = bool(unit_labels.get("integration"))
        has_attack = bool(unit_labels.get("attack"))
        rows.append(
            {
                "unit_id": unit_id,
                "dispute_id": unit["dispute_id"],
                "utterance_index": unit["utterance_index"],
                "prior_staking_count": prior_staking,
                "prior_integration_count": prior_integration,
                "prior_attack_count": prior_attack,
                "is_first_integration_after_staking": bool(
                    has_integration and prior_staking > 0 and prior_integration == 0
                ),
                "distance_since_last_staking": None
                if last_staking_index is None
                else position - last_staking_index,
                "distance_since_last_integration": None
                if last_integration_index is None
                else position - last_integration_index,
            }
        )
        if has_staking:
            prior_staking += 1
            last_staking_index = position
        if has_integration:
            prior_integration += 1
            last_integration_index = position
        if has_attack:
            prior_attack += 1
    return rows


def _dispute_features(
    dispute_id: str,
    units: list[dict[str, Any]],
    labels: dict[str, dict[str, Any]],
) -> dict[str, Any]:
    staking_positions = [
        position for position, unit in enumerate(units) if labels.get(unit["unit_id"], {}).get("staking")
    ]
    integration_positions = [
        position
        for position, unit in enumerate(units)
        if labels.get(unit["unit_id"], {}).get("integration")
    ]
    controls_positions = [
        position for position, unit in enumerate(units) if labels.get(unit["unit_id"], {}).get("control")
    ]
    high_quality_staking_positions = [
        position
        for position, unit in enumerate(units)
        if labels.get(unit["unit_id"], {}).get("high_quality_staking")
    ]
    ad_hominem_count = sum(
        1 for unit in units if labels.get(unit["unit_id"], {}).get("ad_hominem")
    )
    repeated_argument_count = sum(
        1 for unit in units if labels.get(unit["unit_id"], {}).get("repeated_argument")
    )
    unit_count = len(units)
    first_staking = staking_positions[0] if staking_positions else None
    first_integration = integration_positions[0] if integration_positions else None
    return {
        "dispute_id": dispute_id,
        "unit_count": unit_count,
        "any_staking": bool(staking_positions),
        "any_integration": bool(integration_positions),
        "staking_count": len(staking_positions),
        "integration_count": len(integration_positions),
        "controls_count": len(controls_positions),
        "first_staking_index": first_staking,
        "first_integration_index": first_integration,
        "staking_before_integration": bool(
            first_staking is not None and first_integration is not None and first_staking < first_integration
        ),
        "integration_after_high_quality_staking": any(
            any(staking_position < integration_position for staking_position in high_quality_staking_positions)
            for integration_position in integration_positions
        ),
        "ad_hominem_count": ad_hominem_count,
        "repeated_argument_count": repeated_argument_count,
        "proportion_staking": len(staking_positions) / unit_count if unit_count else 0,
        "proportion_integration": len(integration_positions) / unit_count if unit_count else 0,
    }


def _unit_metadata(requests: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    metadata: dict[str, dict[str, Any]] = {}
    for row in requests:
        unit_id = str(row.get("unit_id", ""))
        if not unit_id or unit_id in metadata:
            continue
        metadata[unit_id] = {
            "unit_id": unit_id,
            "dispute_id": str(row.get("dispute_id", "")) or "unknown_dispute",
            "utterance_index": _parse_index(row.get("utterance_index"), unit_id),
        }
    return metadata


def _units_by_dispute(metadata: dict[str, dict[str, Any]]) -> dict[str, list[dict[str, Any]]]:
    by_dispute: dict[str, list[dict[str, Any]]] = {}
    for unit in metadata.values():
        by_dispute.setdefault(unit["dispute_id"], []).append(unit)
    return by_dispute


def _label_index(rows: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    labels: dict[str, dict[str, Any]] = {}
    for row in rows:
        if row.get("value") is not True:
            continue
        unit_id = str(row.get("unit_id", ""))
        task = str(row.get("task", ""))
        label = str(row.get("label", ""))
        subdimension = str(row.get("subdimension", ""))
        unit_labels = labels.setdefault(unit_id, {})
        if task == STAKING_TASK and label == "staking":
            unit_labels["staking"] = True
            if subdimension in HIGH_QUALITY_STAKING_SUBDIMENSIONS:
                unit_labels["high_quality_staking"] = True
        if task == INTEGRATION_TASK and label == "integration":
            unit_labels["integration"] = True
        if task == CONTROLS_TASK and label:
            unit_labels["control"] = True
        if label in ATTACK_LABELS:
            unit_labels["attack"] = True
            unit_labels["ad_hominem"] = True
        if label in REPEATED_LABELS:
            unit_labels["repeated_argument"] = True
    return labels


def _parse_index(value: Any, unit_id: str) -> int:
    if value not in {None, ""}:
        try:
            return int(float(str(value)))
        except ValueError:
            pass
    match = re.search(r"(?:_u|u)(\d+)$", unit_id)
    if match:
        return int(match.group(1)) - 1
    digits = re.findall(r"\d+", unit_id)
    return int(digits[-1]) if digits else 0


def _write_jsonl_table(path: Path, rows: list[dict[str, Any]]) -> None:
    write_jsonl_table(path, rows)
