#!/usr/bin/env python3
from __future__ import annotations

import argparse
from pathlib import Path

from wikidisputes_coding.external_paths import DEFAULT_PATHS_CONFIG, load_external_paths
from wikidisputes_coding.inventory import (
    build_inventory,
    default_inventory_targets,
    write_inventory_json,
    write_inventory_markdown,
)


DEFAULT_JSON_OUTPUT = Path("data/interim/external_inventory.json")
DEFAULT_MARKDOWN_OUTPUT = Path("docs/external_data_inventory.md")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Build a read-only metadata inventory of configured sibling resources."
    )
    parser.add_argument(
        "--paths-config",
        default=str(DEFAULT_PATHS_CONFIG),
        help="Local paths config. Defaults to configs/paths.local.yaml.",
    )
    parser.add_argument(
        "--json-output",
        default=str(DEFAULT_JSON_OUTPUT),
        help="Repo-local JSON output path.",
    )
    parser.add_argument(
        "--markdown-output",
        default=str(DEFAULT_MARKDOWN_OUTPUT),
        help="Repo-local Markdown output path.",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    paths = load_external_paths(Path(args.paths_config))
    targets = default_inventory_targets(paths)
    inventory = build_inventory(targets)
    write_inventory_json(inventory, Path(args.json_output))
    write_inventory_markdown(inventory, Path(args.markdown_output))
    print(f"wrote {args.json_output}")
    print(f"wrote {args.markdown_output}")
    print(f"files inventoried: {inventory['file_count']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
