from __future__ import annotations

import argparse
from pathlib import Path

from wikidisputes_coding import __version__


DEFAULT_PATHS_CONFIG = Path("configs/paths.local.yaml")
EXTERNAL_PATH_KEYS = {
    "external_project_root",
    "external_data_dir",
    "external_codex_stuff_dir",
    "external_funding_dir",
}
EXTERNAL_LIST_KEYS = {"external_paper_dirs"}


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

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.command == "doctor":
        return doctor()
    if args.command == "validate-paths":
        return validate_paths(Path(args.paths_config))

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

    configured_paths = _read_external_paths(paths_config)
    if not configured_paths:
        print(f"no external paths found in: {paths_config}")
        return 1

    missing: list[Path] = []
    for configured_path in configured_paths:
        resolved = _resolve_configured_path(configured_path)
        status = "ok" if resolved.exists() else "missing"
        print(f"{status}: {configured_path} -> {resolved}")
        if not resolved.exists():
            missing.append(configured_path)

    if missing:
        print(f"status: failed ({len(missing)} missing path(s))")
        return 1

    print("status: ok")
    return 0


def _read_external_paths(paths_config: Path) -> list[Path]:
    paths: list[Path] = []
    current_list_key: str | None = None

    for raw_line in paths_config.read_text(encoding="utf-8").splitlines():
        line = raw_line.split("#", 1)[0].rstrip()
        if not line.strip():
            continue

        stripped = line.strip()
        if stripped.startswith("- ") and current_list_key in EXTERNAL_LIST_KEYS:
            paths.append(Path(_strip_yaml_scalar(stripped[2:])))
            continue

        current_list_key = None
        if ":" not in stripped:
            continue

        key, value = stripped.split(":", 1)
        key = key.strip()
        value = value.strip()

        if key in EXTERNAL_LIST_KEYS:
            current_list_key = key
            continue

        if key in EXTERNAL_PATH_KEYS and value:
            paths.append(Path(_strip_yaml_scalar(value)))

    return paths


def _strip_yaml_scalar(value: str) -> str:
    value = value.strip()
    if len(value) >= 2 and value[0] == value[-1] and value[0] in {"'", '"'}:
        return value[1:-1]
    return value


def _resolve_configured_path(configured_path: Path) -> Path:
    if configured_path.is_absolute():
        return configured_path
    return configured_path.resolve()


if __name__ == "__main__":
    raise SystemExit(main())
