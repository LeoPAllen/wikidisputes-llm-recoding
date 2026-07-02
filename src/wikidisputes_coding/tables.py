from __future__ import annotations

import csv
import json
from pathlib import Path
from typing import Any


CODING_RESULTS_JSONL = "coding_results_long.jsonl"
LLM_REQUESTS_JSONL = "llm_requests.jsonl"
LLM_RESPONSES_JSONL = "llm_responses.jsonl"
UTTERANCE_FEATURES_JSONL = "utterance_sequence_features.jsonl"
DISPUTE_FEATURES_JSONL = "dispute_sequence_features.jsonl"


_LEGACY_PARQUET_NAMES = {
    CODING_RESULTS_JSONL: "coding_results_long.parquet",
    LLM_REQUESTS_JSONL: "llm_requests.parquet",
    LLM_RESPONSES_JSONL: "llm_responses.parquet",
    UTTERANCE_FEATURES_JSONL: "utterance_sequence_features.parquet",
    DISPUTE_FEATURES_JSONL: "dispute_sequence_features.parquet",
}


def canonical_table_path(directory: Path, filename: str) -> Path:
    return directory / filename


def read_jsonl_table(path: Path) -> list[dict[str, Any]]:
    resolved = resolve_existing_table(path)
    return [
        json.loads(line)
        for line in resolved.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]


def write_jsonl_table(path: Path, rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as handle:
        for row in rows:
            handle.write(json.dumps(row, sort_keys=True) + "\n")


def write_csv_mirror(jsonl_path: Path, rows: list[dict[str, Any]]) -> Path:
    csv_path = jsonl_path.with_suffix(".csv")
    csv_path.parent.mkdir(parents=True, exist_ok=True)
    fieldnames = sorted({key for row in rows for key in row})
    with csv_path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        for row in rows:
            writer.writerow({key: _csv_value(row.get(key, "")) for key in fieldnames})
    return csv_path


def resolve_existing_table(path: Path) -> Path:
    if path.exists():
        return path
    if path.suffix == ".jsonl":
        legacy_name = _LEGACY_PARQUET_NAMES.get(path.name)
        if legacy_name:
            legacy_path = path.with_name(legacy_name)
            if legacy_path.exists():
                return legacy_path
    if path.suffix == ".parquet":
        jsonl_path = path.with_suffix(".jsonl")
        if jsonl_path.exists():
            return jsonl_path
    raise FileNotFoundError(path)


def _csv_value(value: Any) -> Any:
    if isinstance(value, (dict, list)):
        return json.dumps(value, sort_keys=True)
    return value
