from __future__ import annotations

import argparse
from pathlib import Path

from wikidisputes_coding import __version__
from wikidisputes_coding.config import format_validation_result, validate_config
from wikidisputes_coding.external_paths import (
    DEFAULT_PATHS_CONFIG,
    read_external_paths,
    resolve_configured_path,
)
from wikidisputes_coding.ingest.prepare import prepare_coding_units_from_config


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="wikicode",
        description="Offline WikiDisputes/WikiTactics recoding utilities.",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")

    subparsers = parser.add_subparsers(dest="command")

    subparsers.add_parser("doctor", help="Check the local package environment.")

    validate_paths = subparsers.add_parser(
        "validate-paths",
        help="Validate configured read-only sibling resource paths.",
    )
    validate_paths.add_argument(
        "--paths-config",
        default=str(DEFAULT_PATHS_CONFIG),
        help="Local YAML config to validate. Missing config is allowed.",
    )

    validate_config_parser = subparsers.add_parser(
        "validate-config",
        help="Validate a coding run config.",
    )
    validate_config_parser.add_argument(
        "--config",
        required=True,
        help="Coding config YAML file to validate.",
    )

    prepare_units = subparsers.add_parser(
        "prepare-units",
        help="Prepare canonical coding unit tables from local sources.",
    )
    prepare_units.add_argument(
        "--config",
        required=True,
        help="Coding config YAML file.",
    )

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.command == "doctor":
        return doctor()
    if args.command == "validate-paths":
        return validate_paths(Path(args.paths_config))
    if args.command == "validate-config":
        return validate_config_command(Path(args.config))
    if args.command == "prepare-units":
        return prepare_units_command(Path(args.config))

    parser.print_help()
    return 0


def doctor() -> int:
    print(f"wikidisputes-coding {__version__}")
    print("mode: offline/no-api")
    print(f"repo: {Path.cwd()}")
    return 0


def validate_paths(paths_config: Path) -> int:
    if not paths_config.exists():
        print(f"paths config not found: {paths_config}")
        print("status: skipped")
        return 0

    configured_paths = read_external_paths(paths_config)
    if not configured_paths:
        print(f"no external paths found in: {paths_config}")
        return 1

    missing: list[Path] = []
    for configured_path in configured_paths:
        resolved = resolve_configured_path(configured_path)
        status = "ok" if resolved.exists() else "missing"
        print(f"{status}: {configured_path} -> {resolved}")
        if not resolved.exists():
            missing.append(configured_path)

    if missing:
        print(f"status: failed ({len(missing)} missing path(s))")
        return 1

    print("status: ok")
    return 0


def validate_config_command(config_path: Path) -> int:
    result = validate_config(config_path)
    print(format_validation_result(result))
    return 0 if result.ok else 1


def prepare_units_command(config_path: Path) -> int:
    try:
        units_path, gold_path, result = prepare_coding_units_from_config(config_path)
    except ValueError as exc:
        print(f"error: {exc}")
        return 1
    print(f"coding_units: {units_path}")
    print(f"gold_labels_long: {gold_path}")
    print(f"rows: {len(result.coding_units)}")
    for warning in result.warnings:
        print(f"warning: {warning}")
    print("status: ok")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
