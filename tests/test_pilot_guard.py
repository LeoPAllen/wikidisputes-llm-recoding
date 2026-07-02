from __future__ import annotations

import os
import subprocess
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[1]
SCRIPT_PATH = REPO_ROOT / "scripts/run_pilot_guarded.sh"
CONFIG_PATH = REPO_ROOT / "configs/coding.pilot.example.yaml"
CHECKLIST_PATH = REPO_ROOT / "docs/api_pilot_checklist.md"


def test_guarded_pilot_script_exists_and_is_executable():
    assert SCRIPT_PATH.exists()
    assert os.access(SCRIPT_PATH, os.X_OK)


def test_guarded_pilot_script_has_required_refusals_and_stop_point():
    text = SCRIPT_PATH.read_text(encoding="utf-8")

    assert "--i-understand-this-will-use-api-credits" in text
    assert "refusing to run without explicit confirmation flag" in text
    assert "estimate-cost" in text
    assert "estimated cost" in text
    assert "exceeds cap" in text
    assert "required enable flag" in text
    assert "required API credential env var" in text
    assert "provider:" in text
    assert "model_profile:" in text
    assert "estimated_cost_eur:" in text
    assert "stopped_before_real_api_call" in text
    assert "pilot-guard-config" in text
    assert "awk -F" not in text


def test_guarded_pilot_refuses_without_confirmation():
    result = subprocess.run(
        ["bash", str(SCRIPT_PATH)],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        check=False,
    )

    assert result.returncode == 2
    assert "refusing to run without explicit confirmation flag" in result.stderr


def test_guarded_pilot_preflight_stops_on_missing_env_vars():
    env = {
        **os.environ,
        "PYTHONPATH": f"{REPO_ROOT / 'src'}{os.pathsep}{os.environ.get('PYTHONPATH', '')}",
    }
    env.pop("WIKIDISPUTES_ENABLE_OPENAI_COMPATIBLE", None)
    env.pop("OPENAI_API_KEY", None)
    result = subprocess.run(
        ["bash", str(SCRIPT_PATH), "--i-understand-this-will-use-api-credits"],
        cwd=REPO_ROOT,
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )

    assert result.returncode == 2
    assert "estimated_cost_eur:" in result.stdout
    assert "required enable flag is missing or not 1" in result.stderr


def test_pilot_config_is_tiny_and_guarded():
    text = CONFIG_PATH.read_text(encoding="utf-8")

    assert "units_path: tests/fixtures/tiny_real_units.csv" in text
    assert "knowledge_staking:" in text
    assert "provider: openai_compatible" in text
    assert "enable_flag_env: WIKIDISPUTES_ENABLE_OPENAI_COMPATIBLE" in text
    assert "key_env_var: OPENAI_API_KEY" in text
    assert "max_units: 3" in text
    assert "max_estimated_cost_eur: 0.01" in text
    assert "require_cache: true" in text
    assert "require_raw_response_logging: true" in text
    assert "require_manifest: true" in text
    assert "allow_writes_outside_repo: false" in text
    assert "OPENAI_API_KEY:" not in text


def test_api_pilot_checklist_documents_current_no_call_boundary():
    text = CHECKLIST_PATH.read_text(encoding="utf-8")

    assert "stops before any real API call" in text
    assert "max_units" in text
    assert "max_estimated_cost_eur" in text
    assert "OPENAI_API_KEY" in text
    assert "No credentials in tracked configs" in text
