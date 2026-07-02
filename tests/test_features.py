from __future__ import annotations

import json
from pathlib import Path

from wikidisputes_coding.features import build_sequence_features
from wikidisputes_coding.runner import read_jsonl_table


def test_sequence_features_build_utterance_and_dispute_rows(tmp_path):
    run_dir = tmp_path / "run"
    _write_jsonl(
        run_dir / "llm_requests.jsonl",
        [
            {"unit_id": "u1", "dispute_id": "d1", "utterance_index": "0", "task": "knowledge_staking"},
            {"unit_id": "u2", "dispute_id": "d1", "utterance_index": "1", "task": "knowledge_staking"},
            {"unit_id": "u3", "dispute_id": "d1", "utterance_index": "2", "task": "knowledge_integration"},
            {"unit_id": "u4", "dispute_id": "d1", "utterance_index": "3", "task": "discourse_controls"},
        ],
    )
    _write_jsonl(
        run_dir / "coding_results_long.jsonl",
        [
            {
                "unit_id": "u1",
                "task": "knowledge_staking",
                "label": "staking",
                "subdimension": "staking_evidence",
                "value": True,
            },
            {
                "unit_id": "u2",
                "task": "discourse_controls",
                "label": "ad_hominem_ad_argument",
                "subdimension": "incivility",
                "value": True,
            },
            {
                "unit_id": "u3",
                "task": "knowledge_integration",
                "label": "integration",
                "subdimension": "integration_compromise",
                "value": True,
            },
            {
                "unit_id": "u4",
                "task": "discourse_controls",
                "label": "repeated_argument",
                "subdimension": "argument_dynamics",
                "value": True,
            },
        ],
    )

    artifacts = build_sequence_features(run_dir)

    utterance_rows = read_jsonl_table(artifacts.utterance_features_path)
    dispute_rows = read_jsonl_table(artifacts.dispute_features_path)
    by_unit = {row["unit_id"]: row for row in utterance_rows}

    assert artifacts.utterance_count == 4
    assert artifacts.dispute_count == 1
    assert by_unit["u1"]["prior_staking_count"] == 0
    assert by_unit["u2"]["prior_staking_count"] == 1
    assert by_unit["u3"]["prior_staking_count"] == 1
    assert by_unit["u3"]["prior_attack_count"] == 1
    assert by_unit["u3"]["is_first_integration_after_staking"] is True
    assert by_unit["u3"]["distance_since_last_staking"] == 2
    assert by_unit["u4"]["distance_since_last_integration"] == 1

    dispute = dispute_rows[0]
    assert dispute["dispute_id"] == "d1"
    assert dispute["any_staking"] is True
    assert dispute["any_integration"] is True
    assert dispute["staking_count"] == 1
    assert dispute["integration_count"] == 1
    assert dispute["controls_count"] == 2
    assert dispute["first_staking_index"] == 0
    assert dispute["first_integration_index"] == 2
    assert dispute["staking_before_integration"] is True
    assert dispute["integration_after_high_quality_staking"] is True
    assert dispute["ad_hominem_count"] == 1
    assert dispute["repeated_argument_count"] == 1
    assert dispute["proportion_staking"] == 0.25
    assert dispute["proportion_integration"] == 0.25


def test_sequence_features_fallback_to_unit_id_order(tmp_path):
    run_dir = tmp_path / "run"
    _write_jsonl(
        run_dir / "llm_requests.jsonl",
        [
            {"unit_id": "syn_d1_u002", "dispute_id": "d1", "task": "knowledge_integration"},
            {"unit_id": "syn_d1_u001", "dispute_id": "d1", "task": "knowledge_staking"},
        ],
    )
    _write_jsonl(
        run_dir / "coding_results_long.jsonl",
        [
            {
                "unit_id": "syn_d1_u001",
                "task": "knowledge_staking",
                "label": "staking",
                "subdimension": "staking_quality",
                "value": True,
            },
            {
                "unit_id": "syn_d1_u002",
                "task": "knowledge_integration",
                "label": "integration",
                "subdimension": "integration_reconciliation",
                "value": True,
            },
        ],
    )

    artifacts = build_sequence_features(run_dir)
    rows = read_jsonl_table(artifacts.utterance_features_path)

    assert [row["unit_id"] for row in rows] == ["syn_d1_u001", "syn_d1_u002"]
    assert rows[1]["is_first_integration_after_staking"] is True


def test_sequence_features_allow_cooccurring_staking_and_integration(tmp_path):
    run_dir = tmp_path / "run"
    _write_jsonl(
        run_dir / "llm_requests.jsonl",
        [
            {"unit_id": "u1", "dispute_id": "d1", "utterance_index": "1", "task": "knowledge_staking"},
            {"unit_id": "u2", "dispute_id": "d1", "utterance_index": "2", "task": "knowledge_integration"},
        ],
    )
    _write_jsonl(
        run_dir / "coding_results_long.jsonl",
        [
            {"unit_id": "u1", "task": "knowledge_staking", "label": "staking", "subdimension": "staking_evidence", "value": True},
            {"unit_id": "u1", "task": "knowledge_integration", "label": "integration", "subdimension": "integration_compromise", "value": True},
            {"unit_id": "u2", "task": "knowledge_integration", "label": "integration", "subdimension": "integration_compromise", "value": True},
        ],
    )

    artifacts = build_sequence_features(run_dir)
    utterance_rows = read_jsonl_table(artifacts.utterance_features_path)
    dispute = read_jsonl_table(artifacts.dispute_features_path)[0]

    assert utterance_rows[0]["prior_staking_count"] == 0
    assert utterance_rows[0]["is_first_integration_after_staking"] is False
    assert utterance_rows[1]["prior_staking_count"] == 1
    assert dispute["staking_count"] == 1
    assert dispute["integration_count"] == 2
    assert dispute["staking_before_integration"] is False


def _write_jsonl(path: Path, rows: list[dict[str, object]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        "\n".join(json.dumps(row, sort_keys=True) for row in rows) + "\n",
        encoding="utf-8",
    )
