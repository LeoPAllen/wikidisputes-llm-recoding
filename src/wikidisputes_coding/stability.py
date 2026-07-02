from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from wikidisputes_coding.tables import CODING_RESULTS_JSONL, LLM_REQUESTS_JSONL, read_jsonl_table


@dataclass(frozen=True)
class StabilityReport:
    run_dirs: list[Path]
    report: dict[str, Any]
    report_path: Path | None = None


def build_stability_report(run_dirs: list[Path]) -> StabilityReport:
    if len(run_dirs) < 2:
        raise ValueError("stability report requires at least two run dirs")
    result_maps = [_result_map(run_dir) for run_dir in run_dirs]
    request_maps = [_request_map(run_dir) for run_dir in run_dirs]
    keys = sorted(set().union(*(set(mapping.keys()) for mapping in result_maps)))

    label_flips: list[dict[str, Any]] = []
    subdimension_instability: list[dict[str, Any]] = []
    prompt_instability: list[dict[str, Any]] = []
    for key in keys:
        labels_by_run = [mapping.get(key, set()) for mapping in result_maps]
        subdims_by_run = [_subdims_for_key(run_dir, key) for run_dir in run_dirs]
        prompt_hashes = [mapping.get(key, "") for mapping in request_maps]
        if len({tuple(sorted(labels)) for labels in labels_by_run}) > 1:
            label_flips.append(_issue("label_flip", key, labels_by_run, run_dirs))
        if len({tuple(sorted(subdims)) for subdims in subdims_by_run}) > 1:
            subdimension_instability.append(
                _issue("subdimension_instability", key, subdims_by_run, run_dirs)
            )
        if len(set(prompt_hashes)) > 1:
            prompt_instability.append(
                {
                    "issue": "prompt_instability",
                    "unit_id": key[0],
                    "task": key[1],
                    "prompt_hashes": dict(zip([str(path) for path in run_dirs], prompt_hashes)),
                }
            )

    report = {
        "run_dirs": [str(path) for path in run_dirs],
        "run_count": len(run_dirs),
        "label_flips": label_flips,
        "subdimension_instability": subdimension_instability,
        "prompt_instability": prompt_instability,
    }
    report_path = run_dirs[0] / "stability_report.json"
    report_path.write_text(json.dumps(report, sort_keys=True, indent=2), encoding="utf-8")
    return StabilityReport(run_dirs=run_dirs, report=report, report_path=report_path)


def _result_map(run_dir: Path) -> dict[tuple[str, str], set[str]]:
    rows = read_jsonl_table(run_dir / CODING_RESULTS_JSONL)
    mapping: dict[tuple[str, str], set[str]] = {}
    for row in rows:
        key = (str(row.get("unit_id", "")), str(row.get("task", "")))
        mapping.setdefault(key, set())
        if row.get("label") and row.get("value") is True:
            mapping[key].add(str(row["label"]))
    return mapping


def _request_map(run_dir: Path) -> dict[tuple[str, str], str]:
    rows = read_jsonl_table(run_dir / LLM_REQUESTS_JSONL)
    return {
        (str(row.get("unit_id", "")), str(row.get("task", ""))): str(row.get("prompt_hash", ""))
        for row in rows
    }


def _subdims_for_key(run_dir: Path, key: tuple[str, str]) -> set[str]:
    rows = read_jsonl_table(run_dir / CODING_RESULTS_JSONL)
    return {
        str(row.get("subdimension", ""))
        for row in rows
        if (str(row.get("unit_id", "")), str(row.get("task", ""))) == key
        and row.get("label")
        and row.get("value") is True
    }


def _issue(
    issue: str,
    key: tuple[str, str],
    values_by_run: list[set[str]],
    run_dirs: list[Path],
) -> dict[str, Any]:
    return {
        "issue": issue,
        "unit_id": key[0],
        "task": key[1],
        "values": {
            str(run_dir): sorted(values)
            for run_dir, values in zip(run_dirs, values_by_run)
        },
    }
