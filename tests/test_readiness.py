from __future__ import annotations

import json
from pathlib import Path

from wikidisputes_coding.cli import main
from wikidisputes_coding.readiness import build_readiness_report


REPO_ROOT = Path(__file__).resolve().parents[1]


def test_readiness_report_writes_machine_readable_json(tmp_path):
    output_path = tmp_path / "readiness.json"

    report = build_readiness_report(
        config_path=REPO_ROOT / "configs/coding.default.yaml",
        repo_root=REPO_ROOT,
        output_path=output_path,
    )
    payload = json.loads(output_path.read_text(encoding="utf-8"))

    assert report.output_path == output_path
    assert payload["config_valid"] is True
    assert payload["codebook_hash_status"]["status"] == "match"
    assert payload["provider_live_execution_enabled"] is False
    assert payload["batch_submission_enabled"] is False
    assert payload["cost_estimator_available"] is True
    assert payload["validation_available"] is True
    assert payload["adjudication_available"] is True
    assert payload["sequence_features_available"] is True
    assert payload["remaining_manual_requirements"]


def test_readiness_report_cli_outputs_json(capsys, tmp_path):
    output_path = tmp_path / "readiness_cli.json"

    exit_code = main(
        [
            "readiness-report",
            "--config",
            "configs/coding.default.yaml",
            "--output",
            str(output_path),
        ]
    )

    assert exit_code == 0
    printed = json.loads(capsys.readouterr().out)
    assert printed["output_path"] == str(output_path)
    assert output_path.exists()
