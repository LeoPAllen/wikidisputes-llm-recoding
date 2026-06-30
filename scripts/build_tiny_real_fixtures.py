#!/usr/bin/env python3
from __future__ import annotations

import argparse
from pathlib import Path

from wikidisputes_coding.external_paths import DEFAULT_PATHS_CONFIG
from wikidisputes_coding.fixture_builders import build_tiny_real_fixtures


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Build tiny sanitized real-data fixtures from read-only sibling sources."
    )
    parser.add_argument(
        "--paths-config",
        default=str(DEFAULT_PATHS_CONFIG),
        help="Local paths config. Defaults to configs/paths.local.yaml.",
    )
    parser.add_argument(
        "--redact-usernames",
        action="store_true",
        help="Replace usernames with stable pseudonyms.",
    )
    parser.add_argument(
        "--max-disputes",
        type=int,
        default=3,
        help="Maximum number of disputes to include.",
    )
    parser.add_argument(
        "--max-utterances",
        type=int,
        default=15,
        help="Maximum number of utterances to include.",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    units_path, gold_path, row_count = build_tiny_real_fixtures(
        paths_config=Path(args.paths_config),
        redact_usernames=args.redact_usernames,
        max_disputes=args.max_disputes,
        max_utterances=args.max_utterances,
    )
    print(f"wrote {units_path}")
    print(f"wrote {gold_path}")
    print(f"utterances: {row_count}")
    if row_count == 0:
        print("no external source rows found; wrote headers only")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
