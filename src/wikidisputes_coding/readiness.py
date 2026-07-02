from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from wikidisputes_coding.audit import codebook_manifest_metadata
from wikidisputes_coding.config import load_config, validate_config
from wikidisputes_coding.io_utils import resolve_repo_path


@dataclass(frozen=True)
class ReadinessReport:
    report: dict[str, Any]
    output_path: Path


def build_readiness_report(
    *,
    config_path: Path,
    repo_root: Path | None = None,
    output_path: Path | None = None,
) -> ReadinessReport:
    repo_root = repo_root or Path.cwd()
    validation = validate_config(config_path, repo_root=repo_root)
    codebook_status = _codebook_hash_status(config_path, repo_root)
    output_path = output_path or repo_root / "outputs/readiness/readiness_report.json"
    report = {
        "config_path": str(config_path),
        "config_valid": validation.ok,
        "config_errors": validation.errors,
        "config_warnings": validation.warnings,
        "codebook_hash_status": codebook_status,
        "no_api_smoke_available": (repo_root / "scripts/smoke_no_api.sh").exists(),
        "provider_live_execution_enabled": False,
        "batch_submission_enabled": False,
        "cost_estimator_available": True,
        "validation_available": True,
        "adjudication_available": True,
        "sequence_features_available": True,
        "remaining_manual_requirements": [
            "Review codebook, prompt, schema, and model-profile versions before advisor-facing runs.",
            "Use human-coded theory labels before paper analyses; WikiTactics labels are bridge signals only.",
            "Review current provider pricing and obtain explicit authorization before any guarded API pilot.",
            "Keep full-corpus data and generated bulk outputs out of git.",
        ],
    }
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(report, sort_keys=True, indent=2), encoding="utf-8")
    return ReadinessReport(report=report, output_path=output_path)


def _codebook_hash_status(config_path: Path, repo_root: Path) -> dict[str, Any]:
    try:
        config = load_config(config_path)
        manifest_path = resolve_repo_path(config["codebook"]["manifest_path"], repo_root)
        meta = codebook_manifest_metadata(manifest_path, repo_root)
        return {
            "status": "match" if meta["codebook_hash_matches_manifest"] else "mismatch",
            "computed_hash": meta["codebook_hash"],
            "manifest_hash": meta["codebook_manifest_current_hash"],
            "manifest_path": str(manifest_path),
        }
    except Exception as exc:  # noqa: BLE001 - report should capture readiness failures.
        return {
            "status": "unavailable",
            "detail": f"{type(exc).__name__}: {exc}",
        }
