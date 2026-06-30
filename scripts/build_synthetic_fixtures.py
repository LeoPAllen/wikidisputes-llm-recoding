#!/usr/bin/env python3
from __future__ import annotations

from wikidisputes_coding.fixture_builders import build_synthetic_fixtures


def main() -> int:
    units_path, gold_path = build_synthetic_fixtures()
    print(f"wrote {units_path}")
    print(f"wrote {gold_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
