from __future__ import annotations

import csv
from pathlib import Path

from wikidisputes_coding.context import ContextOptions, build_context_for_target
from wikidisputes_coding.prompts import (
    DEFAULT_PROMPT_DIR,
    load_prompt_assets,
    render_prompt,
    render_prompt_from_config,
    split_context_text,
)
from wikidisputes_coding.config import load_yaml_like


REPO_ROOT = Path(__file__).resolve().parents[1]


def test_prompt_renderer_is_deterministic_and_hash_is_stable():
    context = _context()

    first = render_prompt_from_config(
        task="knowledge_staking",
        context=context,
        config_path=REPO_ROOT / "configs/coding.default.yaml",
        repo_root=REPO_ROOT,
    )
    second = render_prompt_from_config(
        task="knowledge_staking",
        context=context,
        config_path=REPO_ROOT / "configs/coding.default.yaml",
        repo_root=REPO_ROOT,
    )

    assert first.full_text == second.full_text
    assert first.prompt_hash == second.prompt_hash
    assert len(first.prompt_hash) == 64
    assert first.static_prefix_hash == second.static_prefix_hash


def test_static_sections_appear_before_target_utterance():
    rendered = render_prompt_from_config(
        task="knowledge_integration",
        context=_context(),
        config_path=REPO_ROOT / "configs/coding.default.yaml",
        repo_root=REPO_ROOT,
    )

    codebook_index = rendered.full_text.index("# Knowledge Integration")
    schema_index = rendered.full_text.index('"task": {')
    examples_index = rendered.full_text.index('"construct": "knowledge_integration"')
    context_index = rendered.full_text.index("## Dispute Context")
    target_index = rendered.full_text.index("## Target Utterance")
    target_text_index = rendered.full_text.index("The archive confirms the date")

    assert codebook_index < schema_index < examples_index < context_index < target_index
    assert codebook_index < target_text_index


def test_prompt_contains_required_coding_discipline():
    rendered = render_prompt_from_config(
        task="discourse_controls",
        context=_context(),
        config_path=REPO_ROOT / "configs/coding.default.yaml",
        repo_root=REPO_ROOT,
    )

    text = rendered.full_text
    assert "Coding is many-to-many" in text
    assert "Knowledge staking and knowledge integration can co-occur" in text
    assert "Prior utterances are interpretive context" in text
    assert "Do not include chain-of-thought" in text
    assert "evidence spans" in text
    assert "short rationale" in text


def test_static_prefix_hash_does_not_change_with_context():
    config = load_yaml_like(REPO_ROOT / "configs/coding.default.yaml")
    assets = load_prompt_assets(
        task="knowledge_staking",
        config=config,
        repo_root=REPO_ROOT,
        prompt_dir=DEFAULT_PROMPT_DIR,
    )

    first = render_prompt(task="knowledge_staking", context=_context("syn_d1_u003"), assets=assets)
    second = render_prompt(task="knowledge_staking", context=_context("syn_d1_u004"), assets=assets)

    assert first.static_prefix == second.static_prefix
    assert first.static_prefix_hash == second.static_prefix_hash
    assert first.prompt_hash != second.prompt_hash


def test_split_context_text_separates_prior_context_from_target():
    context = _context("syn_d1_u003")

    dispute_context, target = split_context_text(context.context_text)

    assert "syn_d1_u001" in dispute_context
    assert "syn_d1_u004" not in dispute_context
    assert "syn_d1_u003" in target
    assert "The archive confirms the date" in target


def test_task_templates_exist_for_all_configured_tasks():
    for task in ["knowledge_staking", "knowledge_integration", "discourse_controls"]:
        rendered = render_prompt_from_config(
            task=task,
            context=_context(),
            config_path=REPO_ROOT / "configs/coding.default.yaml",
            repo_root=REPO_ROOT,
        )
        assert rendered.task == task
        assert "Return JSON matching this schema exactly" in rendered.user_text
        assert "## Target Utterance" in rendered.user_text


def _context(unit_id: str = "syn_d1_u003"):
    with (REPO_ROOT / "tests/fixtures/synthetic_units.csv").open(
        "r", encoding="utf-8", newline=""
    ) as handle:
        rows = list(csv.DictReader(handle))
    dispute_rows = [row for row in rows if row["dispute_id"] == "syn_dispute_1"]
    return build_context_for_target(
        dispute_rows,
        unit_id,
        options=ContextOptions(previous_n=2, include_speaker_metadata=True),
    )
