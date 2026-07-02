from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from wikidisputes_coding.audit import codebook_manifest_metadata, sha256_file
from wikidisputes_coding.config import load_yaml_like, validate_config
from wikidisputes_coding.context import context_options_from_config, build_contexts
from wikidisputes_coding.io_utils import load_csv_rows, resolve_repo_path
from wikidisputes_coding.manifest import build_run_id, write_manifest
from wikidisputes_coding.prompts import load_prompt_assets, render_prompt
from wikidisputes_coding.providers.base import ProviderRequest
from wikidisputes_coding.runner import _common_metadata, _request_row
from wikidisputes_coding.tables import LLM_REQUESTS_JSONL, write_csv_mirror, write_jsonl_table


DEFAULT_BATCH_OUTPUT_ROOT = Path("outputs/batch_runs")


@dataclass(frozen=True)
class BatchArtifacts:
    run_id: str
    batch_dir: Path
    requests_jsonl_path: Path
    manifest_path: Path
    cost_estimate_path: Path
    llm_requests_path: Path


def prepare_batch(
    *,
    config_path: Path,
    task: str,
    repo_root: Path | None = None,
    output_root: Path | None = None,
) -> BatchArtifacts:
    repo_root = repo_root or Path.cwd()
    validation = validate_config(config_path, repo_root=repo_root)
    if not validation.ok:
        raise ValueError("; ".join(validation.errors))

    config = load_yaml_like(config_path)
    tasks = config.get("tasks") or {}
    if task not in tasks:
        raise ValueError(f"task not configured: {task}")

    units = _load_units(_resolve(config["inputs"]["units_path"], repo_root))
    max_units = int((config.get("cost_controls") or {}).get("max_units", len(units)))
    units = units[:max_units]
    run_id = build_run_id(config_path, "batch", len(units), [task])
    output_root = output_root or repo_root / DEFAULT_BATCH_OUTPUT_ROOT
    batch_dir = output_root / run_id
    batch_dir.mkdir(parents=True, exist_ok=True)

    model_profile_name = str(tasks[task]["model_profile"])
    model_profile = dict((config.get("model_profiles") or {})[model_profile_name])
    model_alias = str(model_profile.get("model") or model_profile_name)
    provider_alias = str(model_profile.get("provider") or "batch_offline")

    context_options = context_options_from_config(config)
    contexts = {context.unit_id: context for context in build_contexts(units, context_options)}
    prompt_assets = load_prompt_assets(task=task, config=config, repo_root=repo_root)
    codebook_meta = codebook_manifest_metadata(
        _resolve(config["codebook"]["manifest_path"], repo_root), repo_root
    )
    schema_hash = sha256_file(_resolve(config["schemas"][task], repo_root))
    temperature = float(model_profile.get("temperature", 0))
    max_output_tokens = int(model_profile.get("max_output_tokens", 0))

    request_rows: list[dict[str, Any]] = []
    batch_rows: list[dict[str, Any]] = []
    for unit in units:
        context = contexts[unit["unit_id"]]
        rendered = render_prompt(task=task, context=context, assets=prompt_assets)
        custom_id = build_custom_id(run_id, unit["unit_id"], task)
        request = ProviderRequest(
            provider=provider_alias,
            task=task,
            unit_id=unit["unit_id"],
            prompt=rendered.full_text,
            prompt_hash=rendered.prompt_hash,
            input_hash=context.input_hash,
            context_hash=context.context_hash,
            codebook_hash=str(codebook_meta["codebook_hash"]),
            schema_hash=schema_hash,
            model_profile=model_profile_name,
            model_alias=model_alias,
            temperature=temperature,
            max_output_tokens=max_output_tokens,
        )
        common = _common_metadata(
            run_id=run_id,
            task=task,
            context=context,
            rendered=rendered,
            request=request,
            codebook_meta=codebook_meta,
            schema_hash=schema_hash,
            model_profile_name=model_profile_name,
            provider_alias=provider_alias,
            model_alias=model_alias,
            temperature=temperature,
            max_output_tokens=max_output_tokens,
        )
        request_row = _request_row(unit, context, task, rendered, request, common, "")
        request_row.update(
            {
                "custom_id": custom_id,
                "model_profile": model_profile_name,
                "model_alias": model_alias,
            }
        )
        request_rows.append(request_row)
        batch_rows.append(
            {
                "custom_id": custom_id,
                "method": "POST",
                "url": "/v1/chat/completions",
                "body": {
                    "model": model_alias,
                    "messages": [
                        {"role": "system", "content": rendered.system_text},
                        {"role": "user", "content": rendered.user_text},
                    ],
                    "temperature": float(model_profile.get("temperature", 0)),
                    "max_tokens": max_output_tokens or None,
                    "response_format": {"type": "json_object"},
                    "metadata": {
                        "run_id": run_id,
                        "unit_id": unit["unit_id"],
                        "task": task,
                        "prompt_hash": rendered.prompt_hash,
                        "codebook_hash": codebook_meta["codebook_hash"],
                        "schema_hash": schema_hash,
                        "model_profile": model_profile_name,
                        "model_alias": model_alias,
                    },
                },
            }
        )

    requests_jsonl_path = batch_dir / f"{task}_requests.jsonl"
    _write_jsonl_rows(requests_jsonl_path, batch_rows)
    llm_requests_path = batch_dir / LLM_REQUESTS_JSONL
    write_jsonl_table(llm_requests_path, request_rows)
    write_csv_mirror(llm_requests_path, request_rows)

    manifest = {
        "run_id": run_id,
        "run_type": "offline_batch_preparation",
        "config_path": str(config_path),
        "provider": provider_alias,
        "task": task,
        "tasks": [task],
        "unit_count": len(units),
        "request_count": len(batch_rows),
        "batch_dir": str(batch_dir),
        "api_enabled": False,
        "network_required": False,
        "no_api": True,
        "submitted": False,
        "model_profile": model_profile_name,
        "model_alias": model_alias,
        "raw_model_name": model_alias,
        "temperature": temperature,
        "max_output_tokens": max_output_tokens,
        "codebook_version": codebook_meta["codebook_version"],
        "codebook_hash": codebook_meta["codebook_hash"],
        "schema_version": str(config.get("schema_version") or config.get("version") or ""),
        "schema_hash": schema_hash,
        "context_options": context_options.__dict__,
        "artifacts": {
            "requests_jsonl": str(requests_jsonl_path),
            "llm_requests": str(llm_requests_path),
        },
    }
    manifest_path = batch_dir / "batch_manifest.json"
    write_manifest(manifest_path, manifest)

    cost_estimate = _estimate_cost(request_rows, model_profile=model_profile_name, model_alias=model_alias)
    cost_estimate_path = batch_dir / "cost_estimate.json"
    write_manifest(cost_estimate_path, cost_estimate)

    return BatchArtifacts(
        run_id=run_id,
        batch_dir=batch_dir,
        requests_jsonl_path=requests_jsonl_path,
        manifest_path=manifest_path,
        cost_estimate_path=cost_estimate_path,
        llm_requests_path=llm_requests_path,
    )


def build_custom_id(run_id: str, unit_id: str, task: str) -> str:
    return f"{run_id}::{unit_id}::{task}"


def parse_custom_id(custom_id: str) -> tuple[str, str, str]:
    parts = custom_id.split("::")
    if len(parts) != 3 or not all(parts):
        raise ValueError(f"invalid custom_id: {custom_id}")
    return parts[0], parts[1], parts[2]


def _load_units(path: Path) -> list[dict[str, str]]:
    return load_csv_rows(path)


def _resolve(path_value: str | Path, repo_root: Path) -> Path:
    return resolve_repo_path(path_value, repo_root)


def _write_jsonl_rows(path: Path, rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as handle:
        for row in rows:
            handle.write(json.dumps(row, sort_keys=True) + "\n")


def _estimate_cost(
    request_rows: list[dict[str, Any]],
    *,
    model_profile: str,
    model_alias: str,
) -> dict[str, Any]:
    prompt_chars = sum(int(row["approx_prompt_chars"]) for row in request_rows)
    prompt_tokens = max(1, round(prompt_chars / 4)) if request_rows else 0
    return {
        "model_profile": model_profile,
        "model_alias": model_alias,
        "request_count": len(request_rows),
        "approx_prompt_chars": prompt_chars,
        "approx_prompt_tokens": prompt_tokens,
        "estimated_cost_eur": None,
        "cost_basis": "No provider pricing is applied in offline/no-submit mode.",
    }
