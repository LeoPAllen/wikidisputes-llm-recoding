from __future__ import annotations

import argparse
from pathlib import Path

from wikidisputes_coding.ingest.prepare import prepare_coding_units_from_config


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Prepare canonical coding unit tables from local no-API sources."
    )
    parser.add_argument("--config", required=True, help="Coding config YAML file.")
    args = parser.parse_args()

    units_path, gold_path, result = prepare_coding_units_from_config(Path(args.config))
    print(f"coding_units: {units_path}")
    print(f"gold_labels_long: {gold_path}")
    print(f"rows: {len(result.coding_units)}")
    for warning in result.warnings:
        print(f"warning: {warning}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
