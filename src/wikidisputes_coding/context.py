from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass
from typing import Any, Iterable

from wikidisputes_coding.ingest import normalize_text


TARGET_START = "<<< TARGET UTTERANCE START >>>"
TARGET_END = "<<< TARGET UTTERANCE END >>>"


@dataclass(frozen=True)
class ContextOptions:
    previous_n: int = 3
    include_dispute_opening: bool = False
    include_edit_summaries: bool = False
    include_speaker_metadata: bool = False
    max_context_chars: int | None = None
    truncation_policy: str = "tail"


@dataclass(frozen=True)
class UtteranceContext:
    unit_id: str
    dispute_id: str
    target_utterance_index: int
    context_text: str
    input_hash: str
    context_hash: str
    approx_token_count: int
    truncated: bool
    context_unit_ids: tuple[str, ...]


def build_contexts(
    coding_units: Iterable[dict[str, Any]],
    options: ContextOptions | None = None,
) -> list[UtteranceContext]:
    options = options or ContextOptions()
    units = [_normalize_unit(row, position) for position, row in enumerate(coding_units)]
    by_dispute: dict[str, list[dict[str, str]]] = {}
    for unit in units:
        by_dispute.setdefault(unit["dispute_id"], []).append(unit)

    contexts: list[UtteranceContext] = []
    for dispute_units in by_dispute.values():
        dispute_units.sort(key=lambda row: (_parse_int(row["utterance_index"]), row["_position"]))
        for target_position, target in enumerate(dispute_units):
            contexts.append(
                build_context_for_target(
                    dispute_units,
                    target["unit_id"],
                    options=options,
                    target_position=target_position,
                )
            )
    return contexts


def context_options_from_config(config: dict[str, Any]) -> ContextOptions:
    settings = config.get("context") or config.get("context_options") or {}
    if not isinstance(settings, dict):
        settings = {}
    include_previous = bool(settings.get("include_previous_utterances", True))
    previous_n = int(settings.get("previous_n", 3)) if include_previous else 0
    max_context_chars = settings.get("max_context_chars")
    if max_context_chars in {"", None} and settings.get("max_context_tokens") not in {"", None}:
        max_context_chars = int(settings["max_context_tokens"]) * 4
    return ContextOptions(
        previous_n=max(previous_n, 0),
        include_dispute_opening=bool(settings.get("include_dispute_opening", False)),
        include_edit_summaries=bool(settings.get("include_edit_summaries", False)),
        include_speaker_metadata=bool(settings.get("include_speaker_metadata", False)),
        max_context_chars=None if max_context_chars in {"", None} else int(max_context_chars),
        truncation_policy=str(settings.get("truncation_policy") or "tail"),
    )


def build_context_for_target(
    dispute_units: Iterable[dict[str, Any]],
    target_unit_id: str,
    options: ContextOptions | None = None,
    *,
    target_position: int | None = None,
) -> UtteranceContext:
    options = options or ContextOptions()
    units = [_normalize_unit(row, position) for position, row in enumerate(dispute_units)]
    units.sort(key=lambda row: (_parse_int(row["utterance_index"]), row["_position"]))

    if target_position is None:
        matching_positions = [
            position for position, row in enumerate(units) if row["unit_id"] == target_unit_id
        ]
        if not matching_positions:
            raise ValueError(f"target unit not found: {target_unit_id}")
        target_position = matching_positions[0]

    target = units[target_position]
    selected = _select_context_units(units, target_position, options)
    rendered = _render_context(selected, target["unit_id"], options)
    rendered, truncated = _truncate_context(
        rendered, options.max_context_chars, options.truncation_policy
    )

    context_unit_ids = tuple(row["unit_id"] for row in selected)
    return UtteranceContext(
        unit_id=target["unit_id"],
        dispute_id=target["dispute_id"],
        target_utterance_index=_parse_int(target["utterance_index"]),
        context_text=rendered,
        input_hash=_input_hash(target),
        context_hash=_stable_hash(rendered, length=None),
        approx_token_count=approximate_token_count(rendered),
        truncated=truncated,
        context_unit_ids=context_unit_ids,
    )


def approximate_token_count(text: str) -> int:
    if not text:
        return 0
    pieces = re.findall(r"\w+|[^\w\s]", text, flags=re.UNICODE)
    return max(1, round(len(pieces) * 1.15))


def _select_context_units(
    units: list[dict[str, str]],
    target_position: int,
    options: ContextOptions,
) -> list[dict[str, str]]:
    target = units[target_position]
    prior_units = units[:target_position]
    if not options.include_edit_summaries:
        prior_units = [row for row in prior_units if row["is_edit_summary"].lower() != "true"]

    selected = [] if options.previous_n <= 0 else prior_units[-options.previous_n :]
    if options.include_dispute_opening and units:
        opening = units[0]
        if opening["unit_id"] != target["unit_id"] and opening not in selected:
            if options.include_edit_summaries or opening["is_edit_summary"].lower() != "true":
                selected = [opening, *selected]

    return [*selected, target]


def _render_context(
    selected: list[dict[str, str]],
    target_unit_id: str,
    options: ContextOptions,
) -> str:
    lines = [
        "Context for utterance-level coding.",
        "Code only the target utterance. Prior utterances are context.",
        "",
    ]
    for row in selected:
        is_target = row["unit_id"] == target_unit_id
        if is_target:
            lines.append(TARGET_START)
        lines.append(
            _render_utterance(
                row,
                is_target=is_target,
                include_speaker_metadata=options.include_speaker_metadata,
            )
        )
        if is_target:
            lines.append(TARGET_END)
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def _render_utterance(
    row: dict[str, str], *, is_target: bool, include_speaker_metadata: bool
) -> str:
    role = "TARGET" if is_target else "CONTEXT"
    prefix = f"[{role} idx={row['utterance_index']} unit={row['unit_id']}]"
    details: list[str] = []
    if include_speaker_metadata:
        if row["username"]:
            details.append(f"speaker={row['username']}")
        if row["timestamp"]:
            details.append(f"time={row['timestamp']}")
        if row["is_edit_summary"].lower() == "true":
            details.append("edit_summary=true")
    detail_text = f" ({'; '.join(details)})" if details else ""
    return f"{prefix}{detail_text}\n{row['utterance_text']}"


def _truncate_context(
    text: str, max_context_chars: int | None, truncation_policy: str = "tail"
) -> tuple[str, bool]:
    if max_context_chars is None or len(text) <= max_context_chars:
        return text, False
    marker = "\n[TRUNCATED]\n"
    if max_context_chars <= len(marker):
        return marker[:max_context_chars], True
    if truncation_policy == "head":
        return marker + text[-(max_context_chars - len(marker)) :].lstrip(), True
    return text[: max_context_chars - len(marker)].rstrip() + marker, True


def _normalize_unit(row: dict[str, Any], position: int) -> dict[str, str]:
    unit_id = _string(row.get("unit_id")) or _stable_hash(
        row.get("source_file", ""),
        row.get("dispute_id", ""),
        row.get("utterance_index", position),
        row.get("utterance_text", ""),
    )
    return {
        "unit_id": unit_id,
        "dispute_id": _string(row.get("dispute_id")) or "unknown_dispute",
        "utterance_index": _string(row.get("utterance_index")) or str(position),
        "username": _string(row.get("username")) or _string(row.get("speaker_id")),
        "speaker_id": _string(row.get("speaker_id")),
        "utterance_text": normalize_text(row.get("utterance_text")),
        "is_edit_summary": _bool_string(row.get("is_edit_summary")),
        "timestamp": _string(row.get("timestamp")),
        "source_file": _string(row.get("source_file")),
        "source_row_hash": _string(row.get("source_row_hash")),
        "_position": str(position),
    }


def _input_hash(target: dict[str, str]) -> str:
    return _stable_hash(
        target["unit_id"],
        target["dispute_id"],
        target["utterance_index"],
        target["utterance_text"],
        target["source_file"],
        target["source_row_hash"],
        length=None,
    )


def _stable_hash(*parts: object, length: int | None = 16) -> str:
    payload = "\u241f".join("" if part is None else str(part) for part in parts)
    digest = hashlib.sha256(payload.encode("utf-8")).hexdigest()
    return digest if length is None else digest[:length]


def _parse_int(value: str) -> int:
    try:
        return int(float(value))
    except ValueError:
        return 0


def _string(value: Any) -> str:
    if value is None:
        return ""
    text = str(value)
    return "" if text.lower() in {"nan", "none", "null"} else text


def _bool_string(value: Any) -> str:
    text = _string(value).strip().lower()
    return "true" if text in {"1", "true", "yes", "y"} else "false"
