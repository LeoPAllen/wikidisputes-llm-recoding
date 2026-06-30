from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any


SECRET_KEY_FRAGMENTS = (
    "api_key",
    "apikey",
    "secret",
    "token",
    "authorization",
    "bearer",
)


@dataclass
class ConfigValidationResult:
    config_path: Path
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return not self.errors


def load_yaml_like(path: Path) -> dict[str, Any]:
    lines = path.read_text(encoding="utf-8").splitlines()
    root: dict[str, Any] = {}
    stack: list[tuple[int, Any]] = [(-1, root)]

    for raw_line in lines:
        line = raw_line.split("#", 1)[0].rstrip()
        if not line.strip():
            continue

        indent = len(line) - len(line.lstrip(" "))
        stripped = line.strip()

        while stack and indent <= stack[-1][0]:
            stack.pop()
        parent = stack[-1][1]

        if stripped.startswith("- "):
            if not isinstance(parent, list):
                raise ValueError(f"list item without list parent: {raw_line}")
            parent.append(_parse_scalar(stripped[2:]))
            continue

        if ":" not in stripped:
            raise ValueError(f"unsupported config line: {raw_line}")

        key, raw_value = stripped.split(":", 1)
        key = key.strip()
        raw_value = raw_value.strip()

        if raw_value:
            value = _parse_scalar(raw_value)
            _assign(parent, key, value)
            continue

        next_container: list[Any] | dict[str, Any]
        next_container = _next_container(lines, raw_line)
        _assign(parent, key, next_container)
        stack.append((indent, next_container))

    return root


def validate_config(config_path: Path, repo_root: Path | None = None) -> ConfigValidationResult:
    repo_root = repo_root or Path.cwd()
    result = ConfigValidationResult(config_path=config_path)

    if not config_path.exists():
        result.errors.append(f"config not found: {config_path}")
        return result

    try:
        config = load_yaml_like(config_path)
    except ValueError as exc:
        result.errors.append(f"could not parse config: {exc}")
        return result

    _validate_no_secret_values(config, result)
    _validate_write_policy(config, result)
    _validate_inputs(config, repo_root, result)
    _validate_codebook(config, repo_root, result)
    _validate_schemas(config, repo_root, result)
    _validate_prompt_files(config, repo_root, result)
    _validate_tasks_and_profiles(config, result)
    _validate_cost_controls(config, result)
    return result


def format_validation_result(result: ConfigValidationResult) -> str:
    lines = [f"config: {result.config_path}"]
    for warning in result.warnings:
        lines.append(f"warning: {warning}")
    for error in result.errors:
        lines.append(f"error: {error}")
    lines.append("status: ok" if result.ok else "status: failed")
    return "\n".join(lines)


def _assign(parent: Any, key: str, value: Any) -> None:
    if not isinstance(parent, dict):
        raise ValueError(f"cannot assign key {key!r} under list parent")
    parent[key] = value


def _next_container(lines: list[str], current_raw_line: str) -> list[Any] | dict[str, Any]:
    current_index = lines.index(current_raw_line)
    current_indent = len(current_raw_line) - len(current_raw_line.lstrip(" "))
    for next_raw in lines[current_index + 1 :]:
        next_line = next_raw.split("#", 1)[0].rstrip()
        if not next_line.strip():
            continue
        next_indent = len(next_line) - len(next_line.lstrip(" "))
        if next_indent <= current_indent:
            return {}
        return [] if next_line.strip().startswith("- ") else {}
    return {}


def _parse_scalar(value: str) -> Any:
    value = value.strip()
    if value == "[]":
        return []
    if value.startswith("[") and value.endswith("]"):
        inner = value[1:-1].strip()
        if not inner:
            return []
        return [_parse_scalar(part.strip()) for part in inner.split(",")]
    if len(value) >= 2 and value[0] == value[-1] and value[0] in {"'", '"'}:
        return value[1:-1]
    if value.lower() == "true":
        return True
    if value.lower() == "false":
        return False
    if value.lower() in {"null", "none"}:
        return None
    try:
        if "." in value:
            return float(value)
        return int(value)
    except ValueError:
        return value


def _resolve(path_value: str | Path, repo_root: Path) -> Path:
    path = Path(path_value)
    return path if path.is_absolute() else repo_root / path


def _validate_no_secret_values(value: Any, result: ConfigValidationResult, prefix: str = "") -> None:
    if isinstance(value, dict):
        for key, nested in value.items():
            key_path = f"{prefix}.{key}" if prefix else str(key)
            lower_key = str(key).lower()
            if any(fragment in lower_key for fragment in SECRET_KEY_FRAGMENTS):
                result.errors.append(f"secret-like key is not allowed in config: {key_path}")
            _validate_no_secret_values(nested, result, key_path)
    elif isinstance(value, list):
        for index, nested in enumerate(value):
            _validate_no_secret_values(nested, result, f"{prefix}[{index}]")


def _validate_write_policy(config: dict[str, Any], result: ConfigValidationResult) -> None:
    write_policy = config.get("write_policy") or {}
    if not isinstance(write_policy, dict):
        result.errors.append("write_policy must be a mapping")
        return
    if write_policy.get("allow_writes_outside_repo", False) is not False:
        result.errors.append("write_policy.allow_writes_outside_repo must be false")


def _validate_inputs(config: dict[str, Any], repo_root: Path, result: ConfigValidationResult) -> None:
    inputs = config.get("inputs") or {}
    if not isinstance(inputs, dict):
        result.errors.append("inputs must be a mapping")
        return
    for key in ("units_path", "gold_path", "source_files_config", "paths_config"):
        if key not in inputs:
            result.errors.append(f"inputs.{key} is required")
            continue
        path = _resolve(str(inputs[key]), repo_root)
        if not path.exists():
            result.errors.append(f"configured input does not exist: {inputs[key]}")


def _validate_codebook(config: dict[str, Any], repo_root: Path, result: ConfigValidationResult) -> None:
    codebook = config.get("codebook") or {}
    if not isinstance(codebook, dict):
        result.errors.append("codebook must be a mapping")
        return
    if not codebook.get("version"):
        result.errors.append("codebook.version is required")
    manifest_path = codebook.get("manifest_path")
    if not manifest_path or not _resolve(str(manifest_path), repo_root).exists():
        result.errors.append(f"codebook manifest does not exist: {manifest_path}")
    files = codebook.get("files")
    if not isinstance(files, list) or not files:
        result.errors.append("codebook.files must list versioned codebook files")
        return
    for file_path in files:
        if not _resolve(str(file_path), repo_root).exists():
            result.errors.append(f"codebook file does not exist: {file_path}")


def _validate_schemas(config: dict[str, Any], repo_root: Path, result: ConfigValidationResult) -> None:
    schemas = config.get("schemas")
    if not isinstance(schemas, dict) or not schemas:
        result.errors.append("schemas must be a non-empty mapping")
        return
    for schema_name, schema_path in schemas.items():
        if not _resolve(str(schema_path), repo_root).exists():
            result.errors.append(f"schema file does not exist for {schema_name}: {schema_path}")


def _validate_prompt_files(config: dict[str, Any], repo_root: Path, result: ConfigValidationResult) -> None:
    prompt_files = config.get("prompt_files", [])
    if prompt_files is None:
        return
    if not isinstance(prompt_files, list):
        result.errors.append("prompt_files must be a list")
        return
    for prompt_file in prompt_files:
        if not _resolve(str(prompt_file), repo_root).exists():
            result.errors.append(f"prompt file does not exist: {prompt_file}")


def _validate_tasks_and_profiles(config: dict[str, Any], result: ConfigValidationResult) -> None:
    tasks = config.get("tasks")
    profiles = config.get("model_profiles")
    if not isinstance(tasks, dict) or not tasks:
        result.errors.append("tasks must be a non-empty mapping")
        return
    if not isinstance(profiles, dict) or not profiles:
        result.errors.append("model_profiles must be a non-empty mapping")
        return
    for task_name, task_config in tasks.items():
        if not isinstance(task_config, dict):
            result.errors.append(f"tasks.{task_name} must be a mapping")
            continue
        profile_name = task_config.get("model_profile")
        if not profile_name:
            result.errors.append(f"tasks.{task_name}.model_profile is required")
        elif profile_name not in profiles:
            result.errors.append(f"tasks.{task_name}.model_profile not found: {profile_name}")


def _validate_cost_controls(config: dict[str, Any], result: ConfigValidationResult) -> None:
    cost_controls = config.get("cost_controls")
    if not isinstance(cost_controls, dict) or not cost_controls:
        result.errors.append("cost_controls must be present")
