from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from wikidisputes_coding.config import load_yaml_like, validate_config
from wikidisputes_coding.context import build_contexts, context_options_from_config
from wikidisputes_coding.manifest import build_run_id
from wikidisputes_coding.prompts import load_prompt_assets, render_prompt
from wikidisputes_coding.runner import _load_units, _resolve


@dataclass(frozen=True)
class CostEstimateArtifacts:
    run_id: str
    estimate_path: Path
    estimate: dict[str, Any]


def estimate_cost(
    *,
    config_path: Path,
    repo_root: Path | None = None,
    output_root: Path | None = None,
) -> CostEstimateArtifacts:
    repo_root = repo_root or Path.cwd()
    validation = validate_config(config_path, repo_root=repo_root)
    if not validation.ok:
        raise ValueError("; ".join(validation.errors))
    config = load_yaml_like(config_path)
    units = _load_units(_resolve(config["inputs"]["units_path"], repo_root))
    max_units = int((config.get("cost_controls") or {}).get("max_units", len(units)))
    units = units[:max_units]
    tasks = list((config.get("tasks") or {}).keys())
    run_id = build_run_id(config_path, "cost", len(units), tasks)
    contexts = {context.unit_id: context for context in build_contexts(units, context_options_from_config(config))}

    profiles = config.get("model_profiles") or {}
    task_configs = config.get("tasks") or {}
    rows: list[dict[str, Any]] = []
    total_input_tokens = 0
    total_output_tokens = 0
    for task in tasks:
        assets = load_prompt_assets(task=task, config=config, repo_root=repo_root)
        profile_name = str(task_configs[task]["model_profile"])
        profile = profiles[profile_name]
        max_output_tokens = int(profile.get("max_output_tokens", 0))
        input_tokens = 0
        static_prefix_tokens = 0
        for unit in units:
            rendered = render_prompt(task=task, context=contexts[unit["unit_id"]], assets=assets)
            input_tokens += _approx_tokens(rendered.full_text)
            static_prefix_tokens += _approx_tokens(rendered.static_prefix)
        output_tokens = len(units) * max_output_tokens
        total_input_tokens += input_tokens
        total_output_tokens += output_tokens
        estimated_cost = _estimated_cost_usd(profile, input_tokens, output_tokens)
        rows.append(
            {
                "task": task,
                "model_profile": profile_name,
                "provider": profile.get("provider", "none"),
                "model_alias": profile.get("model") or profile_name,
                "request_count": len(units),
                "approx_input_tokens": input_tokens,
                "max_output_tokens": output_tokens,
                "approx_total_tokens": input_tokens + output_tokens,
                "static_prefix_share": static_prefix_tokens / input_tokens if input_tokens else 0,
                "hypothetical_prompt_cache_savings_tokens": static_prefix_tokens,
                "batch_discount_scenario": "estimate only; assumes 50% discount if provider offers batch pricing",
                "estimated_cost_usd": estimated_cost,
            }
        )

    estimate = {
        "run_id": run_id,
        "config_path": str(config_path),
        "request_count": len(units) * len(tasks),
        "approx_input_tokens": total_input_tokens,
        "max_output_tokens": total_output_tokens,
        "approx_total_tokens": total_input_tokens + total_output_tokens,
        "estimated_cost_usd": sum(
            row["estimated_cost_usd"] for row in rows if row["estimated_cost_usd"] is not None
        )
        if any(row["estimated_cost_usd"] is not None for row in rows)
        else None,
        "tasks": rows,
        "api_enabled": False,
        "network_required": False,
        "cost_basis": "Approximate token counts; no provider API called.",
    }
    output_root = output_root or repo_root / "outputs/cost_estimates"
    estimate_path = output_root / run_id / "cost_estimate.json"
    estimate_path.parent.mkdir(parents=True, exist_ok=True)
    estimate_path.write_text(json.dumps(estimate, sort_keys=True, indent=2), encoding="utf-8")
    return CostEstimateArtifacts(run_id=run_id, estimate_path=estimate_path, estimate=estimate)


def _approx_tokens(text: str) -> int:
    return max(1, round(len(text) / 4)) if text else 0


def _estimated_cost_usd(profile: dict[str, Any], input_tokens: int, output_tokens: int) -> float | None:
    input_price = profile.get("input_cost_per_1m_tokens_usd")
    output_price = profile.get("output_cost_per_1m_tokens_usd")
    if input_price in {None, ""} or output_price in {None, ""}:
        return None
    return (input_tokens / 1_000_000 * float(input_price)) + (
        output_tokens / 1_000_000 * float(output_price)
    )
