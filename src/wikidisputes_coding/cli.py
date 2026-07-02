from __future__ import annotations

import argparse
import json
from pathlib import Path

from wikidisputes_coding import __version__
from wikidisputes_coding.adjudication import build_adjudication_queue
from wikidisputes_coding.audit import codebook_manifest_metadata
from wikidisputes_coding.batch import prepare_batch
from wikidisputes_coding.batch_results import parse_batch_results
from wikidisputes_coding.config import format_validation_result, validate_config
from wikidisputes_coding.cost import estimate_cost, format_cost_estimate
from wikidisputes_coding.external_paths import (
    DEFAULT_PATHS_CONFIG,
    read_external_paths,
    resolve_configured_path,
)
from wikidisputes_coding.features import build_sequence_features
from wikidisputes_coding.ingest.prepare import prepare_coding_units_from_config
from wikidisputes_coding.pilot_guard import format_shell_assignments, pilot_guard_config
from wikidisputes_coding.readiness import build_readiness_report
from wikidisputes_coding.runner import run_offline_coding
from wikidisputes_coding.stability import build_stability_report
from wikidisputes_coding.validation import validate_run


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

    run_parser = subparsers.add_parser(
        "run",
        help="Run an offline coding workflow with a deterministic provider.",
    )
    run_parser.add_argument(
        "--config",
        required=True,
        help="Coding config YAML file.",
    )
    run_parser.add_argument(
        "--provider",
        default="mock",
        choices=["mock"],
        help="Offline provider to use. Only mock is supported.",
    )
    run_parser.add_argument("--run-id", help="Explicit run id. Refuses to overwrite existing run dir.")

    estimate_parser = subparsers.add_parser(
        "estimate-cost",
        help="Estimate no-API request volume and approximate token/cost totals.",
    )
    estimate_parser.add_argument("--config", required=True, help="Coding config YAML file.")
    estimate_parser.add_argument("--pricing", help="Optional pricing YAML file.")
    estimate_parser.add_argument(
        "--override-cost-limit",
        action="store_true",
        help="Print the estimate even if it exceeds cost_controls.max_estimated_cost_eur.",
    )

    codebook_hash_parser = subparsers.add_parser(
        "codebook-hash",
        help="Compute the codebook hash from codebooks/manifest.yaml hash_scope.",
    )
    codebook_hash_parser.add_argument("--manifest", required=True, help="Codebook manifest YAML file.")

    readiness_parser = subparsers.add_parser(
        "readiness-report",
        help="Write a machine-readable no-API readiness report.",
    )
    readiness_parser.add_argument("--config", required=True, help="Coding config YAML file.")
    readiness_parser.add_argument(
        "--output",
        help="Output JSON path. Defaults to outputs/readiness/readiness_report.json.",
    )

    pilot_guard_parser = subparsers.add_parser(
        "pilot-guard-config",
        help="Render guarded-pilot config values parsed with the safe YAML loader.",
    )
    pilot_guard_parser.add_argument("--config", required=True, help="Pilot config YAML file.")
    pilot_guard_parser.add_argument("--task", required=True, help="Configured task.")
    pilot_guard_parser.add_argument(
        "--format",
        choices=["json", "shell"],
        default="json",
        help="Output format for script consumption.",
    )

    prepare_batch_parser = subparsers.add_parser(
        "prepare-batch",
        help="Prepare offline provider batch JSONL without submitting it.",
    )
    prepare_batch_parser.add_argument("--config", required=True, help="Coding config YAML file.")
    prepare_batch_parser.add_argument("--task", required=True, help="Configured task to prepare.")

    parse_batch_parser = subparsers.add_parser(
        "parse-batch-results",
        help="Parse completed provider batch result JSONL into run artifacts.",
    )
    parse_batch_parser.add_argument("--batch-dir", required=True, help="Prepared batch directory.")
    parse_batch_parser.add_argument("--results-jsonl", required=True, help="Completed provider result JSONL.")

    validate_run_parser = subparsers.add_parser(
        "validate-run",
        help="Validate long-format run results against long-format gold labels.",
    )
    validate_run_parser.add_argument("--run-dir", required=True, help="Run directory.")
    validate_run_parser.add_argument("--gold", required=True, help="Gold labels CSV.")

    stability_parser = subparsers.add_parser(
        "stability-report",
        help="Compare multiple run directories for prompt and label stability.",
    )
    stability_parser.add_argument("--runs", nargs="+", required=True, help="Run directories.")

    adjudication_parser = subparsers.add_parser(
        "build-adjudication-queue",
        help="Build an adjudication queue for a run directory.",
    )
    adjudication_parser.add_argument("--run-dir", required=True, help="Run directory.")

    features_parser = subparsers.add_parser(
        "build-features",
        help="Build downstream sequence features from a run directory.",
    )
    features_parser.add_argument("--run-dir", required=True, help="Run directory.")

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
    if args.command == "run":
        return run_command(Path(args.config), args.provider, args.run_id)
    if args.command == "estimate-cost":
        return estimate_cost_command(
            Path(args.config),
            Path(args.pricing) if args.pricing else None,
            args.override_cost_limit,
        )
    if args.command == "codebook-hash":
        return codebook_hash_command(Path(args.manifest))
    if args.command == "readiness-report":
        return readiness_report_command(
            Path(args.config),
            Path(args.output) if args.output else None,
        )
    if args.command == "pilot-guard-config":
        return pilot_guard_config_command(Path(args.config), args.task, args.format)
    if args.command == "prepare-batch":
        return prepare_batch_command(Path(args.config), args.task)
    if args.command == "parse-batch-results":
        return parse_batch_results_command(Path(args.batch_dir), Path(args.results_jsonl))
    if args.command == "validate-run":
        return validate_run_command(Path(args.run_dir), Path(args.gold))
    if args.command == "stability-report":
        return stability_report_command([Path(path) for path in args.runs])
    if args.command == "build-adjudication-queue":
        return build_adjudication_queue_command(Path(args.run_dir))
    if args.command == "build-features":
        return build_features_command(Path(args.run_dir))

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


def run_command(config_path: Path, provider: str, run_id: str | None = None) -> int:
    try:
        artifacts = run_offline_coding(config_path=config_path, provider_name=provider, run_id=run_id)
    except ValueError as exc:
        print(f"error: {exc}")
        return 1
    print(f"run_id: {artifacts.run_id}")
    print(f"manifest: {artifacts.manifest_path}")
    print(f"coding_results_long: {artifacts.coding_results_path}")
    print(f"llm_requests: {artifacts.llm_requests_path}")
    print(f"llm_responses: {artifacts.llm_responses_path}")
    print(f"raw_responses: {artifacts.raw_responses_dir}")
    print("status: ok")
    return 0


def estimate_cost_command(
    config_path: Path, pricing_path: Path | None = None, override_cost_limit: bool = False
) -> int:
    try:
        artifacts = estimate_cost(
            config_path=config_path,
            pricing_path=pricing_path,
            override_cost_limit=override_cost_limit,
        )
    except ValueError as exc:
        print(f"error: {exc}")
        return 1
    print(format_cost_estimate(artifacts))
    if artifacts.blocked:
        print("error: estimated EUR cost exceeds cost_controls.max_estimated_cost_eur")
        return 2
    return 0


def codebook_hash_command(manifest_path: Path) -> int:
    try:
        meta = codebook_manifest_metadata(manifest_path, Path.cwd())
    except (FileNotFoundError, ValueError) as exc:
        print(f"error: {exc}")
        return 1
    print(f"codebook_version: {meta['codebook_version']}")
    print(f"codebook_hash: {meta['codebook_hash']}")
    print(f"manifest_current_hash: {meta['codebook_manifest_current_hash']}")
    print(f"matches_manifest: {str(meta['codebook_hash_matches_manifest']).lower()}")
    print("status: ok" if meta["codebook_hash_matches_manifest"] else "status: warning")
    return 0 if meta["codebook_hash_matches_manifest"] else 1


def readiness_report_command(config_path: Path, output_path: Path | None = None) -> int:
    report = build_readiness_report(config_path=config_path, output_path=output_path)
    payload = {**report.report, "output_path": str(report.output_path)}
    print(json.dumps(payload, sort_keys=True, indent=2))
    return 0 if report.report["config_valid"] else 1


def pilot_guard_config_command(config_path: Path, task: str, output_format: str) -> int:
    try:
        values = pilot_guard_config(config_path, task)
    except ValueError as exc:
        print(f"error: {exc}")
        return 1
    if output_format == "shell":
        print(format_shell_assignments(values))
    else:
        print(json.dumps(values, sort_keys=True, indent=2))
    return 0


def prepare_batch_command(config_path: Path, task: str) -> int:
    try:
        artifacts = prepare_batch(config_path=config_path, task=task)
    except ValueError as exc:
        print(f"error: {exc}")
        return 1
    print(f"run_id: {artifacts.run_id}")
    print(f"batch_dir: {artifacts.batch_dir}")
    print(f"requests_jsonl: {artifacts.requests_jsonl_path}")
    print(f"batch_manifest: {artifacts.manifest_path}")
    print(f"cost_estimate: {artifacts.cost_estimate_path}")
    print("submitted: false")
    print("status: ok")
    return 0


def parse_batch_results_command(batch_dir: Path, results_jsonl: Path) -> int:
    try:
        artifacts = parse_batch_results(batch_dir=batch_dir, results_jsonl=results_jsonl)
    except (FileNotFoundError, KeyError, ValueError) as exc:
        print(f"error: {exc}")
        return 1
    print(f"run_id: {artifacts.run_id}")
    print(f"coding_results_long: {artifacts.coding_results_path}")
    print(f"llm_requests: {artifacts.llm_requests_path}")
    print(f"llm_responses: {artifacts.llm_responses_path}")
    print(f"raw_responses: {artifacts.raw_responses_dir}")
    print(f"parse_failed: {artifacts.parse_failed_dir}")
    print(f"adjudication_queue: {artifacts.adjudication_queue_path}")
    print(f"parsed: {artifacts.parsed_count}")
    print(f"failed: {artifacts.failure_count}")
    print("status: ok")
    return 0


def validate_run_command(run_dir: Path, gold_path: Path) -> int:
    report = validate_run(run_dir, gold_path)
    overall = report.metrics["overall"]
    print(f"validation_report: {report.report_path}")
    print(f"precision: {overall['precision']}")
    print(f"recall: {overall['recall']}")
    print(f"f1: {overall['f1']}")
    print("status: ok")
    return 0


def stability_report_command(run_dirs: list[Path]) -> int:
    report = build_stability_report(run_dirs)
    print(f"stability_report: {report.report_path}")
    print(f"label_flips: {len(report.report['label_flips'])}")
    print(f"subdimension_instability: {len(report.report['subdimension_instability'])}")
    print(f"prompt_instability: {len(report.report['prompt_instability'])}")
    print("status: ok")
    return 0


def build_adjudication_queue_command(run_dir: Path) -> int:
    queue = build_adjudication_queue(run_dir)
    print(f"adjudication_queue: {queue.queue_path}")
    print(f"items: {len(queue.rows)}")
    print("status: ok")
    return 0


def build_features_command(run_dir: Path) -> int:
    artifacts = build_sequence_features(run_dir)
    print(f"utterance_sequence_features: {artifacts.utterance_features_path}")
    print(f"dispute_sequence_features: {artifacts.dispute_features_path}")
    print(f"utterance_rows: {artifacts.utterance_count}")
    print(f"dispute_rows: {artifacts.dispute_count}")
    print("status: ok")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
