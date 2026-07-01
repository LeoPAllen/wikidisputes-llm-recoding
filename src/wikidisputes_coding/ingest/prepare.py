from __future__ import annotations

import shutil
from pathlib import Path
from typing import Any

from wikidisputes_coding.config import load_yaml_like, validate_config
from wikidisputes_coding.external_paths import load_external_paths
from wikidisputes_coding.ingest import (
    CODING_UNIT_COLUMNS,
    IngestResult,
    infer_source_dataset,
    read_csv_rows,
    write_ingest_result,
    write_table,
)
from wikidisputes_coding.ingest.prior_outputs import ingest_prior_output
from wikidisputes_coding.ingest.wikidisputes import ingest_wikidisputes
from wikidisputes_coding.ingest.wikitactics import ingest_wikitactics


KNOWN_SOURCE_FILENAMES = [
    "escalated.json",
    "not_escalated.json",
    "escalated_conversations_df.csv",
    "non_escalated_conversations_df.csv",
    "wikitactics.json",
    "wikitactics_df_full_clean.csv",
    "process_wikitactics_df.csv",
]


def prepare_coding_units_from_config(
    config_path: Path,
    *,
    repo_root: Path | None = None,
) -> tuple[Path, Path, IngestResult]:
    repo_root = repo_root or Path.cwd()
    validation = validate_config(config_path, repo_root=repo_root)
    if not validation.ok:
        raise ValueError("; ".join(validation.errors))

    config = load_yaml_like(config_path)
    output_dir = _resolve_output_dir(config, repo_root)
    source_paths = _source_paths_from_config(config, repo_root)

    if source_paths:
        result = IngestResult()
        for source_path in source_paths:
            result.extend(ingest_source(source_path, repo_root=repo_root))
        units_path, gold_path = write_ingest_result(result, output_dir)
        return units_path, gold_path, result

    return _write_configured_units_fallback(config, repo_root, output_dir)


def ingest_source(path: Path, repo_root: Path | None = None) -> IngestResult:
    name = path.name.lower()
    if name in {
        "escalated.json",
        "not_escalated.json",
        "escalated_conversations_df.csv",
        "non_escalated_conversations_df.csv",
    }:
        return ingest_wikidisputes(path, repo_root=repo_root)
    if name in {"wikitactics.json", "wikitactics_df_full_clean.csv"}:
        return ingest_wikitactics(path, repo_root=repo_root)
    if name == "process_wikitactics_df.csv":
        return ingest_prior_output(path, repo_root=repo_root)
    return IngestResult(warnings=[f"unsupported source file: {path}"])


def _source_paths_from_config(config: dict[str, Any], repo_root: Path) -> list[Path]:
    ingest_config = config.get("ingest") or {}
    if isinstance(ingest_config, dict):
        explicit_paths = ingest_config.get("source_paths")
        if isinstance(explicit_paths, list):
            return [_resolve_path(path_value, repo_root) for path_value in explicit_paths]

        scan_known_sources = ingest_config.get("scan_known_sources", False)
        if scan_known_sources is True:
            return _existing_known_sources(config, repo_root)

    return []


def _existing_known_sources(config: dict[str, Any], repo_root: Path) -> list[Path]:
    inputs = config.get("inputs") or {}
    paths_config = _resolve_path(str(inputs.get("paths_config", "")), repo_root)
    external_paths = load_external_paths(paths_config)
    data_dir = _resolve_path(external_paths.data_dir, repo_root)
    return [data_dir / filename for filename in KNOWN_SOURCE_FILENAMES if (data_dir / filename).exists()]


def _write_configured_units_fallback(
    config: dict[str, Any], repo_root: Path, output_dir: Path
) -> tuple[Path, Path, IngestResult]:
    inputs = config.get("inputs") or {}
    units_input = _resolve_path(str(inputs["units_path"]), repo_root)
    gold_input = _resolve_path(str(inputs["gold_path"]), repo_root)
    units_output = output_dir / "coding_units.csv"
    gold_output = output_dir / "gold_labels_long.csv"

    rows = [{column: row.get(column, "") for column in CODING_UNIT_COLUMNS} for _, row in read_csv_rows(units_input)]
    write_table(units_output, CODING_UNIT_COLUMNS, rows)
    if gold_input.exists():
        gold_output.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(gold_input, gold_output)
    else:
        write_table(gold_output, [], [])

    result = IngestResult(coding_units=rows)
    result.warnings.append("no ingest.source_paths configured; copied configured units_path")
    return units_output, gold_output, result


def _resolve_output_dir(config: dict[str, Any], repo_root: Path) -> Path:
    ingest_config = config.get("ingest") or {}
    output_value = "data/interim"
    if isinstance(ingest_config, dict) and ingest_config.get("output_dir"):
        output_value = str(ingest_config["output_dir"])
    output_dir = _resolve_path(output_value, repo_root)
    _ensure_allowed_output_dir(output_dir, repo_root)
    return output_dir


def _ensure_allowed_output_dir(output_dir: Path, repo_root: Path) -> None:
    resolved = output_dir.resolve()
    root = repo_root.resolve()
    try:
        relative = resolved.relative_to(root)
    except ValueError as exc:
        raise ValueError(f"output_dir must be inside repo: {output_dir}") from exc
    allowed = (Path("data/interim"), Path("data/processed"))
    if not any(relative == path or relative.is_relative_to(path) for path in allowed):
        raise ValueError("output_dir must be inside data/interim or data/processed")


def _resolve_path(path_value: str | Path, repo_root: Path) -> Path:
    path = Path(path_value)
    return path if path.is_absolute() else repo_root / path
