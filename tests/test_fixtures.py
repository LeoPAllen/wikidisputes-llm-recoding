from __future__ import annotations

import csv
from pathlib import Path

from wikidisputes_coding.fixture_builders import (
    GOLD_COLUMNS,
    UNIT_COLUMNS,
    build_synthetic_fixtures,
    build_tiny_real_fixtures,
    sanitize_text,
)


REPO_ROOT = Path(__file__).resolve().parents[1]


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def test_checked_in_synthetic_fixtures_match_contract_columns():
    units = read_csv(REPO_ROOT / "tests/fixtures/synthetic_units.csv")
    gold = read_csv(REPO_ROOT / "tests/fixtures/synthetic_gold.csv")

    assert list(units[0].keys()) == UNIT_COLUMNS
    assert list(gold[0].keys()) == GOLD_COLUMNS
    assert 12 <= len(units) <= 20
    assert len({row["dispute_id"] for row in units}) == 3


def test_synthetic_fixtures_cover_required_label_cases():
    gold = read_csv(REPO_ROOT / "tests/fixtures/synthetic_gold.csv")
    by_unit: dict[str, set[str]] = {}
    for row in gold:
        by_unit.setdefault(row["unit_id"], set()).add(row["label"])

    assert {"staking"} <= by_unit["syn_d1_u001"]
    assert {"integration"} <= by_unit["syn_d1_u002"]
    assert {"staking", "integration"} <= by_unit["syn_d1_u003"]
    assert "syn_d1_u004" not in by_unit
    assert {"ad_hominem", "staking"} <= by_unit["syn_d2_u001"]
    assert {"repeated_argument"} <= by_unit["syn_d2_u002"]
    assert {"edit_proposal", "integration"} <= by_unit["syn_d2_u003"]


def test_build_synthetic_fixtures_writes_expected_files(tmp_path):
    units_path, gold_path = build_synthetic_fixtures(output_dir=tmp_path)

    assert units_path.exists()
    assert gold_path.exists()
    assert len(read_csv(units_path)) == 12
    assert len(read_csv(gold_path)) >= 10


def test_tiny_real_builder_passes_without_external_data(tmp_path):
    empty_data_dir = tmp_path / "empty_data"
    empty_data_dir.mkdir()
    paths_config = tmp_path / "paths.local.yaml"
    paths_config.write_text(f"external_data_dir: {empty_data_dir}\n", encoding="utf-8")
    output_dir = tmp_path / "fixtures"

    units_path, gold_path, row_count = build_tiny_real_fixtures(
        paths_config=paths_config,
        output_dir=output_dir,
        redact_usernames=True,
    )

    assert row_count == 0
    assert units_path.exists()
    assert gold_path.exists()
    assert read_csv(units_path) == []
    assert read_csv(gold_path) == []


def test_tiny_real_builder_reads_temp_fixture_and_redacts(tmp_path):
    data_dir = tmp_path / "data"
    data_dir.mkdir()
    source = data_dir / "escalated_conversations_df.csv"
    source.write_text(
        "id,user,time,type,reply_to,text,toxicity,severe_toxicity,conv_id,pagetitle\n"
        "1,Alice,2026-01-01,comment,,This is a deliberately long source sentence that should be trimmed before it becomes a fixture.,0,0,d1,Page\n"
        "2,Bob,2026-01-01,comment,1,A short reply.,0,0,d1,Page\n",
        encoding="utf-8",
    )
    paths_config = tmp_path / "paths.local.yaml"
    paths_config.write_text(f"external_data_dir: {data_dir}\n", encoding="utf-8")

    units_path, gold_path, row_count = build_tiny_real_fixtures(
        paths_config=paths_config,
        output_dir=tmp_path / "out",
        redact_usernames=True,
        max_disputes=1,
        max_utterances=2,
    )

    units = read_csv(units_path)
    assert row_count == 2
    assert gold_path.exists()
    assert units[0]["username"].startswith("user_")
    assert "Alice" not in units[0]["username"]
    assert len(units[0]["utterance_text"]) <= 96
    assert units[0]["source_file"] == "../data/escalated_conversations_df.csv"


def test_sanitize_text_compacts_and_truncates():
    text = sanitize_text("  one\n\n two   three  ", max_chars=9)
    assert text == "one two..."
