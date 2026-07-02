from __future__ import annotations

import json
from pathlib import Path

from wikidisputes_coding.cache import ResponseCache
from wikidisputes_coding.cli import main
from wikidisputes_coding.parser import parse_provider_response
from wikidisputes_coding.providers.base import ProviderRequest
from wikidisputes_coding.providers.mock import MockProvider
from wikidisputes_coding.runner import read_jsonl_table, run_offline_coding


REPO_ROOT = Path(__file__).resolve().parents[1]


def test_mock_provider_returns_valid_structured_output():
    provider = MockProvider()
    request = ProviderRequest(
        provider="mock",
        task="knowledge_staking",
        unit_id="u1",
        prompt="## Target Utterance\n[TARGET idx=0 unit=u1]\nThe cited source supports this claim.",
        prompt_hash="abc",
    )

    response = provider.complete(request)
    parsed = parse_provider_response(response.response_text)

    assert parsed.unit_id == "u1"
    assert parsed.task == "knowledge_staking"
    assert parsed.primary_label_present is True
    assert parsed.labels[0].label_name == "staking"
    assert response.response_hash


def test_response_cache_round_trips_provider_response(tmp_path):
    provider = MockProvider()
    request = ProviderRequest(
        provider="mock",
        task="knowledge_integration",
        unit_id="u2",
        prompt="## Target Utterance\n[TARGET idx=0 unit=u2]\nI agree with that wording.",
        prompt_hash="def",
    )
    cache = ResponseCache(tmp_path / "cache")
    response = provider.complete(request)

    cache.set(response, request)
    cached = cache.get(request)

    assert cached is not None
    assert cached.cached is True
    assert cached.response_text == response.response_text
    assert cached.response_hash == response.response_hash


def test_offline_runner_writes_requested_artifacts(tmp_path):
    artifacts = run_offline_coding(
        config_path=REPO_ROOT / "configs/coding.default.yaml",
        provider_name="mock",
        repo_root=REPO_ROOT,
        output_root=tmp_path / "coding_runs",
    )

    assert artifacts.manifest_path.exists()
    assert artifacts.coding_results_path.name == "coding_results_long.jsonl"
    assert artifacts.llm_requests_path.name == "llm_requests.jsonl"
    assert artifacts.llm_responses_path.name == "llm_responses.jsonl"
    assert artifacts.coding_results_path.exists()
    assert artifacts.llm_requests_path.exists()
    assert artifacts.llm_responses_path.exists()
    assert artifacts.raw_responses_dir.exists()

    manifest = json.loads(artifacts.manifest_path.read_text(encoding="utf-8"))
    assert manifest["provider"] == "mock"
    assert manifest["api_enabled"] is False
    assert manifest["network_required"] is False
    assert manifest["unit_count"] == 12
    assert manifest["request_count"] == 36
    assert manifest["storage_format"] == "jsonl"

    requests = read_jsonl_table(artifacts.llm_requests_path)
    responses = read_jsonl_table(artifacts.llm_responses_path)
    results = read_jsonl_table(artifacts.coding_results_path)
    raw_files = sorted(artifacts.raw_responses_dir.glob("*.json"))

    assert len(requests) == 36
    assert len(responses) == 36
    assert len(raw_files) == 36
    assert {row["provider"] for row in responses} == {"mock"}
    assert {row["task"] for row in requests} == {
        "knowledge_staking",
        "knowledge_integration",
        "discourse_controls",
    }
    assert all(row["prompt_hash"] for row in requests)
    assert any(row["label"] == "staking" for row in results)
    assert any(row["label"] == "integration" for row in results)
    required = {
        "run_id",
        "unit_id",
        "dispute_id",
        "utterance_index",
        "task",
        "codebook_version",
        "codebook_hash",
        "prompt_version",
        "prompt_hash",
        "schema_version",
        "schema_hash",
        "model_profile",
        "provider",
        "model_alias",
        "temperature",
        "max_output_tokens",
        "input_hash",
        "context_hash",
        "response_hash",
    }
    assert required <= set(results[0])
    assert requests[0]["cache_key"]
    assert manifest["cache_path"].endswith("outputs/cache")


def test_offline_runner_reuses_cache_on_second_run(tmp_path):
    config_path = tmp_path / "coding.cache.yaml"
    config_path.write_text(
        (REPO_ROOT / "configs/coding.default.yaml").read_text(encoding="utf-8")
        + f"\ncache:\n  path: {tmp_path / 'cache'}\n",
        encoding="utf-8",
    )
    kwargs = {
        "config_path": config_path,
        "provider_name": "mock",
        "repo_root": REPO_ROOT,
        "output_root": tmp_path / "coding_runs",
    }

    first = run_offline_coding(**kwargs)
    first_responses = read_jsonl_table(first.llm_responses_path)
    second = run_offline_coding(**kwargs)
    second_responses = read_jsonl_table(second.llm_responses_path)

    assert first.run_id != second.run_id
    assert any(row["cached"] is False for row in first_responses)
    assert all(row["cached"] is True for row in second_responses)


def test_explicit_run_id_refuses_overwrite(tmp_path):
    kwargs = {
        "config_path": REPO_ROOT / "configs/coding.default.yaml",
        "provider_name": "mock",
        "repo_root": REPO_ROOT,
        "output_root": tmp_path / "coding_runs",
        "run_id": "fixed",
    }

    run_offline_coding(**kwargs)
    try:
        run_offline_coding(**kwargs)
    except ValueError as exc:
        assert "already exists" in str(exc)
    else:  # pragma: no cover
        raise AssertionError("explicit run id overwrite was allowed")


def test_run_cli_rejects_non_mock_provider():
    exit_code = main(
        [
            "run",
            "--config",
            "configs/coding.default.yaml",
            "--provider",
            "mock",
        ]
    )

    assert exit_code == 0
