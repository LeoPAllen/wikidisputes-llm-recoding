from __future__ import annotations

import os
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[1]
SCRIPT_PATH = REPO_ROOT / "scripts/smoke_tiny_real_no_api.sh"


def test_tiny_real_smoke_script_exists_and_is_executable():
    assert SCRIPT_PATH.exists()
    assert os.access(SCRIPT_PATH, os.X_OK)


def test_tiny_real_smoke_script_runs_expected_guarded_steps():
    text = SCRIPT_PATH.read_text(encoding="utf-8")

    assert "configs/paths.local.yaml" in text
    assert "validate-paths" in text
    assert "scripts/build_tiny_real_fixtures.py" in text
    assert "--redact-usernames" in text
    assert "configs/coding.tiny_real.example.yaml" in text
    assert "prepare-units" in text
    assert "run --config" in text
    assert "--provider mock" in text
    assert "validate-run" in text
    assert "build-adjudication-queue" in text
    assert "build-features" in text
    assert "prepare-batch" in text
    assert "status: skipped" in text
    assert "WIKIDISPUTES_ENABLE_OPENAI_COMPATIBLE=0" in text
    assert "WIKIDISPUTES_ENABLE_LITELLM=0" in text
