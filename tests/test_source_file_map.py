from __future__ import annotations

from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[1]

EXPECTED_SOURCES = [
    "../data/escalated.json",
    "../data/not_escalated.json",
    "../data/escalated_conversations_df.csv",
    "../data/non_escalated_conversations_df.csv",
    "../data/escalated_disputes_df.csv",
    "../data/non_escalated_disputes_df.csv",
    "../data/wikitactics.json",
    "../data/wikitactics_df_full_clean.csv",
    "../data/process_wikitactics_df.csv",
    "../data/sample_ks_for_gpt.csv",
    "../data/knowledge_staking_sequences.xlsx",
    "../data/sequences_qualitative.xlsx",
    "../CODEX_STUFF/config/label_mapping.json",
    "../CODEX_STUFF/data_inventory/column_profiles/*.json",
]

CANONICAL_TABLES = [
    "coding_units",
    "gold_labels_long",
    "source_disputes",
    "prior_label_bridge",
    "run_outputs",
]

CODING_UNITS_COLUMNS = [
    "unit_id",
    "dispute_id",
    "source_dataset",
    "page_title",
    "utterance_index",
    "speaker_id",
    "username",
    "utterance_text",
    "is_edit_summary",
    "timestamp",
    "escalation_label",
    "self_resolved_label",
    "source_file",
    "source_row_hash",
]

GOLD_LABELS_LONG_COLUMNS = [
    "unit_id",
    "task",
    "label",
    "value",
    "subdimension",
    "codebook_version",
    "annotator_id",
    "source_label_system",
]


def test_source_files_example_lists_expected_sources():
    config_text = (REPO_ROOT / "configs/source_files.example.yaml").read_text(
        encoding="utf-8"
    )

    for source in EXPECTED_SOURCES:
        assert source in config_text

    assert "copy_raw_full_corpus_into_repo: false" in config_text
    assert "api_code_enabled: false" in config_text


def test_contract_docs_define_required_tables_and_columns():
    contracts = (REPO_ROOT / "docs/data_contracts.md").read_text(encoding="utf-8")

    for table in CANONICAL_TABLES:
        assert f"`{table}`" in contracts

    for column in CODING_UNITS_COLUMNS + GOLD_LABELS_LONG_COLUMNS:
        assert f"`{column}`" in contracts


def test_source_map_documents_expected_sources_and_bridge_warning():
    source_map = (REPO_ROOT / "docs/source_file_map.md").read_text(encoding="utf-8")

    for source in EXPECTED_SOURCES:
        assert source in source_map

    assert "WikiTactics labels are bridge/benchmark labels" in source_map
    assert "not final theory labels" in source_map
