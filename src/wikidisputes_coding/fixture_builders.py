from __future__ import annotations

import csv
import hashlib
from dataclasses import dataclass
from pathlib import Path

from wikidisputes_coding.external_paths import DEFAULT_PATHS_CONFIG, load_external_paths


FIXTURE_DIR = Path("tests/fixtures")
SYNTHETIC_UNITS_PATH = FIXTURE_DIR / "synthetic_units.csv"
SYNTHETIC_GOLD_PATH = FIXTURE_DIR / "synthetic_gold.csv"
TINY_REAL_UNITS_PATH = FIXTURE_DIR / "tiny_real_units.csv"
TINY_REAL_GOLD_PATH = FIXTURE_DIR / "tiny_real_gold_bridge.csv"
MAX_TEXT_CHARS = 96

UNIT_COLUMNS = [
    "unit_id",
    "dispute_id",
    "source_dataset",
    "page_title",
    "utterance_index",
    "speaker_id",
    "username",
    "utterance_text",
    "is_edit_summary",
    "timestamp",
    "escalation_label",
    "self_resolved_label",
    "source_file",
    "source_row_hash",
]

GOLD_COLUMNS = [
    "unit_id",
    "task",
    "label",
    "value",
    "subdimension",
    "codebook_version",
    "annotator_id",
    "source_label_system",
]


@dataclass(frozen=True)
class SyntheticUtterance:
    unit_id: str
    dispute_id: str
    page_title: str
    utterance_index: int
    username: str
    utterance_text: str
    timestamp: str
    escalation_label: str
    self_resolved_label: str
    labels: tuple[tuple[str, str, str, str], ...]


def build_synthetic_fixtures(
    output_dir: Path = FIXTURE_DIR,
) -> tuple[Path, Path]:
    units = synthetic_utterances()
    unit_rows = [_unit_row_from_synthetic(unit) for unit in units]
    gold_rows = [
        _gold_row(unit.unit_id, task, label, value, subdimension)
        for unit in units
        for task, label, value, subdimension in unit.labels
    ]

    units_path = output_dir / "synthetic_units.csv"
    gold_path = output_dir / "synthetic_gold.csv"
    write_csv(units_path, UNIT_COLUMNS, unit_rows)
    write_csv(gold_path, GOLD_COLUMNS, gold_rows)
    return units_path, gold_path


def build_tiny_real_fixtures(
    paths_config: Path = DEFAULT_PATHS_CONFIG,
    output_dir: Path = FIXTURE_DIR,
    redact_usernames: bool = False,
    max_disputes: int = 3,
    max_utterances: int = 15,
) -> tuple[Path, Path, int]:
    external_paths = load_external_paths(paths_config)
    data_dir = external_paths.data_dir
    candidate_files = [
        (data_dir / "escalated_conversations_df.csv", "wikidisputes_escalated"),
        (data_dir / "non_escalated_conversations_df.csv", "wikidisputes_non_escalated"),
        (data_dir / "wikitactics_df_full_clean.csv", "wikitactics"),
        (data_dir / "process_wikitactics_df.csv", "wikitactics"),
    ]

    unit_rows: list[dict[str, str]] = []
    gold_rows: list[dict[str, str]] = []
    seen_disputes: set[str] = set()

    for source_path, source_dataset in candidate_files:
        if len(unit_rows) >= max_utterances:
            break
        if not source_path.exists():
            continue
        for row_index, row in _iter_csv_rows(source_path):
            dispute_id = _first_present(row, ["conv_id", "raw_conv_id", "id"])
            if not dispute_id:
                dispute_id = f"{source_path.stem}:{row_index}"
            if dispute_id not in seen_disputes and len(seen_disputes) >= max_disputes:
                continue
            seen_disputes.add(dispute_id)

            unit_id = _stable_id(
                source_dataset,
                str(source_path),
                dispute_id,
                str(row_index),
                _first_present(row, ["id", "original_id"]),
            )
            username = _first_present(row, ["username", "user"])
            if redact_usernames and username:
                username = f"user_{_stable_id(username)[:8]}"

            text = sanitize_text(_first_present(row, ["text", "clean_text", "raw_text"]))
            source_file = _source_file_label(source_path)
            unit_rows.append(
                {
                    "unit_id": unit_id,
                    "dispute_id": dispute_id,
                    "source_dataset": source_dataset,
                    "page_title": _first_present(row, ["pagetitle", "page_title"]),
                    "utterance_index": str(row_index),
                    "speaker_id": username,
                    "username": username,
                    "utterance_text": text,
                    "is_edit_summary": "false",
                    "timestamp": _first_present(row, ["time", "timestamp", "cut_timestamp"]),
                    "escalation_label": _first_present(row, ["escalation_label"]),
                    "self_resolved_label": "",
                    "source_file": source_file,
                    "source_row_hash": _row_hash(row),
                }
            )
            gold_rows.extend(_bridge_gold_rows(unit_id, row))
            if len(unit_rows) >= max_utterances:
                break

    units_path = output_dir / "tiny_real_units.csv"
    gold_path = output_dir / "tiny_real_gold_bridge.csv"
    write_csv(units_path, UNIT_COLUMNS, unit_rows)
    write_csv(gold_path, GOLD_COLUMNS, gold_rows)
    return units_path, gold_path, len(unit_rows)


def synthetic_utterances() -> list[SyntheticUtterance]:
    return [
        SyntheticUtterance(
            "syn_d1_u001",
            "syn_dispute_1",
            "Example_page_alpha",
            0,
            "UserA",
            "The source says the date changed after the policy update.",
            "2026-01-01T10:00:00Z",
            "0",
            "",
            (("knowledge_staking", "staking", "true", "evidence_reference"),),
        ),
        SyntheticUtterance(
            "syn_d1_u002",
            "syn_dispute_1",
            "Example_page_alpha",
            1,
            "UserB",
            "I agree with that evidence and will align the lead sentence.",
            "2026-01-01T10:02:00Z",
            "0",
            "",
            (("knowledge_integration", "integration", "true", "explicit_alignment"),),
        ),
        SyntheticUtterance(
            "syn_d1_u003",
            "syn_dispute_1",
            "Example_page_alpha",
            2,
            "UserA",
            "The archive confirms the date, and your wording makes the context clearer.",
            "2026-01-01T10:04:00Z",
            "0",
            "",
            (
                ("knowledge_staking", "staking", "true", "evidence_reference"),
                ("knowledge_integration", "integration", "true", "explicit_alignment"),
            ),
        ),
        SyntheticUtterance(
            "syn_d1_u004",
            "syn_dispute_1",
            "Example_page_alpha",
            3,
            "UserC",
            "Please stop changing this line.",
            "2026-01-01T10:06:00Z",
            "0",
            "",
            (),
        ),
        SyntheticUtterance(
            "syn_d2_u001",
            "syn_dispute_2",
            "Example_page_beta",
            0,
            "UserD",
            "Only an amateur would miss the citation, but the source supports option B.",
            "2026-01-02T11:00:00Z",
            "1",
            "",
            (
                ("knowledge_staking", "staking", "true", "evidence_reference"),
                ("control", "ad_hominem", "true", "personal_attack"),
            ),
        ),
        SyntheticUtterance(
            "syn_d2_u002",
            "syn_dispute_2",
            "Example_page_beta",
            1,
            "UserE",
            "You already said that same point twice without adding new evidence.",
            "2026-01-02T11:03:00Z",
            "1",
            "",
            (("control", "repeated_argument", "true", "discussion_quality"),),
        ),
        SyntheticUtterance(
            "syn_d2_u003",
            "syn_dispute_2",
            "Example_page_beta",
            2,
            "UserD",
            "I can support a compromise if we keep the cited sentence and shorten the claim.",
            "2026-01-02T11:06:00Z",
            "1",
            "1",
            (
                ("knowledge_integration", "integration", "true", "compromise"),
                ("control", "edit_proposal", "true", "compromise"),
            ),
        ),
        SyntheticUtterance(
            "syn_d3_u001",
            "syn_dispute_3",
            "Example_page_gamma",
            0,
            "UserF",
            "The table should mention the secondary source before the blog.",
            "2026-01-03T12:00:00Z",
            "0",
            "",
            (("knowledge_staking", "staking", "true", "source_quality"),),
        ),
        SyntheticUtterance(
            "syn_d3_u002",
            "syn_dispute_3",
            "Example_page_gamma",
            1,
            "UserG",
            "That order works for me because it reflects source reliability.",
            "2026-01-03T12:02:00Z",
            "0",
            "",
            (("knowledge_integration", "integration", "true", "implicit_alignment"),),
        ),
        SyntheticUtterance(
            "syn_d3_u003",
            "syn_dispute_3",
            "Example_page_gamma",
            2,
            "UserF",
            "I updated the table with the secondary source first.",
            "2026-01-03T12:05:00Z",
            "0",
            "1",
            (("control", "edit_proposal", "true", "implemented_edit"),),
        ),
        SyntheticUtterance(
            "syn_d3_u004",
            "syn_dispute_3",
            "Example_page_gamma",
            3,
            "UserH",
            "Thanks.",
            "2026-01-03T12:07:00Z",
            "0",
            "1",
            (),
        ),
        SyntheticUtterance(
            "syn_d3_u005",
            "syn_dispute_3",
            "Example_page_gamma",
            4,
            "UserG",
            "The final wording integrates both concerns and keeps the citation.",
            "2026-01-03T12:09:00Z",
            "0",
            "1",
            (
                ("knowledge_staking", "staking", "true", "citation_retained"),
                ("knowledge_integration", "integration", "true", "synthesis"),
            ),
        ),
    ]


def write_csv(path: Path, fieldnames: list[str], rows: list[dict[str, str]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def sanitize_text(text: str, max_chars: int = MAX_TEXT_CHARS) -> str:
    compact = " ".join((text or "").split())
    if len(compact) <= max_chars:
        return compact
    return compact[: max_chars - 1].rstrip() + "..."


def _unit_row_from_synthetic(unit: SyntheticUtterance) -> dict[str, str]:
    source_file = "synthetic://handauthored"
    return {
        "unit_id": unit.unit_id,
        "dispute_id": unit.dispute_id,
        "source_dataset": "synthetic",
        "page_title": unit.page_title,
        "utterance_index": str(unit.utterance_index),
        "speaker_id": unit.username,
        "username": unit.username,
        "utterance_text": unit.utterance_text,
        "is_edit_summary": "false",
        "timestamp": unit.timestamp,
        "escalation_label": unit.escalation_label,
        "self_resolved_label": unit.self_resolved_label,
        "source_file": source_file,
        "source_row_hash": _stable_id(source_file, unit.unit_id, unit.utterance_text),
    }


def _gold_row(
    unit_id: str, task: str, label: str, value: str, subdimension: str
) -> dict[str, str]:
    return {
        "unit_id": unit_id,
        "task": task,
        "label": label,
        "value": value,
        "subdimension": subdimension,
        "codebook_version": "synthetic_v1",
        "annotator_id": "fixture_author",
        "source_label_system": "synthetic_theory_fixture",
    }


def _bridge_gold_rows(unit_id: str, row: dict[str, str]) -> list[dict[str, str]]:
    bridge_columns = [
        "rebuttal_labels",
        "coordination_labels",
        "consensus_building",
        "knowledge_staking",
        "good_knowledge_staking",
        "bad_knowledge_staking",
        "personal_attacks",
        "three_state_label",
    ]
    rows: list[dict[str, str]] = []
    for column in bridge_columns:
        value = row.get(column, "")
        if value in {"", None}:
            continue
        rows.append(
            {
                "unit_id": unit_id,
                "task": "wikitactics_bridge",
                "label": column,
                "value": sanitize_text(str(value), max_chars=48),
                "subdimension": "",
                "codebook_version": "wikitactics_bridge_v1",
                "annotator_id": "prior_pipeline",
                "source_label_system": "wikitactics",
            }
        )
    return rows


def _iter_csv_rows(path: Path) -> list[tuple[int, dict[str, str]]]:
    rows: list[tuple[int, dict[str, str]]] = []
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        for row_index, row in enumerate(reader):
            rows.append((row_index, {key: value or "" for key, value in row.items()}))
            if len(rows) >= 100:
                break
    return rows


def _first_present(row: dict[str, str], keys: list[str]) -> str:
    for key in keys:
        value = row.get(key, "")
        if value not in {"", None}:
            return str(value)
    return ""


def _stable_id(*parts: str) -> str:
    payload = "\u241f".join(parts)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()[:16]


def _row_hash(row: dict[str, str]) -> str:
    keys = sorted(key for key in row.keys() if key)
    payload = "\n".join(f"{key}={row.get(key, '')}" for key in keys)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def _source_file_label(path: Path) -> str:
    parts = path.parts
    if "data" in parts:
        index = parts.index("data")
        return "../" + "/".join(parts[index:])
    return str(path)
