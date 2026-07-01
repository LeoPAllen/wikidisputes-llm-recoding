from __future__ import annotations

from pathlib import Path

from wikidisputes_coding.cli import main
from wikidisputes_coding.costing import estimate_cost_from_config, format_cost_estimate


REPO_ROOT = Path(__file__).resolve().parents[1]


def test_default_config_estimate_is_zero_cost_and_deterministic():
    first = estimate_cost_from_config(
        REPO_ROOT / "configs/coding.default.yaml",
        repo_root=REPO_ROOT,
    )
    second = estimate_cost_from_config(
        REPO_ROOT / "configs/coding.default.yaml",
        repo_root=REPO_ROOT,
    )

    assert first.report == second.report
    assert first.blocked is False
    assert first.report["request_count"] == 36
    assert first.report["input_tokens"] > 0
    assert first.report["static_prefix_tokens"] > 0
    assert first.report["estimated_cost_eur"] == 0
    assert {row["task"] for row in first.report["per_task"]} == {
        "knowledge_staking",
        "knowledge_integration",
        "discourse_controls",
    }


def test_nonzero_pricing_estimates_cache_and_batch_scenarios(tmp_path):
    config_path = _write_nonzero_config(tmp_path, max_cost="100")
    pricing_path = _write_pricing(tmp_path)

    estimate = estimate_cost_from_config(
        config_path,
        repo_root=REPO_ROOT,
        pricing_path=pricing_path,
    )

    assert estimate.blocked is False
    assert estimate.report["estimated_cost_eur"] > 0
    assert estimate.report["batch_discount_estimated_cost_eur"] < estimate.report["estimated_cost_eur"]
    assert estimate.report["static_prefix_cache_savings_eur"] > 0
    assert all(row["model_profile"] == "priced_profile" for row in estimate.report["per_task"])
    assert "Estimate only" in estimate.report["batch_discount_note"]


def test_cost_limit_blocks_without_override(tmp_path):
    config_path = _write_nonzero_config(tmp_path, max_cost="0.000001")
    pricing_path = _write_pricing(tmp_path)

    blocked = estimate_cost_from_config(
        config_path,
        repo_root=REPO_ROOT,
        pricing_path=pricing_path,
    )
    override = estimate_cost_from_config(
        config_path,
        repo_root=REPO_ROOT,
        pricing_path=pricing_path,
        override_cost_limit=True,
    )

    assert blocked.blocked is True
    assert override.blocked is False


def test_estimate_cost_cli_success(capsys):
    exit_code = main(["estimate-cost", "--config", "configs/coding.default.yaml"])

    assert exit_code == 0
    output = capsys.readouterr().out
    assert "estimated_cost_eur:" in output
    assert "status: ok" in output


def test_format_cost_estimate_includes_per_task(tmp_path):
    estimate = estimate_cost_from_config(
        REPO_ROOT / "configs/coding.default.yaml",
        repo_root=REPO_ROOT,
    )
    formatted = format_cost_estimate(estimate)

    assert "task: knowledge_staking" in formatted
    assert "batch_discount_estimated_cost_eur" in formatted


def _write_nonzero_config(tmp_path: Path, *, max_cost: str) -> Path:
    text = (REPO_ROOT / "configs/coding.default.yaml").read_text(encoding="utf-8")
    text = text.replace("model_profile: local_no_api", "model_profile: priced_profile")
    text = text.replace(
        "  local_no_api:\n    provider: none\n    model: deterministic_local_placeholder\n    api_enabled: false",
        "  priced_profile:\n    provider: none\n    model: example_remote_small\n    api_enabled: false",
    )
    text = text.replace(
        "  max_estimated_cost_usd: 0",
        f"  max_estimated_cost_usd: 0\n  max_estimated_cost_eur: {max_cost}",
    )
    config_path = tmp_path / "coding.priced.yaml"
    config_path.write_text(text, encoding="utf-8")
    return config_path


def _write_pricing(tmp_path: Path) -> Path:
    pricing_path = tmp_path / "pricing.yaml"
    pricing_path.write_text(
        """
models:
  example_remote_small:
    input_per_1m_eur: 2.0
    output_per_1m_eur: 4.0
    batch_discount: 0.5
    cache_discount: 0.75
    estimated_output_tokens_per_request: 300
""".strip(),
        encoding="utf-8",
    )
    return pricing_path
