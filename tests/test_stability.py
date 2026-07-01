from __future__ import annotations

import json
from pathlib import Path

from wikidisputes_coding.stability import build_stability_report


def test_stability_report_flags_label_and_subdimension_changes(tmp_path):
    run_a = tmp_path / "run_a"
    run_b = tmp_path / "run_b"
    _write_run(run_a, label="staking", subdimension="staking_evidence", prompt_hash="p1")
    _write_run(run_b, label="integration", subdimension="integration_compromise", prompt_hash="p2")

    report = build_stability_report([run_a, run_b])

    assert report.report_path == run_a / "stability_report.json"
    assert len(report.report["label_flips"]) == 1
    assert len(report.report["subdimension_instability"]) == 1
    assert len(report.report["prompt_instability"]) == 1
    assert report.report["label_flips"][0]["unit_id"] == "u1"


def _write_run(run_dir: Path, *, label: str, subdimension: str, prompt_hash: str) -> None:
    _write_jsonl(
        run_dir / "coding_results_long.parquet",
        [
            {
                "unit_id": "u1",
                "task": "knowledge_staking",
                "label": label,
                "subdimension": subdimension,
                "value": True,
            }
        ],
    )
    _write_jsonl(
        run_dir / "llm_requests.parquet",
        [{"unit_id": "u1", "task": "knowledge_staking", "prompt_hash": prompt_hash}],
    )


def _write_jsonl(path: Path, rows: list[dict[str, object]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(json.dumps(row, sort_keys=True) for row in rows) + "\n", encoding="utf-8")
