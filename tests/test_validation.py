from __future__ import annotations

import csv
import json
from pathlib import Path

from wikidisputes_coding.validation import validate_run


def test_validate_run_computes_many_to_many_metrics(tmp_path):
    run_dir = tmp_path / "run"
    _write_jsonl(
        run_dir / "coding_results_long.jsonl",
        [
            {"unit_id": "u1", "task": "knowledge_staking", "label": "staking", "value": True},
            {"unit_id": "u1", "task": "knowledge_integration", "label": "integration", "value": True},
            {"unit_id": "u2", "task": "knowledge_staking", "label": "", "value": False},
        ],
    )
    gold_path = tmp_path / "gold.csv"
    _write_csv(
        gold_path,
        [
            {"unit_id": "u1", "task": "knowledge_staking", "label": "staking", "value": "true"},
            {"unit_id": "u2", "task": "knowledge_staking", "label": "staking", "value": "true"},
        ],
    )

    report = validate_run(run_dir, gold_path)

    assert report.report_path is not None
    assert report.report_path.exists()
    assert report.csv_path is not None
    assert report.csv_path.exists()
    assert "level,task,label" in report.csv_path.read_text(encoding="utf-8")
    staking = next(
        row for row in report.metrics["per_label"]
        if row["task"] == "knowledge_staking" and row["label"] == "staking"
    )
    assert staking["true_positive"] == 1
    assert staking["false_negative"] == 1
    assert staking["precision"] == 1.0
    assert staking["recall"] == 0.5
    assert staking["f1"] == 2 / 3
    assert "WikiTactics labels are bridge/benchmark" in report.metrics["notes"][0]


def test_validation_normalizes_control_task_aliases(tmp_path):
    run_dir = tmp_path / "run"
    _write_jsonl(
        run_dir / "coding_results_long.jsonl",
        [
            {
                "unit_id": "u1",
                "task": "discourse_controls",
                "label": "ad_hominem_ad_argument",
                "value": True,
            }
        ],
    )
    gold_path = tmp_path / "gold.csv"
    _write_csv(
        gold_path,
        [{"unit_id": "u1", "task": "control", "label": "ad_hominem", "value": "true"}],
    )

    report = validate_run(run_dir, gold_path)

    row = report.metrics["per_label"][0]
    assert row["task"] == "discourse_controls"
    assert row["label"] == "ad_hominem_ad_argument"
    assert row["f1"] == 1.0


def _write_jsonl(path: Path, rows: list[dict[str, object]]) -> None:
    path.parent.mkdir(parents=True)
    path.write_text("\n".join(json.dumps(row, sort_keys=True) for row in rows) + "\n", encoding="utf-8")


def _write_csv(path: Path, rows: list[dict[str, str]]) -> None:
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=["unit_id", "task", "label", "value"])
        writer.writeheader()
        writer.writerows(rows)
