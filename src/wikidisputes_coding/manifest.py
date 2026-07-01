from __future__ import annotations

import hashlib
import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any


def build_run_id(config_path: Path, provider: str, unit_count: int, tasks: list[str]) -> str:
    payload = "|".join([str(config_path), provider, str(unit_count), ",".join(tasks)])
    digest = hashlib.sha256(payload.encode("utf-8")).hexdigest()[:12]
    return f"{provider}_{digest}"


def write_manifest(path: Path, manifest: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(manifest, sort_keys=True, indent=2), encoding="utf-8")


def base_manifest(
    *,
    run_id: str,
    config_path: Path,
    provider: str,
    tasks: list[str],
    unit_count: int,
    output_dir: Path,
) -> dict[str, Any]:
    return {
        "run_id": run_id,
        "run_type": "offline_mock_coding",
        "created_at": datetime.now(UTC).isoformat(),
        "config_path": str(config_path),
        "provider": provider,
        "tasks": tasks,
        "unit_count": unit_count,
        "output_dir": str(output_dir),
        "api_enabled": False,
        "network_required": False,
        "storage_format": "jsonl_fallback_with_parquet_extension",
    }
