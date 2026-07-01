from __future__ import annotations

from pathlib import Path
from typing import Any

from wikidisputes_coding.ingest import (
    IngestResult,
    first_present,
    infer_escalation_label,
    infer_source_dataset,
    normalize_text,
    read_csv_rows,
    read_json,
    source_file_label,
    stable_hash,
    unit_row,
)


def ingest_wikidisputes(path: Path, repo_root: Path | None = None) -> IngestResult:
    name = path.name.lower()
    if name.endswith(".csv"):
        return ingest_wikidisputes_csv(path, repo_root=repo_root)
    if name.endswith(".json"):
        return ingest_wikidisputes_json(path, repo_root=repo_root)
    return IngestResult(warnings=[f"unsupported WikiDisputes file format: {path}"])


def ingest_wikidisputes_csv(path: Path, repo_root: Path | None = None) -> IngestResult:
    source_dataset = infer_source_dataset(path)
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
        result.coding_units.append(
            unit_row(
                source_path=path,
                source_dataset=source_dataset,
                source_file=source_file,
                source_key=str(row_index),
                source_row=row,
                dispute_id=dispute_id,
                page_title=first_present(row, ["pagetitle", "page_title"]),
                utterance_index=utterance_index,
                speaker_id=username,
                username=username,
                utterance_text=utterance_text,
                is_edit_summary=_is_edit_summary(row),
                timestamp=first_present(row, ["time", "timestamp", "cut_timestamp"]),
                escalation_label=infer_escalation_label(path, row),
                self_resolved_label=first_present(
                    row, ["self_resolved_label", "self_resolved", "resolved"]
                ),
            )
        )

    return result


def ingest_wikidisputes_json(path: Path, repo_root: Path | None = None) -> IngestResult:
    source_dataset = infer_source_dataset(path)
    source_file = source_file_label(path, repo_root=repo_root)
    payload = read_json(path)
    records = _records_from_payload(payload)
    result = IngestResult()

    for record_index, record in enumerate(records):
        dispute = _as_dict(record.get("dispute"))
        conversation = record.get("conversation") or record.get("utterances") or []
        if isinstance(conversation, dict):
            conversation = list(conversation.values())
        if not isinstance(conversation, list):
            result.warnings.append(
                f"skipped non-list conversation at {source_file}:{record_index}"
            )
            continue

        dispute_id = first_present(
            dispute, ["id", "conv_id", "dispute_id", "url", "pagetitle", "page_title"]
        )
        if not dispute_id:
            dispute_id = stable_hash(source_file, "dispute", record_index)
        page_title = first_present(dispute, ["pagetitle", "page_title", "page", "pages"])
        self_resolved_label = first_present(
            dispute, ["self_resolved_label", "self_resolved", "resolved", "outcome"]
        )

        for utterance_index, utterance in enumerate(conversation):
            row = _as_dict(utterance)
            utterance_text = normalize_text(
                first_present(row, ["text", "comment", "utterance_text", "clean_text", "raw_text"])
            )
            if not utterance_text:
                result.warnings.append(
                    f"skipped empty utterance text at {source_file}:{record_index}:{utterance_index}"
                )
                continue
            username = first_present(row, ["username", "user", "speaker", "speaker_id"])
            row["source_record_number"] = str(record_index)
            row["source_utterance_number"] = str(utterance_index)
            result.coding_units.append(
                unit_row(
                    source_path=path,
                    source_dataset=source_dataset,
                    source_file=source_file,
                    source_key=f"{record_index}:{utterance_index}",
                    source_row=row,
                    dispute_id=first_present(row, ["conv_id", "dispute_id"]) or dispute_id,
                    page_title=first_present(row, ["pagetitle", "page_title"]) or page_title,
                    utterance_index=utterance_index,
                    speaker_id=username,
                    username=username,
                    utterance_text=utterance_text,
                    is_edit_summary=_is_edit_summary(row),
                    timestamp=first_present(row, ["time", "timestamp", "cut_timestamp"]),
                    escalation_label=infer_escalation_label(path, row),
                    self_resolved_label=first_present(
                        row, ["self_resolved_label", "self_resolved", "resolved"]
                    )
                    or self_resolved_label,
                )
            )

    return result


def _records_from_payload(payload: Any) -> list[dict[str, Any]]:
    if isinstance(payload, list):
        return [_as_dict(item) for item in payload]
    if isinstance(payload, dict):
        for key in ("records", "data", "items", "disputes"):
            value = payload.get(key)
            if isinstance(value, list):
                return [_as_dict(item) for item in value]
        if "conversation" in payload or "dispute" in payload:
            return [payload]
    return []


def _as_dict(value: Any) -> dict[str, Any]:
    return value if isinstance(value, dict) else {}


def _is_edit_summary(row: dict[str, Any]) -> str:
    unit_type = first_present(row, ["type", "unit_type"]).lower()
    return "true" if "edit" in unit_type and "summary" in unit_type else "false"
