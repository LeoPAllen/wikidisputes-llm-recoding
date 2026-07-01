from __future__ import annotations

import csv
import hashlib
import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Iterable


CODING_UNIT_COLUMNS = [
    "unit_id",
    "dispute_id",
    "source_dataset",
    "page_title",
    "utterance_index",
    "speaker_id",
    "username",
    "utterance_text",
    "is_edit_summary",
    "timestamp",
    "escalation_label",
    "self_resolved_label",
    "source_file",
    "source_row_hash",
]

GOLD_LABEL_COLUMNS = [
    "unit_id",
    "task",
    "label",
    "value",
    "subdimension",
    "codebook_version",
    "annotator_id",
    "source_label_system",
]


@dataclass
class IngestResult:
    coding_units: list[dict[str, str]] = field(default_factory=list)
    gold_labels_long: list[dict[str, str]] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)

    def extend(self, other: "IngestResult") -> None:
        self.coding_units.extend(other.coding_units)
        self.gold_labels_long.extend(other.gold_labels_long)
        self.warnings.extend(other.warnings)


def stable_hash(*parts: object, length: int | None = 16) -> str:
    payload = "\u241f".join("" if part is None else str(part) for part in parts)
    digest = hashlib.sha256(payload.encode("utf-8")).hexdigest()
    return digest if length is None else digest[:length]


def source_row_hash(row: dict[str, Any]) -> str:
    keys = sorted(key for key in row if key is not None)
    payload = "\n".join(f"{key}={row.get(key, '')}" for key in keys)
    return stable_hash(payload, length=None)


def source_file_label(path: Path, repo_root: Path | None = None) -> str:
    resolved = path.resolve()
    if repo_root is not None:
        try:
            return str(resolved.relative_to(repo_root.resolve()))
        except ValueError:
            pass
    parts = resolved.parts
    if "data" in parts:
        index = parts.index("data")
        return "../" + "/".join(parts[index:])
    return str(path)


def infer_source_dataset(path: Path) -> str:
    name = path.name.lower()
    if name in {"escalated.json", "escalated_conversations_df.csv"}:
        return "wikidisputes_escalated"
    if name in {"not_escalated.json", "non_escalated_conversations_df.csv"}:
        return "wikidisputes_non_escalated"
    if "wikitactics" in name:
        return "wikitactics"
    return path.stem


def infer_escalation_label(path: Path, row: dict[str, Any] | None = None) -> str:
    row = row or {}
    explicit = first_present(row, ["escalation_label", "escalated", "is_escalated"])
    if explicit:
        return explicit
    name = path.name.lower()
    if name.startswith("non_escalated") or name.startswith("not_escalated"):
        return "0"
    if name.startswith("escalated"):
        return "1"
    return ""


def first_present(row: dict[str, Any], keys: Iterable[str]) -> str:
    for key in keys:
        value = row.get(key)
        if value is None:
            continue
        text = str(value)
        if text and text.lower() not in {"nan", "none", "null"}:
            return text
    return ""


def normalize_text(value: Any) -> str:
    return " ".join(str(value or "").split())


def read_csv_rows(path: Path) -> list[tuple[int, dict[str, str]]]:
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        return [
            (index, {key: value or "" for key, value in row.items() if key is not None})
            for index, row in enumerate(reader)
        ]


def read_json(path: Path) -> Any:
    with path.open("r", encoding="utf-8") as handle:
        return json.load(handle)


def unit_row(
    *,
    source_path: Path,
    source_dataset: str,
    source_file: str,
    source_key: str,
    source_row: dict[str, Any],
    dispute_id: str,
    utterance_index: int,
    utterance_text: str,
    page_title: str = "",
    speaker_id: str = "",
    username: str = "",
    is_edit_summary: str = "false",
    timestamp: str = "",
    escalation_label: str = "",
    self_resolved_label: str = "",
) -> dict[str, str]:
    row_hash = source_row_hash(source_row)
    unit_id = first_present(source_row, ["unit_id", "utterance_id"])
    if not unit_id:
        unit_id = stable_hash(source_file, source_dataset, dispute_id, source_key, row_hash)
    return {
        "unit_id": unit_id,
        "dispute_id": dispute_id,
        "source_dataset": source_dataset,
        "page_title": page_title,
        "utterance_index": str(utterance_index),
        "speaker_id": speaker_id,
        "username": username,
        "utterance_text": normalize_text(utterance_text),
        "is_edit_summary": is_edit_summary,
        "timestamp": timestamp,
        "escalation_label": escalation_label or infer_escalation_label(source_path, source_row),
        "self_resolved_label": self_resolved_label,
        "source_file": source_file,
        "source_row_hash": row_hash,
    }


def write_table(path: Path, fieldnames: list[str], rows: list[dict[str, str]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        for row in rows:
            writer.writerow({field: row.get(field, "") for field in fieldnames})


def write_ingest_result(
    result: IngestResult,
    output_dir: Path,
    *,
    units_name: str = "coding_units.csv",
    gold_name: str = "gold_labels_long.csv",
) -> tuple[Path, Path]:
    units_path = output_dir / units_name
    gold_path = output_dir / gold_name
    write_table(units_path, CODING_UNIT_COLUMNS, result.coding_units)
    write_table(gold_path, GOLD_LABEL_COLUMNS, result.gold_labels_long)
    return units_path, gold_path
