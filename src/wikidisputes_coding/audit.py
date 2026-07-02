from __future__ import annotations

import hashlib
import subprocess
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import yaml


def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def utc_timestamp() -> str:
    return datetime.now(UTC).replace(microsecond=0).isoformat()


def git_commit(repo_root: Path) -> str:
    try:
        result = subprocess.run(
            ["git", "rev-parse", "HEAD"],
            cwd=repo_root,
            check=True,
            capture_output=True,
            text=True,
        )
    except Exception:  # noqa: BLE001 - manifests should still write outside git.
        return ""
    return result.stdout.strip()


def compute_codebook_hash(manifest_path: Path, repo_root: Path | None = None) -> str:
    repo_root = repo_root or manifest_path.parent.parent
    payload = yaml.safe_load(manifest_path.read_text(encoding="utf-8")) or {}
    paths = payload.get("hash_scope") or []
    if not isinstance(paths, list) or not paths:
        raise ValueError("codebook manifest hash_scope must be a non-empty list")

    digest = hashlib.sha256()
    for item in paths:
        relative = Path(str(item))
        file_path = relative if relative.is_absolute() else repo_root / relative
        digest.update(file_path.read_bytes())
    return digest.hexdigest()


def codebook_manifest_metadata(manifest_path: Path, repo_root: Path) -> dict[str, Any]:
    payload = yaml.safe_load(manifest_path.read_text(encoding="utf-8")) or {}
    computed = compute_codebook_hash(manifest_path, repo_root)
    expected = str(payload.get("current_hash") or "")
    return {
        "codebook_version": str(payload.get("current_version") or ""),
        "codebook_hash": computed,
        "codebook_manifest_path": str(manifest_path),
        "codebook_manifest_hash": sha256_file(manifest_path),
        "codebook_manifest_current_hash": expected,
        "codebook_hash_matches_manifest": (not expected) or expected == computed,
    }


def file_metadata(path: Path) -> dict[str, str]:
    return {"path": str(path), "sha256": sha256_file(path)}
