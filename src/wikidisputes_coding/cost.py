from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from wikidisputes_coding.config import load_yaml_like, validate_config
from wikidisputes_coding.context import (
    approximate_token_count,
    build_contexts,
    context_options_from_config,
)
from wikidisputes_coding.io_utils import load_csv_rows, resolve_repo_path
from wikidisputes_coding.manifest import build_run_id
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
        "input_per_1m_eur": 0.0,
        "output_per_1m_eur": 0.0,
        "batch_discount": 0.5,
        "cache_discount": 0.75,
        "estimated_output_tokens_per_request": 220,
    },
}


@dataclass(frozen=True)
class CostEstimateArtifacts:
    run_id: str
    estimate_path: Path
    estimate: dict[str, Any]
    blocked: bool = False


def estimate_cost(
    *,
    config_path: Path,
    repo_root: Path | None = None,
    output_root: Path | None = None,
    pricing_path: Path | None = None,
    override_cost_limit: bool = False,
) -> CostEstimateArtifacts:
    repo_root = repo_root or Path.cwd()
    validation = validate_config(config_path, repo_root=repo_root)
    if not validation.ok:
        raise ValueError("; ".join(validation.errors))
    config = load_yaml_like(config_path)
    pricing = _load_pricing(pricing_path, repo_root)
    units = load_csv_rows(resolve_repo_path(config["inputs"]["units_path"], repo_root))
    max_units = int((config.get("cost_controls") or {}).get("max_units", len(units)))
    units = units[:max_units]
    tasks = list((config.get("tasks") or {}).keys())
    run_id = build_run_id(config_path, "cost", len(units), tasks)
    contexts = {
        context.unit_id: context
        for context in build_contexts(units, context_options_from_config(config))
    }

    profiles = config.get("model_profiles") or {}
    task_configs = config.get("tasks") or {}
    rows: list[dict[str, Any]] = []
    total_input_tokens = 0
    total_static_prefix_tokens = 0
    total_output_tokens = 0
    total_cost = 0.0
    total_batch_cost = 0.0
    total_cached_cost = 0.0

    for task in tasks:
        assets = load_prompt_assets(task=task, config=config, repo_root=repo_root)
        profile_name = str(task_configs[task]["model_profile"])
        profile = dict(profiles[profile_name])
        model_alias = str(profile.get("model") or profile_name)
        model_pricing = _pricing_for_model(model_alias, profile, pricing)
        input_tokens = 0
        static_prefix_tokens = 0
        for unit in units:
            rendered = render_prompt(task=task, context=contexts[unit["unit_id"]], assets=assets)
            input_tokens += approximate_token_count(rendered.full_text)
            static_prefix_tokens += approximate_token_count(rendered.static_prefix)
        output_tokens = int(
            model_pricing.get("estimated_output_tokens_per_request")
            or profile.get("max_output_tokens")
            or 0
        ) * len(units)
        task_cost = _cost(
            input_tokens,
            output_tokens,
            float(model_pricing["input_per_1m_eur"]),
            float(model_pricing["output_per_1m_eur"]),
        )
        batch_discount = float(model_pricing.get("batch_discount", 1.0))
        cache_discount = float(model_pricing.get("cache_discount", 0.0))
        cached_input_tokens = max(input_tokens - int(static_prefix_tokens * cache_discount), 0)
        cached_cost = _cost(
            cached_input_tokens,
            output_tokens,
            float(model_pricing["input_per_1m_eur"]),
            float(model_pricing["output_per_1m_eur"]),
        )
        rows.append(
            {
                "task": task,
                "model_profile": profile_name,
                "provider": profile.get("provider", "none"),
                "model_alias": model_alias,
                "request_count": len(units),
                "approx_input_tokens": input_tokens,
                "static_prefix_tokens": static_prefix_tokens,
                "estimated_output_tokens": output_tokens,
                "approx_total_tokens": input_tokens + output_tokens,
                "static_prefix_share": static_prefix_tokens / input_tokens if input_tokens else 0,
                "estimated_cost_eur": task_cost,
                "batch_discount": batch_discount,
                "batch_discount_estimated_cost_eur": task_cost * batch_discount,
                "cache_discount": cache_discount,
                "static_prefix_cache_estimated_cost_eur": cached_cost,
                "static_prefix_cache_savings_eur": task_cost - cached_cost,
            }
        )
        total_input_tokens += input_tokens
        total_static_prefix_tokens += static_prefix_tokens
        total_output_tokens += output_tokens
        total_cost += task_cost
        total_batch_cost += task_cost * batch_discount
        total_cached_cost += cached_cost

    max_cost = _max_cost_eur(config)
    blocked = max_cost is not None and total_cost > max_cost and not override_cost_limit
    estimate = {
        "run_id": run_id,
        "config_path": str(config_path),
        "pricing_path": str(pricing_path) if pricing_path else "",
        "unit_count": len(units),
        "task_count": len(tasks),
        "request_count": len(units) * len(tasks),
        "approx_input_tokens": total_input_tokens,
        "static_prefix_tokens": total_static_prefix_tokens,
        "estimated_output_tokens": total_output_tokens,
        "approx_total_tokens": total_input_tokens + total_output_tokens,
        "estimated_cost_eur": total_cost,
        "batch_discount_estimated_cost_eur": total_batch_cost,
        "batch_discount_note": "Estimate only; actual provider batch pricing may differ.",
        "static_prefix_cache_estimated_cost_eur": total_cached_cost,
        "static_prefix_cache_savings_eur": total_cost - total_cached_cost,
        "cache_savings_note": "Estimate assumes repeated static-prefix tokens receive the configured cache discount.",
        "max_estimated_cost_eur": max_cost,
        "blocked": blocked,
        "override_cost_limit": override_cost_limit,
        "tasks": rows,
        "per_task": rows,
        "api_enabled": False,
        "network_required": False,
        "no_api_calls": True,
        "cost_basis": "Approximate token counts; no provider API called; EUR values are estimates.",
    }
    output_root = output_root or repo_root / "outputs/cost_estimates"
    estimate_path = output_root / run_id / "cost_estimate.json"
    estimate_path.parent.mkdir(parents=True, exist_ok=True)
    estimate_path.write_text(json.dumps(estimate, sort_keys=True, indent=2), encoding="utf-8")
    return CostEstimateArtifacts(
        run_id=run_id,
        estimate_path=estimate_path,
        estimate=estimate,
        blocked=blocked,
    )


def format_cost_estimate(artifacts: CostEstimateArtifacts) -> str:
    estimate = artifacts.estimate
    lines = [
        f"run_id: {artifacts.run_id}",
        f"cost_estimate: {artifacts.estimate_path}",
        f"request_count: {estimate['request_count']}",
        f"approx_input_tokens: {estimate['approx_input_tokens']}",
        f"estimated_output_tokens: {estimate['estimated_output_tokens']}",
        f"approx_total_tokens: {estimate['approx_total_tokens']}",
        f"estimated_cost_eur: {estimate['estimated_cost_eur']:.6f}",
        f"batch_discount_estimated_cost_eur: {estimate['batch_discount_estimated_cost_eur']:.6f}",
        f"static_prefix_cache_savings_eur: {estimate['static_prefix_cache_savings_eur']:.6f}",
    ]
    if estimate["max_estimated_cost_eur"] is not None:
        lines.append(f"max_estimated_cost_eur: {estimate['max_estimated_cost_eur']}")
    for row in estimate["per_task"]:
        lines.append(
            "task: "
            f"{row['task']} profile={row['model_profile']} model={row['model_alias']} "
            f"input_tokens={row['approx_input_tokens']} "
            f"output_tokens={row['estimated_output_tokens']} "
            f"estimated_cost_eur={row['estimated_cost_eur']:.6f}"
        )
    lines.append("status: blocked" if artifacts.blocked else "status: ok")
    return "\n".join(lines)


def _load_pricing(pricing_path: Path | None, repo_root: Path) -> dict[str, dict[str, Any]]:
    if pricing_path is None:
        return DEFAULT_PRICING
    path = resolve_repo_path(pricing_path, repo_root)
    parsed = load_yaml_like(path)
    models = parsed.get("models") if isinstance(parsed, dict) else None
    if not isinstance(models, dict):
        raise ValueError("pricing config must contain models mapping")
    return {
        str(model): dict(values)
        for model, values in models.items()
        if isinstance(values, dict)
    }


def _pricing_for_model(
    model_alias: str, profile: dict[str, Any], pricing: dict[str, dict[str, Any]]
) -> dict[str, Any]:
    base = dict(DEFAULT_PRICING.get(model_alias) or DEFAULT_PRICING["example_remote_small"])
    base.update(pricing.get(model_alias) or {})
    for key in (
        "input_per_1m_eur",
        "output_per_1m_eur",
        "batch_discount",
        "cache_discount",
        "estimated_output_tokens_per_request",
    ):
        if key in profile:
            base[key] = profile[key]
    return base


def _max_cost_eur(config: dict[str, Any]) -> float | None:
    controls = config.get("cost_controls") or {}
    if controls.get("max_estimated_cost_eur") not in {None, ""}:
        return float(controls["max_estimated_cost_eur"])
    if controls.get("max_estimated_cost_usd") not in {None, ""}:
        return float(controls["max_estimated_cost_usd"])
    return None


def _cost(
    input_tokens: int,
    output_tokens: int,
    input_per_1m_eur: float,
    output_per_1m_eur: float,
) -> float:
    return (input_tokens / 1_000_000 * input_per_1m_eur) + (
        output_tokens / 1_000_000 * output_per_1m_eur
    )
