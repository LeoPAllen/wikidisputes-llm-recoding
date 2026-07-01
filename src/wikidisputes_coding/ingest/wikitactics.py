from __future__ import annotations

from pathlib import Path
from typing import Any

from wikidisputes_coding.ingest import (
    IngestResult,
    first_present,
    infer_escalation_label,
    normalize_text,
    read_csv_rows,
    read_json,
    source_file_label,
    stable_hash,
    unit_row,
)


WIKITACTICS_BRIDGE_COLUMNS = [
    "rebuttal_labels",
    "coordination_labels",
    "consensus_building",
    "good_knowledge_staking",
    "bad_knowledge_staking",
    "knowledge_staking",
    "personal_attacks",
    "other",
    "bad_discourse",
    "medium_discourse",
    "good_discourse",
    "any_coordination",
    "three_state_label",
    "Asking questions",
    "Conceding / recanting",
    "Contextualisation",
    "Coordinating edits",
    "I don't know",
    "Other",
    "Other: Quote",
    "Providing clarification",
    "Suggesting a compromise",
    "DH-1: Bailing out",
    "DH0: Name calling/hostility",
    "DH1: Ad hominem/ad argument",
    "DH1: Attacks to the person or argument",
    "DH2: Attempted derailing / off-topic comments",
    "DH2: Attempted derailing/off-topic",
    "DH3: Policing the discussion",
    "DH4: Repeated argument",
    "DH4: Stating your stance",
    "DH4: Stating your stance without evidence or reasoning",
    "DH5: Counterargument",
    "DH5: Counterargument with new evidence / reasoning",
    "DH6: Refutation",
    "DH6: Refutation of opponent's argument (with evidence or reasoning)",
    "DH7: Refuting the central point",
]


def ingest_wikitactics(path: Path, repo_root: Path | None = None) -> IngestResult:
    if path.suffix.lower() == ".csv":
        return ingest_wikitactics_csv(path, repo_root=repo_root)
    if path.suffix.lower() == ".json":
        return ingest_wikitactics_json(path, repo_root=repo_root)
    return IngestResult(warnings=[f"unsupported WikiTactics file format: {path}"])


def ingest_wikitactics_csv(path: Path, repo_root: Path | None = None) -> IngestResult:
    source_file = source_file_label(path, repo_root=repo_root)
    result = IngestResult()
    per_dispute_index: dict[str, int] = {}

    for row_index, row in read_csv_rows(path):
        utterance_text = normalize_text(first_present(row, ["text", "clean_text", "raw_text"]))
        if not utterance_text:
            result.warnings.append(f"skipped empty utterance text at {source_file}:{row_index}")
            continue
        dispute_id = first_present(row, ["conv_id", "raw_conv_id", "dispute_id", "id"])
        if not dispute_id:
            dispute_id = stable_hash(source_file, "row", row_index)
        utterance_index = per_dispute_index.get(dispute_id, 0)
        per_dispute_index[dispute_id] = utterance_index + 1

        username = first_present(row, ["username", "user"])
        row["source_row_number"] = str(row_index)
        unit = unit_row(
            source_path=path,
            source_dataset="wikitactics",
            source_file=source_file,
            source_key=str(row_index),
            source_row=row,
            dispute_id=dispute_id,
            page_title=first_present(row, ["pagetitle", "page_title"]),
            utterance_index=utterance_index,
            speaker_id=username,
            username=username,
            utterance_text=utterance_text,
            is_edit_summary="false",
            timestamp=first_present(row, ["time", "timestamp", "cut_timestamp", "dispute_start"]),
            escalation_label=infer_escalation_label(path, row),
            self_resolved_label=first_present(
                row, ["self_resolved_label", "self_resolved", "resolved"]
            ),
        )
        result.coding_units.append(unit)
        result.gold_labels_long.extend(bridge_gold_rows(unit["unit_id"], row))

    return result


def ingest_wikitactics_json(path: Path, repo_root: Path | None = None) -> IngestResult:
    source_file = source_file_label(path, repo_root=repo_root)
    payload = read_json(path)
    records = _json_records(payload)
    result = IngestResult()

    for record_index, record in enumerate(records):
        conversation = _conversation_from_record(record)
        if not conversation:
            conversation = [record]
        dispute_id = first_present(record, ["conv_id", "raw_conv_id", "dispute_id", "id"])
        if not dispute_id:
            dispute_id = stable_hash(source_file, "record", record_index)
        page_title = first_present(record, ["pagetitle", "page_title"])

        for utterance_index, utterance in enumerate(conversation):
            row = utterance if isinstance(utterance, dict) else {}
            utterance_text = normalize_text(
                first_present(row, ["text", "utterance_text", "clean_text", "raw_text"])
            )
            if not utterance_text:
                result.warnings.append(
                    f"skipped empty utterance text at {source_file}:{record_index}:{utterance_index}"
                )
                continue
            username = first_present(row, ["username", "user", "speaker", "speaker_id"])
            row["source_record_number"] = str(record_index)
            row["source_utterance_number"] = str(utterance_index)
            unit = unit_row(
                source_path=path,
                source_dataset="wikitactics",
                source_file=source_file,
                source_key=f"{record_index}:{utterance_index}",
                source_row=row,
                dispute_id=first_present(row, ["conv_id", "raw_conv_id", "dispute_id"])
                or dispute_id,
                page_title=first_present(row, ["pagetitle", "page_title"]) or page_title,
                utterance_index=utterance_index,
                speaker_id=username,
                username=username,
                utterance_text=utterance_text,
                timestamp=first_present(row, ["time", "timestamp", "cut_timestamp"]),
                escalation_label=infer_escalation_label(path, row),
                self_resolved_label=first_present(
                    row, ["self_resolved_label", "self_resolved", "resolved"]
                ),
            )
            result.coding_units.append(unit)
            result.gold_labels_long.extend(bridge_gold_rows(unit["unit_id"], row))

    return result


def bridge_gold_rows(unit_id: str, row: dict[str, Any]) -> list[dict[str, str]]:
    rows: list[dict[str, str]] = []
    for column in WIKITACTICS_BRIDGE_COLUMNS:
        if column not in row:
            continue
        value = first_present(row, [column])
        if not value:
            continue
        rows.append(
            {
                "unit_id": unit_id,
                "task": "wikitactics_bridge",
                "label": column,
                "value": value,
                "subdimension": _bridge_subdimension(column),
                "codebook_version": "wikitactics_bridge_v1",
                "annotator_id": "prior_pipeline",
                "source_label_system": "wikitactics",
            }
        )
    return rows


def _bridge_subdimension(column: str) -> str:
    lower = column.lower()
    if "knowledge_staking" in lower:
        return "knowledge_staking"
    if "coordination" in lower or "coordinating" in lower or "compromise" in lower:
        return "coordination"
    if lower.startswith("dh") or "discourse" in lower or "personal" in lower:
        return "discourse_control"
    return ""


def _json_records(payload: Any) -> list[dict[str, Any]]:
    if isinstance(payload, list):
        return [item for item in payload if isinstance(item, dict)]
    if isinstance(payload, dict):
        for key in ("records", "data", "items", "conversations"):
            value = payload.get(key)
            if isinstance(value, list):
                return [item for item in value if isinstance(item, dict)]
        return [payload]
    return []


def _conversation_from_record(record: dict[str, Any]) -> list[Any]:
    for key in ("conversation", "utterances", "messages", "dialogue"):
        value = record.get(key)
        if isinstance(value, list):
            return value
    return []
