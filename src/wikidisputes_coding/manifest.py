from __future__ import annotations

import hashlib
import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any


def build_run_id(
    config_path: Path,
    provider: str,
    unit_count: int,
    tasks: list[str],
    *,
    unique: bool = True,
) -> str:
    config_hash = hashlib.sha256(config_path.read_bytes()).hexdigest()[:10]
    payload = "|".join([str(config_path), provider, str(unit_count), ",".join(tasks), config_hash])
    digest = hashlib.sha256(payload.encode("utf-8")).hexdigest()[:8]
    if not unique:
        return f"{provider}_{digest}"
    timestamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%S%fZ")
    return f"{provider}_{timestamp}_{digest}"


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
        "no_api": True,
        "network_required": False,
        "storage_format": "jsonl",
    }
