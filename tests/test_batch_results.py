from __future__ import annotations

import json
from pathlib import Path

from wikidisputes_coding.batch import prepare_batch
from wikidisputes_coding.batch_results import parse_batch_results
from wikidisputes_coding.models import CODEBOOK_VERSION
from wikidisputes_coding.runner import read_jsonl_table


REPO_ROOT = Path(__file__).resolve().parents[1]


def test_parse_batch_results_writes_run_tables_and_failures(tmp_path):
    batch = prepare_batch(
        config_path=REPO_ROOT / "configs/coding.default.yaml",
        task="knowledge_staking",
        repo_root=REPO_ROOT,
        output_root=tmp_path / "batch_runs",
    )
    requests = read_jsonl_table(batch.llm_requests_path)
    first = requests[0]
    second = requests[1]
    results_path = tmp_path / "provider_results.jsonl"
    results_path.write_text(
        "\n".join(
            [
                json.dumps(
                    {
                        "custom_id": first["custom_id"],
                        "response": {
                            "status_code": 200,
                            "body": {
                                "choices": [
                                    {
                                        "message": {
                                            "content": json.dumps(
                                                _valid_response(first["unit_id"], first["task"])
                                            )
                                        }
                                    }
                                ]
                            },
                        },
                    }
                ),
                json.dumps(
                    {
                        "custom_id": second["custom_id"],
                        "response": {
                            "status_code": 200,
                            "body": {"choices": [{"message": {"content": '{"not": "valid"}'}}]},
                        },
                    }
                ),
            ]
        )
        + "\n",
        encoding="utf-8",
    )

    artifacts = parse_batch_results(batch_dir=batch.batch_dir, results_jsonl=results_path)

    assert artifacts.parsed_count == 1
    assert artifacts.failure_count == 1
    assert artifacts.coding_results_path.exists()
    assert artifacts.llm_responses_path.exists()
    assert artifacts.raw_responses_dir.exists()
    assert artifacts.parse_failed_dir.exists()

    results = read_jsonl_table(artifacts.coding_results_path)
    responses = read_jsonl_table(artifacts.llm_responses_path)
    failures = sorted(artifacts.parse_failed_dir.glob("*.json"))
    queue = read_jsonl_table(artifacts.adjudication_queue_path)

    assert len(results) == 1
    assert len(responses) == 1
    assert responses[0]["custom_id"] == first["custom_id"]
    assert responses[0]["model_profile"] == "local_no_api"
    assert results[0]["label"] == "staking"
    assert len(failures) == 1
    assert queue[0]["reason"] == "parse_failure"
    assert queue[0]["unit_id"] == second["unit_id"]


def test_parse_batch_results_accepts_output_text_shape(tmp_path):
    batch = prepare_batch(
        config_path=REPO_ROOT / "configs/coding.default.yaml",
        task="knowledge_staking",
        repo_root=REPO_ROOT,
        output_root=tmp_path / "batch_runs",
    )
    first = read_jsonl_table(batch.llm_requests_path)[0]
    results_path = tmp_path / "provider_results.jsonl"
    results_path.write_text(
        json.dumps(
            {
                "custom_id": first["custom_id"],
                "output_text": json.dumps(_valid_response(first["unit_id"], first["task"])),
            }
        )
        + "\n",
        encoding="utf-8",
    )

    artifacts = parse_batch_results(batch_dir=batch.batch_dir, results_jsonl=results_path)

    assert artifacts.parsed_count == 1
    assert artifacts.failure_count == 0


def _valid_response(unit_id: str, task: str) -> dict[str, object]:
    return {
        "unit_id": unit_id,
        "task": task,
        "codebook_version": CODEBOOK_VERSION,
        "primary_label_present": True,
        "labels": [
            {
                "label_id": f"{unit_id}:{task}:fixture:staking",
                "label_name": "staking",
                "value": True,
                "subdimension": "staking_evidence",
                "evidence_span": "The citation supports the claim.",
                "confidence": 0.8,
            }
        ],
        "confidence": 0.8,
        "evidence_spans": ["The citation supports the claim."],
        "short_rationale": "The response stakes knowledge with cited evidence.",
        "unclear": False,
        "parse_warnings": [],
    }
