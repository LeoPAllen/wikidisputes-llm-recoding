from __future__ import annotations

from pathlib import Path

from wikidisputes_coding.cli import main
from wikidisputes_coding.config import load_yaml_like, validate_config


REPO_ROOT = Path(__file__).resolve().parents[1]


def test_default_config_validates():
    result = validate_config(REPO_ROOT / "configs/coding.default.yaml", repo_root=REPO_ROOT)

    assert result.ok, result.errors


def test_default_config_strict_codebook_hash_check_matches(tmp_path):
    config_path = tmp_path / "strict_match.yaml"
    default_text = (REPO_ROOT / "configs/coding.default.yaml").read_text(encoding="utf-8")
    config_path.write_text(
        default_text.replace(
            "  manifest_path: codebooks/manifest.yaml",
            "  manifest_path: codebooks/manifest.yaml\n  strict_hash_check: true",
        ),
        encoding="utf-8",
    )

    result = validate_config(config_path, repo_root=REPO_ROOT)

    assert result.ok, result.errors


def test_tiny_real_example_config_validates():
    result = validate_config(
        REPO_ROOT / "configs/coding.tiny_real.example.yaml", repo_root=REPO_ROOT
    )

    assert result.ok, result.errors


def test_validate_config_cli_success(capsys):
    exit_code = main(["validate-config", "--config", "configs/coding.default.yaml"])

    assert exit_code == 0
    output = capsys.readouterr().out
    assert "status: ok" in output


def test_config_parser_handles_nested_mappings_and_lists():
    config = load_yaml_like(REPO_ROOT / "configs/coding.default.yaml")

    assert config["write_policy"]["allow_writes_outside_repo"] is False
    assert config["prompt_files"] == []
    assert "knowledge_staking" in config["tasks"]
    assert "codebooks/v0.1.0/knowledge_staking.md" in config["codebook"]["files"]


def test_config_parser_uses_safe_yaml_scalars_and_rejects_invalid_yaml(tmp_path):
    config_path = tmp_path / "scalars.yaml"
    config_path.write_text(
        """
root:
  nested:
    enabled: true
    retries: 2
    threshold: 0.25
    empty: []
    items:
      - a
      - b
""",
        encoding="utf-8",
    )
    parsed = load_yaml_like(config_path)
    assert parsed["root"]["nested"]["enabled"] is True
    assert parsed["root"]["nested"]["retries"] == 2
    assert parsed["root"]["nested"]["threshold"] == 0.25
    assert parsed["root"]["nested"]["empty"] == []
    assert parsed["root"]["nested"]["items"] == ["a", "b"]

    bad_path = tmp_path / "bad.yaml"
    bad_path.write_text("root:\n  - item\n    broken: true\n", encoding="utf-8")
    try:
        load_yaml_like(bad_path)
    except ValueError:
        pass
    else:  # pragma: no cover
        raise AssertionError("invalid YAML was accepted")


def test_config_rejects_secret_like_keys(tmp_path):
    config_path = tmp_path / "bad.yaml"
    config_path.write_text(
        """
version: 1
inputs:
  units_path: tests/fixtures/synthetic_units.csv
  gold_path: tests/fixtures/synthetic_gold.csv
  source_files_config: configs/source_files.example.yaml
  paths_config: configs/paths.example.yaml
codebook:
  version: v0.1.0
  manifest_path: codebooks/manifest.yaml
  files:
    - codebooks/v0.1.0/knowledge_staking.md
schemas:
  knowledge_staking: schemas/v0.1.0/knowledge_staking.schema.json
prompt_files: []
tasks:
  knowledge_staking:
    model_profile: local_no_api
model_profiles:
  local_no_api:
    provider: none
cost_controls:
  max_units: 1
write_policy:
  allow_writes_outside_repo: false
api_key: should-not-be-here
""".strip(),
        encoding="utf-8",
    )

    result = validate_config(config_path, repo_root=REPO_ROOT)

    assert not result.ok
    assert any("secret-like key" in error for error in result.errors)


def test_config_rejects_literal_api_key_values(tmp_path):
    config_path = tmp_path / "bad_value.yaml"
    default_text = (REPO_ROOT / "configs/coding.default.yaml").read_text(encoding="utf-8")
    config_path.write_text(default_text + "\nnotes: sk-test-secret\n", encoding="utf-8")

    result = validate_config(config_path, repo_root=REPO_ROOT)

    assert not result.ok
    assert any("secret-like literal value" in error for error in result.errors)


def test_config_rejects_missing_prompt_file(tmp_path):
    config_path = tmp_path / "bad_prompt.yaml"
    default_text = (REPO_ROOT / "configs/coding.default.yaml").read_text(encoding="utf-8")
    config_path.write_text(
        default_text.replace("prompt_files: []", "prompt_files:\n  - prompts/missing.md"),
        encoding="utf-8",
    )

    result = validate_config(config_path, repo_root=REPO_ROOT)

    assert not result.ok
    assert any("prompt file does not exist" in error for error in result.errors)


def test_config_rejects_writes_outside_repo(tmp_path):
    config_path = tmp_path / "bad_write.yaml"
    default_text = (REPO_ROOT / "configs/coding.default.yaml").read_text(encoding="utf-8")
    config_path.write_text(
        default_text.replace(
            "allow_writes_outside_repo: false", "allow_writes_outside_repo: true"
        ),
        encoding="utf-8",
    )

    result = validate_config(config_path, repo_root=REPO_ROOT)

    assert not result.ok
    assert "write_policy.allow_writes_outside_repo must be false" in result.errors


def test_config_warns_on_deprecated_usd_cost_cap(tmp_path):
    config_path = tmp_path / "usd_alias.yaml"
    default_text = (REPO_ROOT / "configs/coding.default.yaml").read_text(encoding="utf-8")
    config_path.write_text(
        default_text.replace("max_estimated_cost_eur: 0", "max_estimated_cost_usd: 0"),
        encoding="utf-8",
    )

    result = validate_config(config_path, repo_root=REPO_ROOT)

    assert result.ok
    assert any("max_estimated_cost_usd is deprecated" in warning for warning in result.warnings)


def test_config_strict_codebook_hash_check_fails_on_mismatch(tmp_path):
    config_path = tmp_path / "strict_hash.yaml"
    default_text = (REPO_ROOT / "configs/coding.default.yaml").read_text(encoding="utf-8")
    manifest_path = tmp_path / "manifest.yaml"
    codebook_path = tmp_path / "codebook.md"
    codebook_path.write_text("changed\n", encoding="utf-8")
    manifest_path.write_text(
        f"""
current_version: test
current_hash: "not-the-computed-hash"
hash_scope:
  - {codebook_path}
""".strip(),
        encoding="utf-8",
    )
    config_text = default_text.replace(
        "  manifest_path: codebooks/manifest.yaml",
        f"  manifest_path: {manifest_path}\n  strict_hash_check: true",
    ).replace(
        "    - codebooks/v0.1.0/knowledge_staking.md",
        f"    - {codebook_path}",
        1,
    )
    config_path.write_text(config_text, encoding="utf-8")

    result = validate_config(config_path, repo_root=REPO_ROOT)

    assert not result.ok
    assert any("computed codebook hash does not match" in error for error in result.errors)


def test_config_codebook_hash_mismatch_warns_without_strict(tmp_path):
    config_path = tmp_path / "loose_hash.yaml"
    default_text = (REPO_ROOT / "configs/coding.default.yaml").read_text(encoding="utf-8")
    manifest_path = tmp_path / "manifest.yaml"
    codebook_path = tmp_path / "codebook.md"
    codebook_path.write_text("changed\n", encoding="utf-8")
    manifest_path.write_text(
        f"""
current_version: test
current_hash: "not-the-computed-hash"
hash_scope:
  - {codebook_path}
""".strip(),
        encoding="utf-8",
    )
    config_text = default_text.replace(
        "  manifest_path: codebooks/manifest.yaml",
        f"  manifest_path: {manifest_path}",
    ).replace(
        "    - codebooks/v0.1.0/knowledge_staking.md",
        f"    - {codebook_path}",
        1,
    )
    config_path.write_text(config_text, encoding="utf-8")

    result = validate_config(config_path, repo_root=REPO_ROOT)

    assert result.ok, result.errors
    assert any("computed codebook hash does not match" in warning for warning in result.warnings)


def test_tests_do_not_create_paths_local():
    local_paths = REPO_ROOT / "configs/paths.local.yaml"
    before_exists = local_paths.exists()

    validate_config(REPO_ROOT / "configs/coding.default.yaml", repo_root=REPO_ROOT)

    assert local_paths.exists() is before_exists
