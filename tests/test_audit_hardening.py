from __future__ import annotations

from pathlib import Path

from wikidisputes_coding.audit import compute_codebook_hash
from wikidisputes_coding.cache import ResponseCache
from wikidisputes_coding.cli import build_parser, main
from wikidisputes_coding.context import build_contexts, context_options_from_config
from wikidisputes_coding.providers.base import ProviderRequest
from wikidisputes_coding.providers.litellm_provider import LiteLLMConfig
from wikidisputes_coding.providers.openai_compatible import OpenAICompatibleConfig


REPO_ROOT = Path(__file__).resolve().parents[1]


def test_codebook_hash_is_deterministic_and_changes_with_fixture(tmp_path):
    manifest = tmp_path / "manifest.yaml"
    codebook = tmp_path / "codebook.md"
    codebook.write_text("alpha\n", encoding="utf-8")
    manifest.write_text(
        f'current_version: test\ncurrent_hash: ""\nhash_scope:\n  - {codebook}\n',
        encoding="utf-8",
    )

    first = compute_codebook_hash(manifest, tmp_path)
    second = compute_codebook_hash(manifest, tmp_path)
    codebook.write_text("alpha\nbeta\n", encoding="utf-8")
    changed = compute_codebook_hash(manifest, tmp_path)

    assert first == second
    assert first != changed


def test_checked_in_codebook_hash_command_matches_manifest(capsys):
    exit_code = main(["codebook-hash", "--manifest", "codebooks/manifest.yaml"])

    assert exit_code == 0
    assert "matches_manifest: true" in capsys.readouterr().out


def test_estimate_cost_command_is_no_api(capsys):
    exit_code = main(["estimate-cost", "--config", "configs/coding.default.yaml"])

    assert exit_code == 0
    output = capsys.readouterr().out
    assert "cost_estimate:" in output
    assert "status: ok" in output


def test_help_lists_documented_commands(capsys):
    parser = build_parser()
    help_text = parser.format_help()

    for command in ["estimate-cost", "codebook-hash", "prepare-batch", "parse-batch-results"]:
        assert command in help_text


def test_cache_key_changes_for_measurement_inputs(tmp_path):
    cache = ResponseCache(tmp_path / "cache")
    base = ProviderRequest(
        provider="mock",
        task="knowledge_staking",
        unit_id="u1",
        prompt="prompt",
        prompt_hash="prompt1",
        input_hash="input1",
        context_hash="context1",
        codebook_hash="codebook1",
        schema_hash="schema1",
        model_profile="profile1",
        model_alias="model1",
        temperature=0,
        max_output_tokens=100,
    )
    base_key = cache.cache_key(base)

    for field, value in [
        ("prompt_hash", "prompt2"),
        ("context_hash", "context2"),
        ("codebook_hash", "codebook2"),
        ("schema_hash", "schema2"),
        ("model_profile", "profile2"),
        ("model_alias", "model2"),
    ]:
        mutated = ProviderRequest(**{**base.__dict__, field: value})
        assert cache.cache_key(mutated) != base_key


def test_context_config_changes_rendered_context_and_hash(tmp_path):
    rows = [
        {"unit_id": "u1", "dispute_id": "d", "utterance_index": "1", "utterance_text": "Prior."},
        {"unit_id": "u2", "dispute_id": "d", "utterance_index": "2", "utterance_text": "Target."},
    ]
    no_prior = build_contexts(rows, context_options_from_config({"context": {"include_previous_utterances": False}}))
    with_prior = build_contexts(rows, context_options_from_config({"context": {"previous_n": 1}}))

    assert "Prior." not in next(row for row in no_prior if row.unit_id == "u2").context_text
    assert "Prior." in next(row for row in with_prior if row.unit_id == "u2").context_text
    assert next(row for row in no_prior if row.unit_id == "u2").context_hash != next(
        row for row in with_prior if row.unit_id == "u2"
    ).context_hash


def test_live_provider_configs_are_dry_run_by_default():
    assert OpenAICompatibleConfig(model="x").dry_run is True
    assert LiteLLMConfig(model="x").dry_run is True
