from __future__ import annotations

import csv
import json
from pathlib import Path

from wikidisputes_coding.cli import main
from wikidisputes_coding.ingest.prepare import prepare_coding_units_from_config
from wikidisputes_coding.ingest.wikidisputes import (
    ingest_wikidisputes_csv,
    ingest_wikidisputes_json,
)
from wikidisputes_coding.ingest.wikitactics import ingest_wikitactics_csv


REPO_ROOT = Path(__file__).resolve().parents[1]


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def test_wikidisputes_conversation_csv_normalizes_units(tmp_path):
    source = tmp_path / "data" / "escalated_conversations_df.csv"
    source.parent.mkdir()
    source.write_text(
        "id,user,time,type,reply_to,text,toxicity,severe_toxicity,conv_id,pagetitle\n"
        "m1,Alice,2026-01-01,comment,,First point.,0,0,d1,Page A\n"
        "m2,Bob,2026-01-01,comment,m1,Second point.,0,0,d1,Page A\n",
        encoding="utf-8",
    )

    result = ingest_wikidisputes_csv(source, repo_root=tmp_path)

    assert [row["utterance_index"] for row in result.coding_units] == ["0", "1"]
    assert {row["source_dataset"] for row in result.coding_units} == {
        "wikidisputes_escalated"
    }
    assert result.coding_units[0]["source_file"] == "data/escalated_conversations_df.csv"
    assert result.coding_units[0]["escalation_label"] == "1"
    assert result.coding_units[0]["unit_id"] == ingest_wikidisputes_csv(
        source, repo_root=tmp_path
    ).coding_units[0]["unit_id"]


def test_wikidisputes_json_preserves_nested_order_and_resolution(tmp_path):
    source = tmp_path / "data" / "not_escalated.json"
    source.parent.mkdir()
    source.write_text(
        json.dumps(
            [
                {
                    "dispute": {
                        "id": "d2",
                        "pagetitle": "Page B",
                        "self_resolved": "1",
                    },
                    "conversation": [
                        {"id": "u1", "user": "Ada", "time": "t1", "text": "Opening."},
                        {"id": "u2", "user": "Ben", "time": "t2", "text": "Reply."},
                    ],
                }
            ]
        ),
        encoding="utf-8",
    )

    result = ingest_wikidisputes_json(source, repo_root=tmp_path)

    assert [row["utterance_text"] for row in result.coding_units] == ["Opening.", "Reply."]
    assert [row["utterance_index"] for row in result.coding_units] == ["0", "1"]
    assert {row["escalation_label"] for row in result.coding_units} == {"0"}
    assert {row["self_resolved_label"] for row in result.coding_units} == {"1"}


def test_wikitactics_csv_emits_bridge_labels(tmp_path):
    source = tmp_path / "data" / "wikitactics_df_full_clean.csv"
    source.parent.mkdir()
    source.write_text(
        "text,username,rebuttal_labels,coordination_labels,escalation_label,conv_id,pagetitle,knowledge_staking,DH4: Repeated argument\n"
        "A cited claim.,Alice,counter,coord,1,wt1,Page C,1,0\n",
        encoding="utf-8",
    )

    result = ingest_wikitactics_csv(source, repo_root=tmp_path)

    assert len(result.coding_units) == 1
    assert result.coding_units[0]["source_dataset"] == "wikitactics"
    labels = {row["label"]: row["value"] for row in result.gold_labels_long}
    assert labels["knowledge_staking"] == "1"
    assert labels["DH4: Repeated argument"] == "0"
    assert {row["task"] for row in result.gold_labels_long} == {"wikitactics_bridge"}


def test_prepare_units_from_explicit_sources_writes_inside_interim(tmp_path):
    repo = _minimal_repo(tmp_path)
    source = repo / "fixtures" / "non_escalated_conversations_df.csv"
    source.parent.mkdir()
    source.write_text(
        "id,user,time,type,reply_to,text,toxicity,severe_toxicity,conv_id,pagetitle\n"
        "m1,Alice,2026-01-01,comment,,A local fixture.,0,0,d1,Page\n",
        encoding="utf-8",
    )
    config = _write_config(
        repo,
        extra=(
            "ingest:\n"
            "  source_paths:\n"
            f"    - {source}\n"
            "  output_dir: data/interim/test_prepare\n"
        ),
    )

    units_path, gold_path, result = prepare_coding_units_from_config(config, repo_root=repo)

    assert units_path == repo / "data/interim/test_prepare/coding_units.csv"
    assert gold_path.exists()
    assert len(result.coding_units) == 1
    assert read_csv(units_path)[0]["source_dataset"] == "wikidisputes_non_escalated"


def test_prepare_units_rejects_output_outside_allowed_dirs(tmp_path):
    repo = _minimal_repo(tmp_path)
    source = repo / "fixtures" / "escalated_conversations_df.csv"
    source.parent.mkdir()
    source.write_text(
        "id,user,time,type,reply_to,text,toxicity,severe_toxicity,conv_id,pagetitle\n"
        "m1,Alice,2026-01-01,comment,,A local fixture.,0,0,d1,Page\n",
        encoding="utf-8",
    )
    config = _write_config(
        repo,
        extra=(
            "ingest:\n"
            "  source_paths:\n"
            f"    - {source}\n"
            "  output_dir: outputs/bad\n"
        ),
    )

    try:
        prepare_coding_units_from_config(config, repo_root=repo)
    except ValueError as exc:
        assert "data/interim or data/processed" in str(exc)
    else:
        raise AssertionError("expected output guardrail failure")


def test_prepare_units_cli_default_config_uses_committed_fixture(capsys):
    exit_code = main(["prepare-units", "--config", "configs/coding.default.yaml"])

    assert exit_code == 0
    output = capsys.readouterr().out
    assert "status: ok" in output
    rows = read_csv(REPO_ROOT / "data/interim/coding_units.csv")
    assert len(rows) == len(read_csv(REPO_ROOT / "tests/fixtures/synthetic_units.csv"))


def _minimal_repo(tmp_path: Path) -> Path:
    repo = tmp_path / "repo"
    repo.mkdir()
    for directory in [
        "tests/fixtures",
        "configs",
        "codebooks/v0.1.0",
        "schemas/v0.1.0",
    ]:
        (repo / directory).mkdir(parents=True)
    (repo / "tests/fixtures/synthetic_units.csv").write_text(
        "unit_id,dispute_id,source_dataset,page_title,utterance_index,speaker_id,username,utterance_text,is_edit_summary,timestamp,escalation_label,self_resolved_label,source_file,source_row_hash\n",
        encoding="utf-8",
    )
    (repo / "tests/fixtures/synthetic_gold.csv").write_text(
        "unit_id,task,label,value,subdimension,codebook_version,annotator_id,source_label_system\n",
        encoding="utf-8",
    )
    (repo / "configs/source_files.example.yaml").write_text("version: 1\n", encoding="utf-8")
    (repo / "configs/paths.example.yaml").write_text(
        "external_data_dir: ../data\n", encoding="utf-8"
    )
    (repo / "codebooks/manifest.yaml").write_text("version: v0.1.0\n", encoding="utf-8")
    for name in [
        "knowledge_staking.md",
        "knowledge_integration.md",
        "discourse_controls.md",
        "wikitactics_bridge.md",
        "examples.jsonl",
    ]:
        (repo / "codebooks/v0.1.0" / name).write_text("fixture\n", encoding="utf-8")
    for name in [
        "knowledge_staking.schema.json",
        "knowledge_integration.schema.json",
        "discourse_controls.schema.json",
    ]:
        (repo / "schemas/v0.1.0" / name).write_text("{}\n", encoding="utf-8")
    return repo


def _write_config(repo: Path, *, extra: str = "") -> Path:
    config = repo / "configs/coding.test.yaml"
    config.write_text(
        (
            "version: 1\n"
            "inputs:\n"
            "  units_path: tests/fixtures/synthetic_units.csv\n"
            "  gold_path: tests/fixtures/synthetic_gold.csv\n"
            "  source_files_config: configs/source_files.example.yaml\n"
            "  paths_config: configs/paths.example.yaml\n"
            "codebook:\n"
            "  version: v0.1.0\n"
            "  manifest_path: codebooks/manifest.yaml\n"
            "  files:\n"
            "    - codebooks/v0.1.0/knowledge_staking.md\n"
            "    - codebooks/v0.1.0/knowledge_integration.md\n"
            "    - codebooks/v0.1.0/discourse_controls.md\n"
            "    - codebooks/v0.1.0/wikitactics_bridge.md\n"
            "    - codebooks/v0.1.0/examples.jsonl\n"
            "schemas:\n"
            "  knowledge_staking: schemas/v0.1.0/knowledge_staking.schema.json\n"
            "  knowledge_integration: schemas/v0.1.0/knowledge_integration.schema.json\n"
            "  discourse_controls: schemas/v0.1.0/discourse_controls.schema.json\n"
            "prompt_files: []\n"
            "tasks:\n"
            "  knowledge_staking:\n"
            "    model_profile: local_no_api\n"
            "model_profiles:\n"
            "  local_no_api:\n"
            "    provider: none\n"
            "cost_controls:\n"
            "  max_units: 20\n"
            "write_policy:\n"
            "  allow_writes_outside_repo: false\n"
            f"{extra}"
        ),
        encoding="utf-8",
    )
    return config
