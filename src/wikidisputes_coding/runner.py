from __future__ import annotations

import csv
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from wikidisputes_coding.audit import (
    codebook_manifest_metadata,
    file_metadata,
    git_commit,
    sha256_file,
    sha256_text,
)
from wikidisputes_coding.cache import ResponseCache
from wikidisputes_coding.config import load_yaml_like, validate_config
from wikidisputes_coding.context import context_options_from_config, build_contexts
from wikidisputes_coding.manifest import base_manifest, build_run_id, write_manifest
from wikidisputes_coding.models import StructuredCodingResult
from wikidisputes_coding.parser import parse_provider_response
from wikidisputes_coding.prompts import load_prompt_assets, render_prompt
from wikidisputes_coding.providers.base import ProviderRequest, ProviderResponse
from wikidisputes_coding.providers.mock import MockProvider
from wikidisputes_coding.tables import (
    CODING_RESULTS_JSONL,
    LLM_REQUESTS_JSONL,
    LLM_RESPONSES_JSONL,
    read_jsonl_table,
    write_csv_mirror,
    write_jsonl_table,
)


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
    run_id: str | None = None,
) -> RunArtifacts:
    if provider_name != "mock":
        raise ValueError("only the deterministic mock provider is supported")
    repo_root = repo_root or Path.cwd()
    validation = validate_config(config_path, repo_root=repo_root)
    if not validation.ok:
        raise ValueError("; ".join(validation.errors))

    config = load_yaml_like(config_path)
    units_path = _resolve(config["inputs"]["units_path"], repo_root)
    units = _load_units(units_path)
    max_units = int((config.get("cost_controls") or {}).get("max_units", len(units)))
    units = units[:max_units]
    tasks = list((config.get("tasks") or {}).keys())
    explicit_run_id = run_id is not None
    run_id = run_id or build_run_id(config_path, provider_name, len(units), tasks)
    output_root = output_root or repo_root / "outputs/coding_runs"
    output_dir = output_root / run_id
    if explicit_run_id and output_dir.exists():
        raise ValueError(f"run directory already exists for explicit run_id: {output_dir}")
    raw_responses_dir = output_dir / "raw_responses"
    raw_responses_dir.mkdir(parents=True, exist_ok=True)

    provider = MockProvider()
    cache_path = _cache_path(config, repo_root)
    cache = ResponseCache(cache_path)
    context_options = context_options_from_config(config)
    contexts = {context.unit_id: context for context in build_contexts(units, context_options)}
    prompt_assets = {
        task: load_prompt_assets(task=task, config=config, repo_root=repo_root)
        for task in tasks
    }
    codebook_meta = codebook_manifest_metadata(
        _resolve(config["codebook"]["manifest_path"], repo_root), repo_root
    )
    profile_by_task = _profiles_by_task(config, tasks)
    schema_hash_by_task = {
        task: sha256_file(_resolve(config["schemas"][task], repo_root)) for task in tasks
    }

    request_rows: list[dict[str, Any]] = []
    response_rows: list[dict[str, Any]] = []
    result_rows: list[dict[str, Any]] = []

    for unit in units:
        context = contexts[unit["unit_id"]]
        for task in tasks:
            rendered = render_prompt(task=task, context=context, assets=prompt_assets[task])
            model_profile_name, model_profile, provider_alias, model_alias = profile_by_task[task]
            temperature = float(model_profile.get("temperature", 0))
            max_output_tokens = int(model_profile.get("max_output_tokens", 0))
            request = ProviderRequest(
                provider=provider.name,
                task=task,
                unit_id=unit["unit_id"],
                prompt=rendered.full_text,
                prompt_hash=rendered.prompt_hash,
                input_hash=context.input_hash,
                context_hash=context.context_hash,
                codebook_hash=str(codebook_meta["codebook_hash"]),
                schema_hash=schema_hash_by_task[task],
                model_profile=model_profile_name,
                model_alias=model_alias,
                temperature=temperature,
                max_output_tokens=max_output_tokens,
            )
            cache_key = cache.cache_key(request)
            response = cache.get(request)
            if response is None:
                response = provider.complete(request)
                response = ProviderResponse(**{**response.__dict__, "cache_key": cache_key})
                cache.set(response, request)
            result = parse_provider_response(response.response_text)
            raw_path = raw_responses_dir / f"{unit['unit_id']}_{task}.json"
            raw_path.write_text(response.response_text + "\n", encoding="utf-8")
            common = _common_metadata(
                run_id=run_id,
                task=task,
                context=context,
                rendered=rendered,
                request=request,
                codebook_meta=codebook_meta,
                schema_hash=schema_hash_by_task[task],
                model_profile_name=model_profile_name,
                provider_alias=provider_alias,
                model_alias=model_alias,
                temperature=temperature,
                max_output_tokens=max_output_tokens,
            )
            request_rows.append(_request_row(unit, context, task, rendered, request, common, cache_key))
            response_rows.append(_response_row(response, raw_path, common, cache_key))
            result_rows.extend(_result_rows(result, response, common))

    coding_results_path = output_dir / CODING_RESULTS_JSONL
    llm_requests_path = output_dir / LLM_REQUESTS_JSONL
    llm_responses_path = output_dir / LLM_RESPONSES_JSONL
    write_jsonl_table(coding_results_path, result_rows)
    write_jsonl_table(llm_requests_path, request_rows)
    write_jsonl_table(llm_responses_path, response_rows)
    write_csv_mirror(coding_results_path, result_rows)
    write_csv_mirror(llm_requests_path, request_rows)
    write_csv_mirror(llm_responses_path, response_rows)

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
            "git_commit": git_commit(repo_root),
            "config_hash": sha256_file(config_path),
            "source_input": file_metadata(units_path),
            "codebook_version": codebook_meta["codebook_version"],
            "codebook_hash": codebook_meta["codebook_hash"],
            "codebook_hash_matches_manifest": codebook_meta["codebook_hash_matches_manifest"],
            "schema_version": str(config.get("schema_version") or config.get("version") or ""),
            "schema_hashes": schema_hash_by_task,
            "prompt_version": _prompt_version(config),
            "prompt_hashes": {row["task"]: row["prompt_hash"] for row in request_rows},
            "static_prefix_hashes": {row["task"]: row["static_prefix_hash"] for row in request_rows},
            "cache_path": str(cache_path),
            "context_options": context_options.__dict__,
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

def _load_units(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        return [{key: value or "" for key, value in row.items()} for row in csv.DictReader(handle)]


def _request_row(
    unit: dict[str, str],
    context: Any,
    task: str,
    rendered: Any,
    request: ProviderRequest,
    common: dict[str, Any],
    cache_key: str,
) -> dict[str, Any]:
    return {
        **common,
        "unit_id": unit["unit_id"],
        "dispute_id": unit.get("dispute_id", ""),
        "utterance_index": unit.get("utterance_index", ""),
        "task": task,
        "provider": request.provider,
        "prompt_hash": request.prompt_hash,
        "static_prefix_hash": rendered.static_prefix_hash,
        "context_hash": context.context_hash,
        "input_hash": context.input_hash,
        "cache_key": cache_key,
        "approx_prompt_chars": len(rendered.full_text),
        "target_utterance": unit.get("utterance_text", ""),
        "prior_context": _prior_context(rendered.user_text),
    }


def _response_row(
    response: ProviderResponse, raw_path: Path, common: dict[str, Any] | None = None, cache_key: str = ""
) -> dict[str, Any]:
    return {
        **(common or {}),
        "unit_id": response.unit_id,
        "task": response.task,
        "provider": response.provider,
        "prompt_hash": response.prompt_hash,
        "response_hash": response.response_hash,
        "cache_key": cache_key or response.cache_key,
        "cached": response.cached,
        "raw_response_path": str(raw_path),
    }


def _result_rows(
    result: StructuredCodingResult, response: ProviderResponse, common: dict[str, Any] | None = None
) -> list[dict[str, Any]]:
    common = common or {}
    if not result.labels:
        return [
            {
                **common,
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
            **common,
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
    write_jsonl_table(path, rows)


def _resolve(path_value: str | Path, repo_root: Path) -> Path:
    path = Path(path_value)
    return path if path.is_absolute() else repo_root / path


def _cache_path(config: dict[str, Any], repo_root: Path) -> Path:
    cache_config = config.get("cache") or {}
    cost_controls = config.get("cost_controls") or {}
    configured = cache_config.get("path") or cost_controls.get("cache_path") or "outputs/cache"
    return _resolve(str(configured), repo_root)


def _profiles_by_task(config: dict[str, Any], tasks: list[str]) -> dict[str, tuple[str, dict[str, Any], str, str]]:
    profiles = config.get("model_profiles") or {}
    task_configs = config.get("tasks") or {}
    result: dict[str, tuple[str, dict[str, Any], str, str]] = {}
    for task in tasks:
        profile_name = str(task_configs[task]["model_profile"])
        profile = dict(profiles[profile_name])
        provider_alias = str(profile.get("provider") or "none")
        model_alias = str(profile.get("model") or profile.get("model_alias") or profile_name)
        result[task] = (profile_name, profile, provider_alias, model_alias)
    return result


def _common_metadata(
    *,
    run_id: str,
    task: str,
    context: Any,
    rendered: Any,
    request: ProviderRequest,
    codebook_meta: dict[str, Any],
    schema_hash: str,
    model_profile_name: str,
    provider_alias: str,
    model_alias: str,
    temperature: float,
    max_output_tokens: int,
) -> dict[str, Any]:
    return {
        "run_id": run_id,
        "unit_id": context.unit_id,
        "dispute_id": context.dispute_id,
        "utterance_index": context.target_utterance_index,
        "task": task,
        "codebook_version": codebook_meta["codebook_version"],
        "codebook_hash": codebook_meta["codebook_hash"],
        "prompt_version": "v0.1.0",
        "prompt_hash": rendered.prompt_hash,
        "static_prefix_hash": rendered.static_prefix_hash,
        "schema_version": "v0.1.0",
        "schema_hash": schema_hash,
        "model_profile": model_profile_name,
        "provider": request.provider,
        "provider_alias": provider_alias,
        "model_alias": model_alias,
        "raw_model_name": model_alias,
        "temperature": temperature,
        "max_output_tokens": max_output_tokens,
        "input_hash": context.input_hash,
        "context_hash": context.context_hash,
    }


def _prompt_version(config: dict[str, Any]) -> str:
    prompt_version = config.get("prompt_version")
    return str(prompt_version or "v0.1.0")


def _prior_context(user_text: str) -> str:
    marker = "## Target Utterance"
    before = user_text.split(marker, 1)[0] if marker in user_text else user_text
    return before[-1000:].strip()
