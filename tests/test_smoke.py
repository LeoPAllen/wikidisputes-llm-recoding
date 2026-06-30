from __future__ import annotations

from pathlib import Path

import pytest

from wikidisputes_coding.cli import main


def test_help(capsys):
    with pytest.raises(SystemExit) as exc_info:
        main(["--help"])
    assert exc_info.value.code == 0
    output = capsys.readouterr().out
    assert "wikicode" in output
    assert "doctor" in output
    assert "validate-paths" in output


def test_doctor(capsys):
    assert main(["doctor"]) == 0
    output = capsys.readouterr().out
    assert "offline/no-api" in output


def test_validate_paths_skips_missing_local_config(tmp_path, capsys):
    missing_config = tmp_path / "paths.local.yaml"
    assert main(["validate-paths", "--paths-config", str(missing_config)]) == 0
    output = capsys.readouterr().out
    assert "status: skipped" in output


def test_validate_paths_checks_existing_configured_paths(tmp_path, capsys):
    external_dir = tmp_path / "external-data"
    external_dir.mkdir()
    config_path = tmp_path / "paths.local.yaml"
    config_path.write_text(f"external_data_dir: {external_dir}\n", encoding="utf-8")

    assert main(["validate-paths", "--paths-config", str(config_path)]) == 0
    output = capsys.readouterr().out
    assert "status: ok" in output


def test_validate_paths_fails_missing_configured_paths(tmp_path, capsys):
    config_path = tmp_path / "paths.local.yaml"
    config_path.write_text("external_data_dir: ./missing\n", encoding="utf-8")

    assert main(["validate-paths", "--paths-config", str(config_path)]) == 1
    output = capsys.readouterr().out
    assert "status: failed" in output
    assert "missing" in output
