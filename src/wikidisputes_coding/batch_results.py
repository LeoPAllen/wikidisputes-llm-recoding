from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from wikidisputes_coding.batch import parse_custom_id
from wikidisputes_coding.parser import parse_provider_response
from wikidisputes_coding.providers.base import ProviderResponse
from wikidisputes_coding.runner import _response_row, _result_rows
from wikidisputes_coding.tables import (
    CODING_RESULTS_JSONL,
    LLM_REQUESTS_JSONL,
    LLM_RESPONSES_JSONL,
    read_jsonl_table,
    write_csv_mirror,
    write_jsonl_table,
)


@dataclass(frozen=True)
class BatchResultArtifacts:
    run_id: str
    run_dir: Path
    coding_results_path: Path
    llm_requests_path: Path
    llm_responses_path: Path
    raw_responses_dir: Path
    parse_failed_dir: Path
    adjudication_queue_path: Path
    parsed_count: int
    failure_count: int


def parse_batch_results(
    *,
    batch_dir: Path,
    results_jsonl: Path,
) -> BatchResultArtifacts:
    manifest = json.loads((batch_dir / "batch_manifest.json").read_text(encoding="utf-8"))
    request_rows = read_jsonl_table(batch_dir / LLM_REQUESTS_JSONL)
    request_by_custom_id = {str(row["custom_id"]): row for row in request_rows}
    run_id = str(manifest["run_id"])

    raw_responses_dir = batch_dir / "raw_responses"
    parse_failed_dir = batch_dir / "parse_failed"
    raw_responses_dir.mkdir(parents=True, exist_ok=True)
    parse_failed_dir.mkdir(parents=True, exist_ok=True)

    response_rows: list[dict[str, Any]] = []
    result_rows: list[dict[str, Any]] = []
    failure_rows: list[dict[str, Any]] = []

    for line_number, line in enumerate(results_jsonl.read_text(encoding="utf-8").splitlines(), start=1):
        if not line.strip():
            continue
        try:
            result_line = json.loads(line)
            custom_id = str(result_line["custom_id"])
            request_row = request_by_custom_id[custom_id]
            _, unit_id, task = parse_custom_id(custom_id)
            response_text = _extract_response_text(result_line)
            parsed = parse_provider_response(response_text)
            if parsed.unit_id != unit_id or str(parsed.task) != task:
                raise ValueError(
                    f"response payload unit/task mismatch: expected {unit_id}/{task}, "
                    f"got {parsed.unit_id}/{parsed.task}"
                )
        except Exception as exc:  # noqa: BLE001 - failures are persisted for adjudication.
            failure = _failure_row_from_line(line_number, line, exc)
            failure_rows.append(failure)
            _write_failure(parse_failed_dir, failure)
            continue

        raw_path = raw_responses_dir / f"{unit_id}_{task}.json"
        raw_path.write_text(response_text.rstrip() + "\n", encoding="utf-8")
        response = ProviderResponse(
            provider=str(request_row["provider"]),
            task=task,
            unit_id=unit_id,
            prompt_hash=str(request_row["prompt_hash"]),
            response_text=response_text,
            response_hash=_sha256(response_text),
            cached=False,
        )
        common = {
            key: request_row.get(key, "")
            for key in (
                "run_id",
                "codebook_version",
                "codebook_hash",
                "prompt_version",
                "prompt_hash",
                "static_prefix_hash",
                "schema_version",
                "schema_hash",
                "model_profile",
                "provider",
                "provider_alias",
                "model_alias",
                "raw_model_name",
                "temperature",
                "max_output_tokens",
                "input_hash",
                "context_hash",
            )
        }
        response_row = _response_row(response, raw_path, common)
        response_row.update(
            {
                "custom_id": custom_id,
                "model_profile": request_row.get("model_profile", ""),
                "model_alias": request_row.get("model_alias", ""),
            }
        )
        response_rows.append(response_row)
        result_rows.extend(_result_rows(parsed, response, common))

    coding_results_path = batch_dir / CODING_RESULTS_JSONL
    llm_requests_path = batch_dir / LLM_REQUESTS_JSONL
    llm_responses_path = batch_dir / LLM_RESPONSES_JSONL
    write_jsonl_table(coding_results_path, result_rows)
    write_jsonl_table(llm_responses_path, response_rows)
    write_csv_mirror(coding_results_path, result_rows)
    write_csv_mirror(llm_responses_path, response_rows)
    _write_adjudication_queue(batch_dir / "adjudication_queue.jsonl", failure_rows)

    parsed_manifest = {
        **manifest,
        "run_type": "offline_batch_results",
        "results_jsonl": str(results_jsonl),
        "response_count": len(response_rows),
        "result_row_count": len(result_rows),
        "failure_count": len(failure_rows),
        "artifacts": {
            **(manifest.get("artifacts") or {}),
            "coding_results_long": str(coding_results_path),
            "llm_requests": str(llm_requests_path),
            "llm_responses": str(llm_responses_path),
            "raw_responses": str(raw_responses_dir),
            "parse_failed": str(parse_failed_dir),
            "adjudication_queue": str(batch_dir / "adjudication_queue.jsonl"),
        },
    }
    (batch_dir / "manifest.json").write_text(json.dumps(parsed_manifest, sort_keys=True, indent=2), encoding="utf-8")

    return BatchResultArtifacts(
        run_id=run_id,
        run_dir=batch_dir,
        coding_results_path=coding_results_path,
        llm_requests_path=llm_requests_path,
        llm_responses_path=llm_responses_path,
        raw_responses_dir=raw_responses_dir,
        parse_failed_dir=parse_failed_dir,
        adjudication_queue_path=batch_dir / "adjudication_queue.jsonl",
        parsed_count=len(response_rows),
        failure_count=len(failure_rows),
    )


def _extract_response_text(result_line: dict[str, Any]) -> str:
    if result_line.get("error"):
        raise ValueError(f"provider error: {result_line['error']}")

    response = result_line.get("response")
    if isinstance(response, dict):
        status_code = int(response.get("status_code") or 200)
        if status_code >= 400:
            raise ValueError(f"provider status_code={status_code}")
        body = response.get("body")
        text = _extract_text_from_body(body)
        if text:
            return text

    text = _extract_text_from_body(result_line)
    if text:
        return text
    raise ValueError("could not extract response text from batch result line")


def _extract_text_from_body(body: Any) -> str:
    if isinstance(body, str):
        return body
    if not isinstance(body, dict):
        return ""
    for key in ("output_text", "content", "response_text"):
        value = body.get(key)
        if isinstance(value, str) and value.strip():
            return value
    choices = body.get("choices")
    if isinstance(choices, list) and choices:
        first = choices[0]
        if isinstance(first, dict):
            message = first.get("message")
            if isinstance(message, dict):
                content = message.get("content")
                if isinstance(content, str):
                    return content
            text = first.get("text")
            if isinstance(text, str):
                return text
    return ""


def _failure_row_from_line(line_number: int, line: str, exc: Exception) -> dict[str, Any]:
    custom_id = ""
    unit_id = ""
    task = ""
    try:
        payload = json.loads(line)
        custom_id = str(payload.get("custom_id", ""))
        if custom_id:
            _, unit_id, task = parse_custom_id(custom_id)
    except Exception:
        pass
    return {
        "line_number": line_number,
        "custom_id": custom_id,
        "unit_id": unit_id,
        "task": task,
        "reason": "parse_failure",
        "detail": f"{type(exc).__name__}: {exc}",
        "raw_line": line,
    }


def _write_failure(parse_failed_dir: Path, failure: dict[str, Any]) -> None:
    line_number = int(failure["line_number"])
    path = parse_failed_dir / f"line_{line_number:05d}.json"
    path.write_text(json.dumps(failure, sort_keys=True, indent=2), encoding="utf-8")


def _write_adjudication_queue(path: Path, failure_rows: list[dict[str, Any]]) -> None:
    with path.open("w", encoding="utf-8") as handle:
        for row in failure_rows:
            handle.write(
                json.dumps(
                    {
                        "unit_id": row["unit_id"],
                        "task": row["task"],
                        "reason": "parse_failure",
                        "detail": row["detail"],
                        "confidence": 1.0,
                    },
                    sort_keys=True,
                )
                + "\n"
            )


def _sha256(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()
