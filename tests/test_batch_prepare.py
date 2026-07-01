from __future__ import annotations

import json
from pathlib import Path

from wikidisputes_coding.batch import prepare_batch
from wikidisputes_coding.cli import main
from wikidisputes_coding.runner import read_jsonl_table


REPO_ROOT = Path(__file__).resolve().parents[1]


def test_prepare_batch_writes_no_submit_request_artifacts(tmp_path):
    artifacts = prepare_batch(
        config_path=REPO_ROOT / "configs/coding.default.yaml",
        task="knowledge_staking",
        repo_root=REPO_ROOT,
        output_root=tmp_path / "batch_runs",
    )

    assert artifacts.requests_jsonl_path.exists()
    assert artifacts.manifest_path.exists()
    assert artifacts.cost_estimate_path.exists()
    assert artifacts.llm_requests_path.exists()

    manifest = json.loads(artifacts.manifest_path.read_text(encoding="utf-8"))
    cost_estimate = json.loads(artifacts.cost_estimate_path.read_text(encoding="utf-8"))
    batch_rows = read_jsonl_table(artifacts.requests_jsonl_path)
    request_rows = read_jsonl_table(artifacts.llm_requests_path)

    assert manifest["submitted"] is False
    assert manifest["api_enabled"] is False
    assert manifest["network_required"] is False
    assert manifest["task"] == "knowledge_staking"
    assert manifest["model_profile"] == "local_no_api"
    assert manifest["model_alias"] == "deterministic_local_placeholder"
    assert len(batch_rows) == 12
    assert len(request_rows) == 12
    assert cost_estimate["request_count"] == 12
    assert cost_estimate["estimated_cost_usd"] is None

    first = batch_rows[0]
    assert first["custom_id"].startswith(f"{artifacts.run_id}::")
    assert first["custom_id"].endswith("::knowledge_staking")
    assert first["method"] == "POST"
    assert first["url"] == "/v1/chat/completions"
    assert first["body"]["model"] == "deterministic_local_placeholder"
    assert first["body"]["metadata"]["model_profile"] == "local_no_api"
    assert {message["role"] for message in first["body"]["messages"]} == {"system", "user"}


def test_prepare_batch_cli_rejects_unknown_task():
    exit_code = main(
        [
            "prepare-batch",
            "--config",
            "configs/coding.default.yaml",
            "--task",
            "missing_task",
        ]
    )

    assert exit_code == 1
