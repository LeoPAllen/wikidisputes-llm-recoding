from __future__ import annotations

import csv
import json
from pathlib import Path

from wikidisputes_coding.external_paths import ExternalPaths
from wikidisputes_coding.inventory import (
    InventoryTarget,
    build_inventory,
    default_inventory_targets,
    summarize_file,
)
import wikidisputes_coding.inventory as inventory_module


def test_default_inventory_targets_use_requested_sources(tmp_path):
    paths = ExternalPaths(
        data_dir=tmp_path / "data",
        codex_stuff_dir=tmp_path / "CODEX_STUFF",
        funding_dir=tmp_path / "funding_request" / "EUR_20260613",
    )

    targets = default_inventory_targets(paths)

    assert [target.label for target in targets] == [
        "data",
        "codex_data_inventory",
        "codex_label_mapping",
        "codex_docs",
        "funding_request",
    ]
    assert targets[1].path == tmp_path / "CODEX_STUFF" / "data_inventory"
    assert targets[2].path == tmp_path / "CODEX_STUFF" / "config" / "label_mapping.json"
    assert targets[3].glob_pattern == "*.md"


def test_summarize_csv_reports_metadata_without_content(tmp_path):
    csv_path = tmp_path / "utterances.csv"
    with csv_path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=["utterance_id", "speaker", "text"])
        writer.writeheader()
        writer.writerow(
            {
                "utterance_id": "u1",
                "speaker": "editor",
                "text": "full utterance text should not appear",
            }
        )

    summary = summarize_file(csv_path, InventoryTarget("data", tmp_path, "candidate input"))

    assert summary.detected_format == "csv"
    assert summary.row_count == 1
    assert summary.columns == ["utterance_id", "speaker", "text"]
    assert summary.sample_field_names == ["utterance_id", "speaker", "text"]
    assert summary.sha256
    assert "full utterance text" not in json.dumps(summary.__dict__)


def test_summarize_json_and_jsonl_field_names_only(tmp_path):
    json_path = tmp_path / "label_mapping.json"
    json_path.write_text(
        json.dumps({"labels": [{"code": "stake", "description": "do not sample"}]}),
        encoding="utf-8",
    )
    jsonl_path = tmp_path / "rows.jsonl"
    jsonl_path.write_text(
        '{"id": 1, "text": "do not sample"}\n{"id": 2, "code": "integrate"}\n',
        encoding="utf-8",
    )

    json_summary = summarize_file(
        json_path, InventoryTarget("mapping", json_path, "prior output")
    )
    jsonl_summary = summarize_file(
        jsonl_path, InventoryTarget("data", tmp_path, "candidate input")
    )

    assert json_summary.top_level_keys == ["labels"]
    assert json_summary.top_level_length == 1
    assert jsonl_summary.row_count == 2
    assert jsonl_summary.sample_field_names == ["code", "id", "text"]
    assert "do not sample" not in json.dumps(json_summary.__dict__)
    assert "do not sample" not in json.dumps(jsonl_summary.__dict__)


def test_large_json_is_not_loaded(tmp_path, monkeypatch):
    json_path = tmp_path / "large.json"
    json_path.write_text('{"text": "payload should not be parsed"}', encoding="utf-8")
    monkeypatch.setattr(inventory_module, "MAX_FULL_JSON_PARSE_BYTES", 1)

    summary = summarize_file(json_path, InventoryTarget("data", tmp_path, "candidate input"))

    assert summary.detected_format == "json"
    assert summary.top_level_keys is None
    assert summary.note == "json payload not loaded because file exceeds safe parse limit"
    assert "payload should not be parsed" not in json.dumps(summary.__dict__)


def test_build_inventory_uses_temp_fixture_sources(tmp_path):
    data_dir = tmp_path / "data"
    data_dir.mkdir()
    (data_dir / "rows.csv").write_text("id,code\n1,stake\n", encoding="utf-8")

    codex_docs = tmp_path / "CODEX_STUFF" / "docs"
    codex_docs.mkdir(parents=True)
    (codex_docs / "notes.md").write_text("# Notes\n\nNo body sample needed.\n", encoding="utf-8")

    targets = [
        InventoryTarget("data", data_dir, "candidate input"),
        InventoryTarget("codex_docs", codex_docs, "prior output", glob_pattern="*.md"),
        InventoryTarget("missing", tmp_path / "missing", "unknown"),
    ]

    inventory = build_inventory(targets)

    assert inventory["file_count"] == 2
    assert len(inventory["missing_targets"]) == 1
    roles = {item["relative_path"]: item["role"] for item in inventory["files"]}
    assert roles["rows.csv"] == "candidate input"
    assert roles["notes.md"] == "prior output"
