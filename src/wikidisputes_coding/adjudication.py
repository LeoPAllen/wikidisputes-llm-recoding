from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from wikidisputes_coding.parser import parse_provider_response
from wikidisputes_coding.tables import CODING_RESULTS_JSONL, LLM_REQUESTS_JSONL, read_jsonl_table


@dataclass(frozen=True)
class AdjudicationQueue:
    run_dir: Path
    rows: list[dict[str, Any]]
    queue_path: Path


def build_adjudication_queue(run_dir: Path) -> AdjudicationQueue:
    rows: list[dict[str, Any]] = []
    rows.extend(_parse_failures(run_dir))
    result_rows = read_jsonl_table(run_dir / CODING_RESULTS_JSONL)
    request_rows = read_jsonl_table(run_dir / LLM_REQUESTS_JSONL)
    context_by_unit = _context_by_unit(request_rows)
    rows.extend(_result_quality_flags(result_rows, context_by_unit))
    rows.extend(_prompt_instability_flags(request_rows))
    rows.extend(_model_disagreement_flags(result_rows))
    rows.extend(_sequence_position_flags(result_rows))
    rows = _dedupe(rows)
    queue_path = run_dir / "adjudication_queue.jsonl"
    with queue_path.open("w", encoding="utf-8") as handle:
        for row in rows:
            handle.write(json.dumps(row, sort_keys=True) + "\n")
    return AdjudicationQueue(run_dir=run_dir, rows=rows, queue_path=queue_path)


def _parse_failures(run_dir: Path) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for path in sorted((run_dir / "raw_responses").glob("*.json")):
        try:
            parse_provider_response(path.read_text(encoding="utf-8"))
        except Exception as exc:  # noqa: BLE001 - queue records parser failure reason.
            unit_id, task = _unit_task_from_raw_path(path)
            rows.append(_queue_row(unit_id, task, "parse_failure", f"{type(exc).__name__}: {exc}", 1.0))
    return rows


def _result_quality_flags(
    result_rows: list[dict[str, Any]], context_by_unit: dict[str, dict[str, Any]]
) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for row in result_rows:
        unit_id = str(row.get("unit_id", ""))
        task = str(row.get("task", ""))
        context = context_by_unit.get(unit_id, {})
        confidence = float(row.get("confidence") or 0)
        if confidence < 0.5:
            rows.append(_queue_row(unit_id, task, "low_confidence", "confidence below 0.5", confidence, row, context))
        if row.get("value") is True and row.get("label") and not row.get("evidence_span"):
            rows.append(_queue_row(unit_id, task, "missing_evidence_span", "positive label has no evidence span", confidence, row, context))
        if row.get("unclear") is True:
            rows.append(_queue_row(unit_id, task, "unclear_true", "model marked unclear=true", confidence, row, context))
    return rows


def _prompt_instability_flags(request_rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    seen: dict[tuple[str, str], set[str]] = {}
    for row in request_rows:
        key = (str(row.get("unit_id", "")), str(row.get("task", "")))
        seen.setdefault(key, set()).add(str(row.get("prompt_hash", "")))
    return [
        _queue_row(unit_id, task, "prompt_instability", "multiple prompt hashes for unit/task", 0.9)
        for (unit_id, task), hashes in seen.items()
        if len(hashes) > 1
    ]


def _model_disagreement_flags(result_rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    values: dict[tuple[str, str, str], set[bool]] = {}
    for row in result_rows:
        key = (str(row.get("unit_id", "")), str(row.get("task", "")), str(row.get("label", "")))
        values.setdefault(key, set()).add(bool(row.get("value")))
    return [
        _queue_row(unit_id, task, "model_disagreement", f"conflicting values for label {label}", 0.9)
        for (unit_id, task, label), flags in values.items()
        if label and len(flags) > 1
    ]


def _sequence_position_flags(result_rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    flagged: set[tuple[str, str]] = set()
    rows: list[dict[str, Any]] = []
    for row in result_rows:
        unit_id = str(row.get("unit_id", ""))
        task = str(row.get("task", ""))
        if _is_important_sequence_position(unit_id) and (unit_id, task) not in flagged:
            rows.append(
                _queue_row(
                    unit_id,
                    task,
                    "theoretically_important_sequence_position",
                    "opening or early sequence position should be reviewed",
                    float(row.get("confidence") or 0),
                )
            )
            flagged.add((unit_id, task))
    return rows


def _is_important_sequence_position(unit_id: str) -> bool:
    return unit_id.endswith("_u001") or unit_id.endswith("u001") or unit_id.endswith("_001")


def _queue_row(
    unit_id: str,
    task: str,
    reason: str,
    detail: str,
    confidence: float,
    result_row: dict[str, Any] | None = None,
    context: dict[str, Any] | None = None,
) -> dict[str, Any]:
    result_row = result_row or {}
    context = context or {}
    return {
        "unit_id": unit_id,
        "dispute_id": result_row.get("dispute_id") or context.get("dispute_id", ""),
        "utterance_index": result_row.get("utterance_index") or context.get("utterance_index", ""),
        "task": task,
        "reason": reason,
        "detail": detail,
        "predicted_labels": result_row.get("label", ""),
        "confidence": confidence,
        "evidence_span": result_row.get("evidence_span", ""),
        "target_utterance": context.get("target_utterance", ""),
        "prior_context": context.get("prior_context", ""),
        "run_id": result_row.get("run_id") or context.get("run_id", ""),
        "codebook_version": result_row.get("codebook_version") or context.get("codebook_version", ""),
    }


def _context_by_unit(request_rows: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    return {str(row.get("unit_id", "")): row for row in request_rows if row.get("unit_id")}


def _dedupe(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    seen: set[tuple[str, str, str]] = set()
    unique: list[dict[str, Any]] = []
    for row in rows:
        key = (str(row["unit_id"]), str(row["task"]), str(row["reason"]))
        if key in seen:
            continue
        seen.add(key)
        unique.append(row)
    return sorted(unique, key=lambda row: (row["unit_id"], row["task"], row["reason"]))


def _unit_task_from_raw_path(path: Path) -> tuple[str, str]:
    stem = path.stem
    for task in ("knowledge_staking", "knowledge_integration", "discourse_controls"):
        suffix = f"_{task}"
        if stem.endswith(suffix):
            return stem[: -len(suffix)], task
    return stem, ""
