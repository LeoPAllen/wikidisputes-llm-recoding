from __future__ import annotations

from pathlib import Path
from typing import Any

from wikidisputes_coding.config import load_config


def pilot_guard_config(config_path: Path, task: str) -> dict[str, Any]:
    config = load_config(config_path)
    tasks = config.get("tasks") or {}
    if task not in tasks:
        raise ValueError(f"task not configured: {task}")
    profile_name = str(tasks[task].get("model_profile") or "")
    if not profile_name:
        raise ValueError(f"tasks.{task}.model_profile is required")
    profiles = config.get("model_profiles") or {}
    if profile_name not in profiles:
        raise ValueError(f"model profile not found: {profile_name}")
    profile = profiles[profile_name] or {}
    controls = config.get("cost_controls") or {}
    return {
        "task": task,
        "model_profile": profile_name,
        "provider": _required(profile, "provider", f"model_profiles.{profile_name}"),
        "model": _required(profile, "model", f"model_profiles.{profile_name}"),
        "enable_flag_env": _required(profile, "enable_flag_env", f"model_profiles.{profile_name}"),
        "key_env_var": _required(profile, "key_env_var", f"model_profiles.{profile_name}"),
        "max_output_tokens": int(profile.get("max_output_tokens") or 0),
        "cost_cap_eur": float(_required(controls, "max_estimated_cost_eur", "cost_controls")),
        "max_units": int(_required(controls, "max_units", "cost_controls")),
        "require_cache": bool(controls.get("require_cache") is True),
        "require_raw_response_logging": bool(controls.get("require_raw_response_logging") is True),
        "require_manifest": bool(controls.get("require_manifest") is True),
    }


def format_shell_assignments(values: dict[str, Any]) -> str:
    lines: list[str] = []
    for key in sorted(values):
        value = values[key]
        if isinstance(value, bool):
            rendered = "true" if value else "false"
        else:
            rendered = str(value)
        if "\n" in rendered:
            raise ValueError(f"cannot render multiline value for shell assignment: {key}")
        lines.append(f"{key}={rendered}")
    return "\n".join(lines)


def _required(mapping: dict[str, Any], key: str, prefix: str) -> Any:
    value = mapping.get(key)
    if value in {None, ""}:
        raise ValueError(f"{prefix}.{key} is required")
    return value
