from __future__ import annotations

import csv
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from wikidisputes_coding.config import load_yaml_like, validate_config
from wikidisputes_coding.context import ContextOptions, approximate_token_count, build_contexts
from wikidisputes_coding.prompts import load_prompt_assets, render_prompt


DEFAULT_PRICING = {
    "deterministic_local_placeholder": {
        "input_per_1m_eur": 0.0,
        "output_per_1m_eur": 0.0,
        "batch_discount": 0.5,
        "cache_discount": 0.75,
        "estimated_output_tokens_per_request": 220,
    },
    "example_remote_small": {
        "input_per_1m_eur": 0.14,
        "output_per_1m_eur": 0.56,
        "batch_discount": 0.5,
        "cache_discount": 0.75,
        "estimated_output_tokens_per_request": 220,
    },
}


@dataclass(frozen=True)
class CostEstimate:
    config_path: Path
    blocked: bool
    report: dict[str, Any]


def estimate_cost_from_config(
    config_path: Path,
    *,
    repo_root: Path | None = None,
    pricing_path: Path | None = None,
    override_cost_limit: bool = False,
) -> CostEstimate:
    repo_root = repo_root or Path.cwd()
    validation = validate_config(config_path, repo_root=repo_root)
    if not validation.ok:
        raise ValueError("; ".join(validation.errors))
    config = load_yaml_like(config_path)
    pricing = _load_pricing(pricing_path, repo_root)
    units = _load_units(_resolve(config["inputs"]["units_path"], repo_root))
    max_units = int((config.get("cost_controls") or {}).get("max_units", len(units)))
    units = units[:max_units]
    contexts = {context.unit_id: context for context in build_contexts(units, ContextOptions(previous_n=3))}

    per_task: list[dict[str, Any]] = []
    total_input_tokens = 0
    total_static_prefix_tokens = 0
    total_output_tokens = 0
    total_cost = 0.0
    total_batch_cost = 0.0
    total_cached_cost = 0.0
    tasks = config.get("tasks") or {}
    profiles = config.get("model_profiles") or {}
    for task, task_config in tasks.items():
        profile_name = str(task_config.get("model_profile", ""))
        profile = profiles.get(profile_name) or {}
        model = str(profile.get("model", "deterministic_local_placeholder"))
        model_pricing = pricing.get(model) or DEFAULT_PRICING["example_remote_small"]
        assets = load_prompt_assets(task=task, config=config, repo_root=repo_root)
        task_input_tokens = 0
        task_static_tokens = 0
        for unit in units:
            rendered = render_prompt(task=task, context=contexts[unit["unit_id"]], assets=assets)
            task_input_tokens += approximate_token_count(rendered.full_text)
            task_static_tokens += approximate_token_count(rendered.static_prefix)
        output_tokens = int(model_pricing.get("estimated_output_tokens_per_request", 220)) * len(units)
        task_cost = _cost(
            task_input_tokens,
            output_tokens,
            model_pricing["input_per_1m_eur"],
            model_pricing["output_per_1m_eur"],
        )
        batch_discount = float(model_pricing.get("batch_discount", 0.5))
        cache_discount = float(model_pricing.get("cache_discount", 0.75))
        cached_input_tokens = task_input_tokens - int(task_static_tokens * cache_discount)
        cached_input_tokens = max(cached_input_tokens, 0)
        cached_cost = _cost(
            cached_input_tokens,
            output_tokens,
            model_pricing["input_per_1m_eur"],
            model_pricing["output_per_1m_eur"],
        )
        per_task.append(
            {
                "task": task,
                "model_profile": profile_name,
                "model": model,
                "request_count": len(units),
                "input_tokens": task_input_tokens,
                "static_prefix_tokens": task_static_tokens,
                "estimated_output_tokens": output_tokens,
                "estimated_cost_eur": task_cost,
                "batch_discount_estimated_cost_eur": task_cost * batch_discount,
                "static_prefix_cache_estimated_cost_eur": cached_cost,
                "static_prefix_cache_savings_eur": task_cost - cached_cost,
            }
        )
        total_input_tokens += task_input_tokens
        total_static_prefix_tokens += task_static_tokens
        total_output_tokens += output_tokens
        total_cost += task_cost
        total_batch_cost += task_cost * batch_discount
        total_cached_cost += cached_cost

    max_cost = (config.get("cost_controls") or {}).get("max_estimated_cost_eur")
    blocked = max_cost is not None and total_cost > float(max_cost) and not override_cost_limit
    report = {
        "config_path": str(config_path),
        "unit_count": len(units),
        "task_count": len(tasks),
        "request_count": len(units) * len(tasks),
        "input_tokens": total_input_tokens,
        "static_prefix_tokens": total_static_prefix_tokens,
        "estimated_output_tokens": total_output_tokens,
        "estimated_cost_eur": total_cost,
        "batch_discount_estimated_cost_eur": total_batch_cost,
        "batch_discount_note": "Estimate only; actual provider batch pricing may differ.",
        "static_prefix_cache_estimated_cost_eur": total_cached_cost,
        "static_prefix_cache_savings_eur": total_cost - total_cached_cost,
        "cache_savings_note": "Estimate assumes repeated static prefix tokens receive the configured cache discount.",
        "max_estimated_cost_eur": max_cost,
        "blocked": blocked,
        "per_task": per_task,
        "no_api_calls": True,
    }
    return CostEstimate(config_path=config_path, blocked=blocked, report=report)


def format_cost_estimate(estimate: CostEstimate) -> str:
    report = estimate.report
    lines = [
        f"config: {report['config_path']}",
        f"requests: {report['request_count']}",
        f"input_tokens: {report['input_tokens']}",
        f"estimated_output_tokens: {report['estimated_output_tokens']}",
        f"estimated_cost_eur: {report['estimated_cost_eur']:.6f}",
        f"batch_discount_estimated_cost_eur: {report['batch_discount_estimated_cost_eur']:.6f}",
        f"static_prefix_cache_savings_eur: {report['static_prefix_cache_savings_eur']:.6f}",
    ]
    if report["max_estimated_cost_eur"] is not None:
        lines.append(f"max_estimated_cost_eur: {report['max_estimated_cost_eur']}")
    for row in report["per_task"]:
        lines.append(
            "task: "
            f"{row['task']} profile={row['model_profile']} model={row['model']} "
            f"input_tokens={row['input_tokens']} output_tokens={row['estimated_output_tokens']} "
            f"estimated_cost_eur={row['estimated_cost_eur']:.6f}"
        )
    lines.append("status: blocked" if estimate.blocked else "status: ok")
    return "\n".join(lines)


def _load_units(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        return [{key: value or "" for key, value in row.items()} for row in csv.DictReader(handle)]


def _load_pricing(pricing_path: Path | None, repo_root: Path) -> dict[str, dict[str, float]]:
    if pricing_path is None:
        return DEFAULT_PRICING
    path = _resolve(pricing_path, repo_root)
    parsed = load_yaml_like(path)
    models = parsed.get("models") if isinstance(parsed, dict) else None
    if not isinstance(models, dict):
        raise ValueError("pricing config must contain models mapping")
    return {
        str(model): {str(key): float(value) for key, value in values.items()}
        for model, values in models.items()
        if isinstance(values, dict)
    }


def _cost(
    input_tokens: int,
    output_tokens: int,
    input_per_1m_eur: float,
    output_per_1m_eur: float,
) -> float:
    return (input_tokens / 1_000_000 * input_per_1m_eur) + (
        output_tokens / 1_000_000 * output_per_1m_eur
    )


def _resolve(path_value: str | Path, repo_root: Path) -> Path:
    path = Path(path_value)
    return path if path.is_absolute() else repo_root / path
