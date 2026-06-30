from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


DEFAULT_PATHS_CONFIG = Path("configs/paths.local.yaml")
EXTERNAL_PATH_KEYS = {
    "external_project_root",
    "external_data_dir",
    "external_codex_stuff_dir",
    "external_funding_dir",
}
EXTERNAL_LIST_KEYS = {"external_paper_dirs"}


@dataclass(frozen=True)
class ExternalPaths:
    project_root: Path = Path("..")
    data_dir: Path = Path("../data")
    codex_stuff_dir: Path = Path("../CODEX_STUFF")
    funding_dir: Path = Path("../funding_request/EUR_20260613")


def load_external_paths(paths_config: Path = DEFAULT_PATHS_CONFIG) -> ExternalPaths:
    if not paths_config.exists():
        return ExternalPaths()

    values = read_external_path_values(paths_config)
    return ExternalPaths(
        project_root=values.get("external_project_root", ExternalPaths.project_root),
        data_dir=values.get("external_data_dir", ExternalPaths.data_dir),
        codex_stuff_dir=values.get(
            "external_codex_stuff_dir", ExternalPaths.codex_stuff_dir
        ),
        funding_dir=values.get("external_funding_dir", ExternalPaths.funding_dir),
    )


def read_external_paths(paths_config: Path) -> list[Path]:
    values = read_external_path_values(paths_config)
    paths = [values[key] for key in sorted(EXTERNAL_PATH_KEYS) if key in values]
    paths.extend(values.get("external_paper_dirs", []))
    return paths


def read_external_path_values(paths_config: Path) -> dict[str, Path | list[Path]]:
    values: dict[str, Path | list[Path]] = {}
    current_list_key: str | None = None

    for raw_line in paths_config.read_text(encoding="utf-8").splitlines():
        line = raw_line.split("#", 1)[0].rstrip()
        if not line.strip():
            continue

        stripped = line.strip()
        if stripped.startswith("- ") and current_list_key in EXTERNAL_LIST_KEYS:
            values.setdefault(current_list_key, [])
            list_value = values[current_list_key]
            if isinstance(list_value, list):
                list_value.append(Path(_strip_yaml_scalar(stripped[2:])))
            continue

        current_list_key = None
        if ":" not in stripped:
            continue

        key, value = stripped.split(":", 1)
        key = key.strip()
        value = value.strip()

        if key in EXTERNAL_LIST_KEYS:
            current_list_key = key
            values[key] = []
            continue

        if key in EXTERNAL_PATH_KEYS and value:
            values[key] = Path(_strip_yaml_scalar(value))

    return values


def strip_yaml_scalar(value: str) -> str:
    return _strip_yaml_scalar(value)


def resolve_configured_path(configured_path: Path) -> Path:
    if configured_path.is_absolute():
        return configured_path
    return configured_path.resolve()


def _strip_yaml_scalar(value: str) -> str:
    value = value.strip()
    if len(value) >= 2 and value[0] == value[-1] and value[0] in {"'", '"'}:
        return value[1:-1]
    return value
