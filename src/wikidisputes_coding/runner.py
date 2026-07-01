from __future__ import annotations

import csv
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from wikidisputes_coding.cache import ResponseCache
from wikidisputes_coding.config import load_yaml_like, validate_config
from wikidisputes_coding.context import ContextOptions, build_contexts
from wikidisputes_coding.manifest import base_manifest, build_run_id, write_manifest
from wikidisputes_coding.models import StructuredCodingResult
from wikidisputes_coding.parser import parse_provider_response
from wikidisputes_coding.prompts import load_prompt_assets, render_prompt
from wikidisputes_coding.providers.base import ProviderRequest, ProviderResponse
from wikidisputes_coding.providers.mock import MockProvider


@dataclass(frozen=True)
class RunArtifacts:
    run_id: str
    output_dir: Path
    manifest_path: Path
    coding_results_path: Path
    llm_requests_path: Path
    llm_responses_path: Path
    raw_responses_dir: Path


def run_offline_coding(
    *,
    config_path: Path,
    provider_name: str = "mock",
    repo_root: Path | None = None,
    output_root: Path | None = None,
) -> RunArtifacts:
    if provider_name != "mock":
        raise ValueError("only the deterministic mock provider is supported")
    repo_root = repo_root or Path.cwd()
    validation = validate_config(config_path, repo_root=repo_root)
    if not validation.ok:
        raise ValueError("; ".join(validation.errors))

    config = load_yaml_like(config_path)
    units = _load_units(_resolve(config["inputs"]["units_path"], repo_root))
    max_units = int((config.get("cost_controls") or {}).get("max_units", len(units)))
    units = units[:max_units]
    tasks = list((config.get("tasks") or {}).keys())
    run_id = build_run_id(config_path, provider_name, len(units), tasks)
    output_root = output_root or repo_root / "outputs/coding_runs"
    output_dir = output_root / run_id
    raw_responses_dir = output_dir / "raw_responses"
    raw_responses_dir.mkdir(parents=True, exist_ok=True)

    provider = MockProvider()
    cache = ResponseCache(output_dir / "cache")
    contexts = {context.unit_id: context for context in build_contexts(units, ContextOptions(previous_n=3))}
    prompt_assets = {
        task: load_prompt_assets(task=task, config=config, repo_root=repo_root)
        for task in tasks
    }

    request_rows: list[dict[str, Any]] = []
    response_rows: list[dict[str, Any]] = []
    result_rows: list[dict[str, Any]] = []

    for unit in units:
        context = contexts[unit["unit_id"]]
        for task in tasks:
            rendered = render_prompt(task=task, context=context, assets=prompt_assets[task])
            request = ProviderRequest(
                provider=provider.name,
                task=task,
                unit_id=unit["unit_id"],
                prompt=rendered.full_text,
                prompt_hash=rendered.prompt_hash,
            )
            response = cache.get(request)
            if response is None:
                response = provider.complete(request)
                cache.set(response)
            result = parse_provider_response(response.response_text)
            raw_path = raw_responses_dir / f"{unit['unit_id']}_{task}.json"
            raw_path.write_text(response.response_text + "\n", encoding="utf-8")
            request_rows.append(_request_row(unit, context, task, rendered, request))
            response_rows.append(_response_row(response, raw_path))
            result_rows.extend(_result_rows(result, response))

    coding_results_path = output_dir / "coding_results_long.parquet"
    llm_requests_path = output_dir / "llm_requests.parquet"
    llm_responses_path = output_dir / "llm_responses.parquet"
    _write_jsonl_table(coding_results_path, result_rows)
    _write_jsonl_table(llm_requests_path, request_rows)
    _write_jsonl_table(llm_responses_path, response_rows)

    manifest = base_manifest(
        run_id=run_id,
        config_path=config_path,
        provider=provider_name,
        tasks=tasks,
        unit_count=len(units),
        output_dir=output_dir,
    )
    manifest.update(
        {
            "request_count": len(request_rows),
            "response_count": len(response_rows),
            "result_row_count": len(result_rows),
            "artifacts": {
                "coding_results_long": str(coding_results_path),
                "llm_requests": str(llm_requests_path),
                "llm_responses": str(llm_responses_path),
                "raw_responses": str(raw_responses_dir),
            },
        }
    )
    manifest_path = output_dir / "manifest.json"
    write_manifest(manifest_path, manifest)
    return RunArtifacts(
        run_id=run_id,
        output_dir=output_dir,
        manifest_path=manifest_path,
        coding_results_path=coding_results_path,
        llm_requests_path=llm_requests_path,
        llm_responses_path=llm_responses_path,
        raw_responses_dir=raw_responses_dir,
    )


def read_jsonl_table(path: Path) -> list[dict[str, Any]]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def _load_units(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        return [{key: value or "" for key, value in row.items()} for row in csv.DictReader(handle)]


def _request_row(
    unit: dict[str, str],
    context: Any,
    task: str,
    rendered: Any,
    request: ProviderRequest,
) -> dict[str, Any]:
    return {
        "unit_id": unit["unit_id"],
        "dispute_id": unit.get("dispute_id", ""),
        "utterance_index": unit.get("utterance_index", ""),
        "task": task,
        "provider": request.provider,
        "prompt_hash": request.prompt_hash,
        "static_prefix_hash": rendered.static_prefix_hash,
        "context_hash": context.context_hash,
        "input_hash": context.input_hash,
        "approx_prompt_chars": len(rendered.full_text),
    }


def _response_row(response: ProviderResponse, raw_path: Path) -> dict[str, Any]:
    return {
        "unit_id": response.unit_id,
        "task": response.task,
        "provider": response.provider,
        "prompt_hash": response.prompt_hash,
        "response_hash": response.response_hash,
        "cached": response.cached,
        "raw_response_path": str(raw_path),
    }


def _result_rows(
    result: StructuredCodingResult, response: ProviderResponse
) -> list[dict[str, Any]]:
    if not result.labels:
        return [
            {
                "unit_id": result.unit_id,
                "task": str(result.task),
                "label": "",
                "value": False,
                "subdimension": "",
                "evidence_span": "",
                "confidence": result.confidence,
                "primary_label_present": result.primary_label_present,
                "unclear": result.unclear,
                "short_rationale": result.short_rationale,
                "provider": response.provider,
                "prompt_hash": response.prompt_hash,
                "response_hash": response.response_hash,
            }
        ]
    return [
        {
            "unit_id": result.unit_id,
            "task": str(result.task),
            "label": label.label_name,
            "value": label.value,
            "subdimension": label.subdimension,
            "evidence_span": label.evidence_span,
            "confidence": label.confidence,
            "primary_label_present": result.primary_label_present,
            "unclear": result.unclear,
            "short_rationale": result.short_rationale,
            "provider": response.provider,
            "prompt_hash": response.prompt_hash,
            "response_hash": response.response_hash,
        }
        for label in result.labels
    ]


def _write_jsonl_table(path: Path, rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as handle:
        for row in rows:
            handle.write(json.dumps(row, sort_keys=True) + "\n")


def _resolve(path_value: str | Path, repo_root: Path) -> Path:
    path = Path(path_value)
    return path if path.is_absolute() else repo_root / path
