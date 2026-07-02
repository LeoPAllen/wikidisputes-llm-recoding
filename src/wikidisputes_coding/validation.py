from __future__ import annotations

import csv
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from wikidisputes_coding.tables import CODING_RESULTS_JSONL, read_jsonl_table


TASK_ALIASES = {"control": "discourse_controls"}
LABEL_ALIASES = {
    ("discourse_controls", "ad_hominem"): "ad_hominem_ad_argument",
    ("discourse_controls", "edit_proposal"): "policy_invocation",
}


@dataclass(frozen=True)
class ValidationReport:
    run_dir: Path
    gold_path: Path
    metrics: dict[str, Any]
    report_path: Path | None = None
    csv_path: Path | None = None


def validate_run(run_dir: Path, gold_path: Path) -> ValidationReport:
    predictions = _load_prediction_rows(run_dir)
    gold = _load_gold_rows(gold_path)
    unit_ids = sorted({row["unit_id"] for row in predictions} | {row["unit_id"] for row in gold})
    keys = sorted(_label_keys(predictions) | _label_keys(gold))

    per_label = [
        _metric_row(key, predictions, gold, unit_ids)
        for key in keys
    ]
    per_task = [
        _metric_row((task, "__any__"), predictions, gold, unit_ids)
        for task in sorted({key[0] for key in keys})
    ]
    overall = _micro_average(per_label)
    metrics = {
        "run_dir": str(run_dir),
        "gold_path": str(gold_path),
        "unit_count": len(unit_ids),
        "label_count": len(keys),
        "overall": overall,
        "per_task": per_task,
        "per_label": per_label,
        "notes": [
            "WikiTactics labels are bridge/benchmark signals, not final theory ground truth.",
            "Metrics treat long-format labels as many-to-many binary presence indicators.",
        ],
    }
    report_path = run_dir / "validation_report.json"
    report_path.write_text(json.dumps(metrics, sort_keys=True, indent=2), encoding="utf-8")
    csv_path = run_dir / "validation_report.csv"
    _write_metrics_csv(csv_path, per_task, per_label)
    return ValidationReport(
        run_dir=run_dir,
        gold_path=gold_path,
        metrics=metrics,
        report_path=report_path,
        csv_path=csv_path,
    )


def _load_prediction_rows(run_dir: Path) -> list[dict[str, Any]]:
    path = run_dir / CODING_RESULTS_JSONL
    rows = read_jsonl_table(path)
    return [_normalize_row(row) for row in rows if _truthy(row.get("value")) and row.get("label")]


def _load_gold_rows(gold_path: Path) -> list[dict[str, Any]]:
    with gold_path.open("r", encoding="utf-8-sig", newline="") as handle:
        rows = list(csv.DictReader(handle))
    return [_normalize_row(row) for row in rows if _truthy(row.get("value", True)) and row.get("label")]


def _normalize_row(row: dict[str, Any]) -> dict[str, Any]:
    task = TASK_ALIASES.get(str(row.get("task", "")), str(row.get("task", "")))
    label = str(row.get("label", ""))
    label = LABEL_ALIASES.get((task, label), label)
    return {
        **row,
        "unit_id": str(row.get("unit_id", "")),
        "task": task,
        "label": label,
    }


def _label_keys(rows: list[dict[str, Any]]) -> set[tuple[str, str]]:
    return {(row["task"], row["label"]) for row in rows if row.get("label")}


def _metric_row(
    key: tuple[str, str],
    predictions: list[dict[str, Any]],
    gold: list[dict[str, Any]],
    unit_ids: list[str],
) -> dict[str, Any]:
    task, label = key
    pred_units = _units_for_key(predictions, key)
    gold_units = _units_for_key(gold, key)
    tp = len(pred_units & gold_units)
    fp = len(pred_units - gold_units)
    fn = len(gold_units - pred_units)
    tn = len(set(unit_ids) - pred_units - gold_units)
    return {
        "task": task,
        "label": label,
        "support": len(gold_units),
        "predicted": len(pred_units),
        "true_positive": tp,
        "false_positive": fp,
        "false_negative": fn,
        "true_negative": tn,
        "precision": _safe_div(tp, tp + fp),
        "recall": _safe_div(tp, tp + fn),
        "f1": _f1(tp, fp, fn),
        "accuracy": _safe_div(tp + tn, len(unit_ids)) if unit_ids else None,
        "cohen_kappa": _cohen_kappa(tp, fp, fn, tn),
    }


def _units_for_key(rows: list[dict[str, Any]], key: tuple[str, str]) -> set[str]:
    task, label = key
    if label == "__any__":
        return {row["unit_id"] for row in rows if row["task"] == task}
    return {row["unit_id"] for row in rows if (row["task"], row["label"]) == key}


def _micro_average(rows: list[dict[str, Any]]) -> dict[str, Any]:
    tp = sum(row["true_positive"] for row in rows)
    fp = sum(row["false_positive"] for row in rows)
    fn = sum(row["false_negative"] for row in rows)
    tn = sum(row["true_negative"] for row in rows)
    total = tp + fp + fn + tn
    return {
        "precision": _safe_div(tp, tp + fp),
        "recall": _safe_div(tp, tp + fn),
        "f1": _f1(tp, fp, fn),
        "accuracy": _safe_div(tp + tn, total) if total else None,
        "cohen_kappa": _cohen_kappa(tp, fp, fn, tn),
    }


def _f1(tp: int, fp: int, fn: int) -> float | None:
    precision = _safe_div(tp, tp + fp)
    recall = _safe_div(tp, tp + fn)
    if precision is None or recall is None or precision + recall == 0:
        return None
    return 2 * precision * recall / (precision + recall)


def _cohen_kappa(tp: int, fp: int, fn: int, tn: int) -> float | None:
    total = tp + fp + fn + tn
    if total == 0:
        return None
    po = (tp + tn) / total
    pred_yes = (tp + fp) / total
    pred_no = (fn + tn) / total
    gold_yes = (tp + fn) / total
    gold_no = (fp + tn) / total
    pe = pred_yes * gold_yes + pred_no * gold_no
    if pe == 1:
        return None
    return (po - pe) / (1 - pe)


def _safe_div(num: int, den: int) -> float | None:
    return None if den == 0 else num / den


def _truthy(value: Any) -> bool:
    if isinstance(value, bool):
        return value
    return str(value).strip().lower() in {"1", "true", "yes", "y"}


def _write_metrics_csv(
    path: Path, per_task: list[dict[str, Any]], per_label: list[dict[str, Any]]
) -> None:
    rows = [
        {"level": "task", **row}
        for row in per_task
    ] + [
        {"level": "label", **row}
        for row in per_label
    ]
    fieldnames = [
        "level",
        "task",
        "label",
        "support",
        "predicted",
        "true_positive",
        "false_positive",
        "false_negative",
        "true_negative",
        "precision",
        "recall",
        "f1",
        "accuracy",
        "cohen_kappa",
    ]
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)
