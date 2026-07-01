from __future__ import annotations

import csv
from pathlib import Path

from wikidisputes_coding.context import (
    TARGET_END,
    TARGET_START,
    ContextOptions,
    approximate_token_count,
    build_context_for_target,
    build_contexts,
)


REPO_ROOT = Path(__file__).resolve().parents[1]


def test_context_includes_previous_n_and_no_future_utterances():
    rows = _rows()

    context = build_context_for_target(rows, "u3", options=ContextOptions(previous_n=2))

    assert context.context_unit_ids == ("u0", "u1", "u3")
    assert "Opening claim." in context.context_text
    assert "Target claim." in context.context_text
    assert "Future reply." not in context.context_text
    assert "[TARGET idx=3 unit=u3]" in context.context_text
    assert TARGET_START in context.context_text
    assert TARGET_END in context.context_text
    assert "Code only the target utterance" in context.context_text


def test_context_window_can_include_dispute_opening_outside_previous_n():
    rows = _rows()

    context = build_context_for_target(
        rows,
        "u4",
        options=ContextOptions(previous_n=1, include_dispute_opening=True),
    )

    assert context.context_unit_ids == ("u0", "u3", "u4")
    assert "Dispute opening." in context.context_text
    assert "Prior reply." not in context.context_text


def test_edit_summaries_are_excluded_from_prior_context_by_default():
    rows = _rows()

    default_context = build_context_for_target(rows, "u3", options=ContextOptions(previous_n=3))
    with_edits = build_context_for_target(
        rows,
        "u3",
        options=ContextOptions(previous_n=3, include_edit_summaries=True),
    )

    assert "Edit summary context." not in default_context.context_text
    assert default_context.context_unit_ids == ("u0", "u1", "u3")
    assert "Edit summary context." in with_edits.context_text
    assert with_edits.context_unit_ids == ("u0", "u1", "u2", "u3")


def test_speaker_metadata_is_optional():
    rows = _rows()

    without_metadata = build_context_for_target(
        rows,
        "u1",
        options=ContextOptions(previous_n=1, include_speaker_metadata=False),
    )
    with_metadata = build_context_for_target(
        rows,
        "u1",
        options=ContextOptions(previous_n=1, include_speaker_metadata=True),
    )

    assert "speaker=Alice" not in without_metadata.context_text
    assert "time=2026-01-01T00:01:00Z" not in without_metadata.context_text
    assert "speaker=Alice" in with_metadata.context_text
    assert "time=2026-01-01T00:01:00Z" in with_metadata.context_text


def test_hashes_are_deterministic_and_context_hash_changes_with_options():
    rows = _rows()

    first = build_context_for_target(rows, "u3", options=ContextOptions(previous_n=1))
    second = build_context_for_target(rows, "u3", options=ContextOptions(previous_n=1))
    wider = build_context_for_target(rows, "u3", options=ContextOptions(previous_n=2))

    assert first.input_hash == second.input_hash
    assert first.context_hash == second.context_hash
    assert first.input_hash == wider.input_hash
    assert first.context_hash != wider.context_hash
    assert len(first.input_hash) == 64
    assert len(first.context_hash) == 64


def test_truncation_flag_and_token_estimate():
    rows = _rows()

    context = build_context_for_target(
        rows,
        "u3",
        options=ContextOptions(previous_n=3, max_context_chars=90),
    )

    assert context.truncated is True
    assert "[TRUNCATED]" in context.context_text
    assert len(context.context_text) <= 90
    assert context.approx_token_count == approximate_token_count(context.context_text)


def test_build_contexts_groups_by_dispute_and_preserves_target_only_rule():
    rows = [
        *_rows(dispute_id="d1"),
        {
            "unit_id": "x0",
            "dispute_id": "d2",
            "utterance_index": "0",
            "username": "Other",
            "utterance_text": "Separate dispute opening.",
            "is_edit_summary": "false",
            "timestamp": "",
            "source_file": "fixture",
            "source_row_hash": "x0hash",
        },
    ]

    contexts = build_contexts(rows, options=ContextOptions(previous_n=1))

    by_unit = {context.unit_id: context for context in contexts}
    assert by_unit["u1"].context_unit_ids == ("u0", "u1")
    assert by_unit["x0"].context_unit_ids == ("x0",)
    assert "Separate dispute opening." not in by_unit["u1"].context_text
    assert all("Code only the target utterance" in item.context_text for item in contexts)


def test_context_builder_accepts_checked_in_synthetic_units():
    with (REPO_ROOT / "tests/fixtures/synthetic_units.csv").open(
        "r", encoding="utf-8", newline=""
    ) as handle:
        rows = list(csv.DictReader(handle))

    contexts = build_contexts(rows, options=ContextOptions(previous_n=2))

    assert len(contexts) == len(rows)
    third = next(context for context in contexts if context.unit_id == "syn_d1_u003")
    assert third.context_unit_ids == ("syn_d1_u001", "syn_d1_u002", "syn_d1_u003")
    assert "syn_d1_u004" not in third.context_text


def _rows(dispute_id: str = "d1") -> list[dict[str, str]]:
    return [
        {
            "unit_id": "u0",
            "dispute_id": dispute_id,
            "utterance_index": "0",
            "username": "Opener",
            "speaker_id": "s0",
            "utterance_text": "Dispute opening.",
            "is_edit_summary": "false",
            "timestamp": "2026-01-01T00:00:00Z",
            "source_file": "fixture",
            "source_row_hash": "u0hash",
        },
        {
            "unit_id": "u1",
            "dispute_id": dispute_id,
            "utterance_index": "1",
            "username": "Alice",
            "speaker_id": "s1",
            "utterance_text": "Opening claim.",
            "is_edit_summary": "false",
            "timestamp": "2026-01-01T00:01:00Z",
            "source_file": "fixture",
            "source_row_hash": "u1hash",
        },
        {
            "unit_id": "u2",
            "dispute_id": dispute_id,
            "utterance_index": "2",
            "username": "Editor",
            "speaker_id": "s2",
            "utterance_text": "Edit summary context.",
            "is_edit_summary": "true",
            "timestamp": "2026-01-01T00:02:00Z",
            "source_file": "fixture",
            "source_row_hash": "u2hash",
        },
        {
            "unit_id": "u3",
            "dispute_id": dispute_id,
            "utterance_index": "3",
            "username": "Bob",
            "speaker_id": "s3",
            "utterance_text": "Target claim.",
            "is_edit_summary": "false",
            "timestamp": "2026-01-01T00:03:00Z",
            "source_file": "fixture",
            "source_row_hash": "u3hash",
        },
        {
            "unit_id": "u4",
            "dispute_id": dispute_id,
            "utterance_index": "4",
            "username": "Cara",
            "speaker_id": "s4",
            "utterance_text": "Future reply.",
            "is_edit_summary": "false",
            "timestamp": "2026-01-01T00:04:00Z",
            "source_file": "fixture",
            "source_row_hash": "u4hash",
        },
    ]
