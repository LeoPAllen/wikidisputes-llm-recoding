from __future__ import annotations

from pathlib import Path

from wikidisputes_coding.cli import main
from wikidisputes_coding.cost import estimate_cost, format_cost_estimate


REPO_ROOT = Path(__file__).resolve().parents[1]


def test_default_config_estimate_is_zero_cost_and_deterministic():
    first = estimate_cost(
        config_path=REPO_ROOT / "configs/coding.default.yaml",
        repo_root=REPO_ROOT,
    )
    second = estimate_cost(
        config_path=REPO_ROOT / "configs/coding.default.yaml",
        repo_root=REPO_ROOT,
    )

    comparable_first = {**first.estimate, "run_id": "", "config_path": ""}
    comparable_second = {**second.estimate, "run_id": "", "config_path": ""}
    assert comparable_first == comparable_second
    assert first.blocked is False
    assert first.estimate["request_count"] == 36
    assert first.estimate["approx_input_tokens"] > 0
    assert first.estimate["static_prefix_tokens"] > 0
    assert first.estimate["estimated_cost_eur"] == 0
    assert {row["task"] for row in first.estimate["per_task"]} == {
        "knowledge_staking",
        "knowledge_integration",
        "discourse_controls",
    }


def test_nonzero_pricing_estimates_cache_and_batch_scenarios(tmp_path):
    config_path = _write_nonzero_config(tmp_path, max_cost="100")
    pricing_path = _write_pricing(tmp_path)

    estimate = estimate_cost(
        config_path=config_path,
        repo_root=REPO_ROOT,
        pricing_path=pricing_path,
    )

    assert estimate.blocked is False
    assert estimate.estimate["estimated_cost_eur"] > 0
    assert estimate.estimate["batch_discount_estimated_cost_eur"] < estimate.estimate["estimated_cost_eur"]
    assert estimate.estimate["static_prefix_cache_savings_eur"] > 0
    assert all(row["model_profile"] == "priced_profile" for row in estimate.estimate["per_task"])
    assert "Estimate only" in estimate.estimate["batch_discount_note"]


def test_cost_limit_blocks_without_override(tmp_path):
    config_path = _write_nonzero_config(tmp_path, max_cost="0.000001")
    pricing_path = _write_pricing(tmp_path)

    blocked = estimate_cost(
        config_path=config_path,
        repo_root=REPO_ROOT,
        pricing_path=pricing_path,
    )
    override = estimate_cost(
        config_path=config_path,
        repo_root=REPO_ROOT,
        pricing_path=pricing_path,
        override_cost_limit=True,
    )

    assert blocked.blocked is True
    assert override.blocked is False


def test_estimate_cost_cli_pricing_and_override(capsys, tmp_path):
    config_path = _write_nonzero_config(tmp_path, max_cost="0.000001")
    pricing_path = _write_pricing(tmp_path)

    blocked_exit = main(["estimate-cost", "--config", str(config_path), "--pricing", str(pricing_path)])
    blocked_output = capsys.readouterr().out
    override_exit = main(
        [
            "estimate-cost",
            "--config",
            str(config_path),
            "--pricing",
            str(pricing_path),
            "--override-cost-limit",
        ]
    )
    override_output = capsys.readouterr().out

    assert blocked_exit == 2
    assert "status: blocked" in blocked_output
    assert override_exit == 0
    assert "estimated_cost_eur:" in override_output
    assert "status: ok" in override_output


def test_format_cost_estimate_includes_per_task():
    estimate = estimate_cost(
        config_path=REPO_ROOT / "configs/coding.default.yaml",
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
        "  max_estimated_cost_eur: 0",
        f"  max_estimated_cost_eur: {max_cost}",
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
