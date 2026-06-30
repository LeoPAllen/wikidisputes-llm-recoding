from __future__ import annotations

import csv
import hashlib
import json
import zipfile
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
from xml.etree import ElementTree

from wikidisputes_coding.external_paths import ExternalPaths


SUPPORTED_SUFFIXES = {".csv", ".json", ".jsonl", ".ndjson", ".parquet", ".xlsx", ".md"}
HASH_CHUNK_SIZE = 1024 * 1024
MAX_FIELD_NAMES = 40
MAX_WALK_FILES = 5000
MAX_FULL_JSON_PARSE_BYTES = 10 * 1024 * 1024


@dataclass(frozen=True)
class InventoryTarget:
    label: str
    path: Path
    role: str
    glob_pattern: str | None = None


@dataclass
class FileInventory:
    source_label: str
    path: str
    relative_path: str
    file_size: int
    modified_time: str
    sha256: str
    detected_format: str
    role: str
    row_count: int | None = None
    top_level_length: int | None = None
    columns: list[str] | None = None
    top_level_keys: list[str] | None = None
    sample_field_names: list[str] | None = None
    note: str | None = None


def default_inventory_targets(paths: ExternalPaths) -> list[InventoryTarget]:
    codex_stuff = paths.codex_stuff_dir
    return [
        InventoryTarget("data", paths.data_dir, "candidate input"),
        InventoryTarget(
            "codex_data_inventory", codex_stuff / "data_inventory", "prior output"
        ),
        InventoryTarget(
            "codex_label_mapping",
            codex_stuff / "config" / "label_mapping.json",
            "prior output",
        ),
        InventoryTarget(
            "codex_docs", codex_stuff / "docs", "prior output", glob_pattern="*.md"
        ),
        InventoryTarget("funding_request", paths.funding_dir, "paper artifact"),
    ]


def build_inventory(targets: list[InventoryTarget]) -> dict[str, object]:
    files: list[FileInventory] = []
    missing_targets: list[dict[str, str]] = []

    for target in targets:
        matched_paths = list(_iter_target_files(target))
        if not matched_paths:
            missing_targets.append(
                {
                    "label": target.label,
                    "path": str(target.path),
                    "role": target.role,
                }
            )
            continue

        for file_path in matched_paths:
            files.append(summarize_file(file_path, target))

    return {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "file_count": len(files),
        "missing_targets": missing_targets,
        "files": [asdict(file_inventory) for file_inventory in files],
    }


def summarize_file(file_path: Path, target: InventoryTarget) -> FileInventory:
    stat = file_path.stat()
    detected_format = detect_format(file_path)
    summary = FileInventory(
        source_label=target.label,
        path=str(file_path),
        relative_path=_safe_relative_path(file_path, target.path),
        file_size=stat.st_size,
        modified_time=datetime.fromtimestamp(stat.st_mtime, timezone.utc).isoformat(),
        sha256=sha256_file(file_path),
        detected_format=detected_format,
        role=classify_role(file_path, target.role),
    )

    try:
        if detected_format == "csv":
            _summarize_csv(file_path, summary)
        elif detected_format == "json":
            _summarize_json(file_path, summary)
        elif detected_format == "jsonl":
            _summarize_jsonl(file_path, summary)
        elif detected_format == "xlsx":
            _summarize_xlsx(file_path, summary)
        elif detected_format == "parquet":
            _summarize_parquet(file_path, summary)
        elif detected_format == "markdown":
            summary.sample_field_names = []
            summary.note = "markdown content not sampled"
    except Exception as exc:  # pragma: no cover - defensive, format-dependent
        summary.note = f"metadata summary failed: {type(exc).__name__}"

    return summary


def detect_format(file_path: Path) -> str:
    suffix = file_path.suffix.lower()
    if suffix == ".csv":
        return "csv"
    if suffix == ".json":
        return "json"
    if suffix in {".jsonl", ".ndjson"}:
        return "jsonl"
    if suffix == ".xlsx":
        return "xlsx"
    if suffix == ".parquet":
        return "parquet"
    if suffix == ".md":
        return "markdown"
    return suffix.lstrip(".") or "unknown"


def classify_role(file_path: Path, default_role: str) -> str:
    parts = {part.lower() for part in file_path.parts}
    name = file_path.name.lower()
    if any(
        part in {"cache", ".cache", "__pycache__", ".pytest_cache", ".venv"}
        for part in parts
    ):
        return "ignored"
    if "funding_request" in parts:
        return "paper artifact"
    if "data_inventory" in parts or name == "label_mapping.json":
        return "prior output"
    if "data" in parts:
        return "candidate input"
    return default_role or "unknown"


def sha256_file(file_path: Path) -> str:
    digest = hashlib.sha256()
    with file_path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(HASH_CHUNK_SIZE), b""):
            digest.update(chunk)
    return digest.hexdigest()


def write_inventory_json(inventory: dict[str, object], output_path: Path) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(inventory, indent=2, sort_keys=True), encoding="utf-8")


def write_inventory_markdown(inventory: dict[str, object], output_path: Path) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    lines = [
        "# External Data Inventory",
        "",
        "Generated by `scripts/inventory_external_sources.py`.",
        "",
        f"- Generated at: `{inventory['generated_at']}`",
        f"- Files inventoried: `{inventory['file_count']}`",
        f"- Missing targets: `{len(inventory['missing_targets'])}`",
        "",
        "This file records metadata only. It does not copy raw corpus data or full text samples.",
        "",
        "## Missing Targets",
        "",
    ]

    missing_targets = inventory["missing_targets"]
    if missing_targets:
        for target in missing_targets:
            lines.append(f"- `{target['label']}`: `{target['path']}` ({target['role']})")
    else:
        lines.append("- None")

    lines.extend(
        [
            "",
            "## Files",
            "",
            "| Source | Relative path | Size | Modified UTC | SHA-256 | Format | Rows/Length | Fields | Role | Note |",
            "| --- | --- | ---: | --- | --- | --- | ---: | --- | --- | --- |",
        ]
    )

    for item in inventory["files"]:
        fields = item.get("columns") or item.get("top_level_keys") or item.get(
            "sample_field_names"
        ) or []
        lines.append(
            "| {source} | `{path}` | {size} | {modified} | `{sha}` | {fmt} | {rows} | {fields} | {role} | {note} |".format(
                source=_escape_table(str(item["source_label"])),
                path=_escape_table(str(item["relative_path"])),
                size=item["file_size"],
                modified=_escape_table(str(item["modified_time"])),
                sha=str(item["sha256"])[:12],
                fmt=_escape_table(str(item["detected_format"])),
                rows=item.get("row_count") or item.get("top_level_length") or "",
                fields=_escape_table(", ".join(fields[:MAX_FIELD_NAMES])),
                role=_escape_table(str(item["role"])),
                note=_escape_table(str(item.get("note") or "")),
            )
        )

    output_path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def _iter_target_files(target: InventoryTarget) -> list[Path]:
    if not target.path.exists():
        return []
    if target.path.is_file():
        return [target.path]
    pattern = target.glob_pattern or "**/*"
    files = [
        path
        for path in target.path.glob(pattern)
        if path.is_file() and _should_include_file(path)
    ]
    return sorted(files)[:MAX_WALK_FILES]


def _should_include_file(path: Path) -> bool:
    ignored_parts = {"__pycache__", ".git", ".venv", ".pytest_cache"}
    if any(part in ignored_parts for part in path.parts):
        return False
    return path.suffix.lower() in SUPPORTED_SUFFIXES


def _summarize_csv(file_path: Path, summary: FileInventory) -> None:
    with file_path.open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        columns = list(reader.fieldnames or [])
        row_count = sum(1 for _ in reader)
    summary.columns = columns
    summary.sample_field_names = columns[:MAX_FIELD_NAMES]
    summary.row_count = row_count


def _summarize_json(file_path: Path, summary: FileInventory) -> None:
    if file_path.stat().st_size > MAX_FULL_JSON_PARSE_BYTES:
        summary.note = "json payload not loaded because file exceeds safe parse limit"
        return

    with file_path.open("r", encoding="utf-8") as handle:
        payload = json.load(handle)
    if isinstance(payload, dict):
        keys = sorted(str(key) for key in payload.keys())
        summary.top_level_keys = keys[:MAX_FIELD_NAMES]
        summary.sample_field_names = keys[:MAX_FIELD_NAMES]
        summary.top_level_length = len(payload)
    elif isinstance(payload, list):
        summary.top_level_length = len(payload)
        field_names = _field_names_from_records(payload[:5])
        summary.sample_field_names = field_names
        summary.columns = field_names


def _summarize_jsonl(file_path: Path, summary: FileInventory) -> None:
    row_count = 0
    field_names: set[str] = set()
    with file_path.open("r", encoding="utf-8") as handle:
        for line in handle:
            if not line.strip():
                continue
            row_count += 1
            if len(field_names) < MAX_FIELD_NAMES:
                record = json.loads(line)
                if isinstance(record, dict):
                    field_names.update(str(key) for key in record.keys())
    summary.row_count = row_count
    summary.sample_field_names = sorted(field_names)[:MAX_FIELD_NAMES]
    summary.columns = summary.sample_field_names


def _summarize_xlsx(file_path: Path, summary: FileInventory) -> None:
    with zipfile.ZipFile(file_path) as workbook:
        shared_strings = _xlsx_shared_strings(workbook)
        sheet_names = [
            name
            for name in workbook.namelist()
            if name.startswith("xl/worksheets/sheet") and name.endswith(".xml")
        ]
        if not sheet_names:
            summary.note = "xlsx workbook has no worksheets"
            return
        xml = workbook.read(sheet_names[0])

    root = ElementTree.fromstring(xml)
    rows = root.findall(".//{*}sheetData/{*}row")
    summary.row_count = max(len(rows) - 1, 0)
    if rows:
        columns = _xlsx_row_values(rows[0], shared_strings)
        summary.columns = columns[:MAX_FIELD_NAMES]
        summary.sample_field_names = summary.columns


def _summarize_parquet(file_path: Path, summary: FileInventory) -> None:
    try:
        import pyarrow.parquet as pq  # type: ignore[import-not-found]
    except ImportError:
        summary.note = "pyarrow not installed; parquet schema not inspected"
        return

    metadata = pq.ParquetFile(file_path).metadata
    summary.row_count = metadata.num_rows
    columns = list(metadata.schema.names)
    summary.columns = columns[:MAX_FIELD_NAMES]
    summary.sample_field_names = summary.columns


def _xlsx_shared_strings(workbook: zipfile.ZipFile) -> list[str]:
    if "xl/sharedStrings.xml" not in workbook.namelist():
        return []
    root = ElementTree.fromstring(workbook.read("xl/sharedStrings.xml"))
    return ["".join(node.itertext()) for node in root.findall(".//{*}si")]


def _xlsx_row_values(row: ElementTree.Element, shared_strings: list[str]) -> list[str]:
    values: list[str] = []
    for cell in row.findall("{*}c"):
        value_node = cell.find("{*}v")
        if value_node is None or value_node.text is None:
            values.append("")
            continue
        value = value_node.text
        if cell.attrib.get("t") == "s":
            try:
                value = shared_strings[int(value)]
            except (IndexError, ValueError):
                pass
        values.append(value)
    return values


def _field_names_from_records(records: list[object]) -> list[str]:
    field_names: set[str] = set()
    for record in records:
        if isinstance(record, dict):
            field_names.update(str(key) for key in record.keys())
    return sorted(field_names)[:MAX_FIELD_NAMES]


def _safe_relative_path(file_path: Path, root_path: Path) -> str:
    try:
        root = root_path if root_path.is_dir() else root_path.parent
        return str(file_path.relative_to(root))
    except ValueError:
        return str(file_path)


def _escape_table(value: str) -> str:
    return value.replace("|", "\\|")
