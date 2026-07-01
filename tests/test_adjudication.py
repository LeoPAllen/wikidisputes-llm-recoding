from __future__ import annotations

import json
from pathlib import Path

from wikidisputes_coding.adjudication import build_adjudication_queue


def test_adjudication_queue_flags_review_reasons(tmp_path):
    run_dir = tmp_path / "run"
    _write_jsonl(
        run_dir / "coding_results_long.parquet",
        [
            {
                "unit_id": "syn_d1_u001",
                "task": "knowledge_staking",
                "label": "staking",
                "value": True,
                "evidence_span": "",
                "confidence": 0.4,
                "unclear": False,
            },
            {
                "unit_id": "u2",
                "task": "knowledge_integration",
                "label": "",
                "value": False,
                "evidence_span": "",
                "confidence": 0.7,
                "unclear": True,
            },
            {
                "unit_id": "u3",
                "task": "discourse_controls",
                "label": "repeated_argument",
                "value": True,
                "evidence_span": "same point",
                "confidence": 0.8,
                "unclear": False,
            },
            {
                "unit_id": "u3",
                "task": "discourse_controls",
                "label": "repeated_argument",
                "value": False,
                "evidence_span": "",
                "confidence": 0.8,
                "unclear": False,
            },
        ],
    )
    _write_jsonl(
        run_dir / "llm_requests.parquet",
        [
            {"unit_id": "u4", "task": "knowledge_staking", "prompt_hash": "a"},
            {"unit_id": "u4", "task": "knowledge_staking", "prompt_hash": "b"},
        ],
    )
    raw_dir = run_dir / "raw_responses"
    raw_dir.mkdir(parents=True)
    (raw_dir / "bad_knowledge_staking.json").write_text("{not json", encoding="utf-8")

    queue = build_adjudication_queue(run_dir)
    reasons = {row["reason"] for row in queue.rows}

    assert queue.queue_path.exists()
    assert "parse_failure" in reasons
    assert "low_confidence" in reasons
    assert "missing_evidence_span" in reasons
    assert "unclear_true" in reasons
    assert "prompt_instability" in reasons
    assert "model_disagreement" in reasons
    assert "theoretically_important_sequence_position" in reasons


def _write_jsonl(path: Path, rows: list[dict[str, object]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(json.dumps(row, sort_keys=True) for row in rows) + "\n", encoding="utf-8")
