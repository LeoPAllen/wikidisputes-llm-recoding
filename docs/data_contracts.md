# Data Contracts

This document defines the first local, no-API contracts for transforming read-only sibling WikiDisputes/WikiTactics source files into canonical analysis tables.

The contracts are intentionally explicit about source roles. Raw full-corpus data remain in `../data` and are not copied into this repository. Any implementation must read sibling files as inputs and write only repo-local ignored outputs unless a future task explicitly changes that policy.

## Canonical Target Tables

The initial canonical target tables are:

1. `coding_units`
2. `gold_labels_long`
3. `source_disputes`
4. `prior_label_bridge`
5. `run_outputs`

## `coding_units`

One row per utterance-like unit to be coded or evaluated.

Required columns:

| Column | Description |
| --- | --- |
| `unit_id` | Stable deterministic identifier for the coding unit. Prefer a hash of source file, source row key, dispute id, and utterance index. |
| `dispute_id` | Stable dispute/conversation identifier such as `conv_id`, raw JSON dispute id, or a normalized section/dispute key. |
| `source_dataset` | Short dataset family name, for example `wikidisputes_escalated`, `wikidisputes_non_escalated`, `wikitactics`, or `qualitative_sequences`. |
| `page_title` | Wikipedia page title when available. |
| `utterance_index` | Zero-based utterance order within the dispute/conversation when available. |
| `speaker_id` | Stable speaker identifier when available. |
| `username` | Username or display name when available. |
| `utterance_text` | Text to be coded. This may contain talk-page utterance text or edit-summary text depending on source. |
| `is_edit_summary` | Boolean marking whether `utterance_text` came from edit summary material rather than talk-page discussion text. |
| `timestamp` | Source timestamp normalized to an ISO-like string where available. |
| `escalation_label` | Source escalation/non-escalation label when available. |
| `self_resolved_label` | Source self-resolution label or derived self-resolution marker when available. |
| `source_file` | Relative sibling source path, for example `../data/wikitactics.json`. |
| `source_row_hash` | Stable hash of source row/key fields used for reproducibility without storing raw input rows. |

Minimum constraints:

- `unit_id`, `source_dataset`, `source_file`, and `source_row_hash` are required.
- `utterance_text` is required for rows intended for coding.
- `source_file` must point to an approved sibling input listed in [source_file_map.md](source_file_map.md) or a documented successor.
- Raw row payloads and full source records must not be stored in this repo.

## `gold_labels_long`

One row per label assignment for a coding unit.

Required columns:

| Column | Description |
| --- | --- |
| `unit_id` | Foreign key to `coding_units.unit_id`. |
| `task` | Coding task, for example `knowledge_staking`, `knowledge_integration`, `control`, or `wikitactics_bridge`. |
| `label` | Label name or code as represented by the label system. |
| `value` | Label value. Use booleans, categorical strings, or numeric values consistently by task. |
| `subdimension` | Optional subdimension, for example `good_knowledge_staking`, `bad_knowledge_staking`, `implicit_alignment`, or `explicit_alignment`. |
| `codebook_version` | Codebook or mapping version used to interpret the label. |
| `annotator_id` | Human annotator, prior pipeline, or benchmark source identifier. |
| `source_label_system` | Label system provenance such as `wikitactics`, `dialogue_acts`, `dispute_resolution`, or `llm_recoding`. |

Minimum constraints:

- `unit_id`, `task`, `label`, `value`, `codebook_version`, and `source_label_system` are required.
- Labels imported from WikiTactics are bridge/benchmark labels only. They must not be treated as final theory labels for knowledge staking, knowledge integration, or controls without an explicit recoding step.

## `source_disputes`

One row per source dispute, conversation, page-section episode, or mediation case.

Expected columns:

| Column | Description |
| --- | --- |
| `dispute_id` | Stable dispute/conversation identifier. |
| `source_dataset` | Dataset family name. |
| `page_title` | Wikipedia page title or page list where available. |
| `start_timestamp` | Start time when available. |
| `end_timestamp` | End time when available. |
| `escalation_label` | Escalated/non-escalated label or outcome category where available. |
| `self_resolved_label` | Self-resolved marker where available. |
| `source_file` | Relative sibling source path. |
| `source_row_hash` | Stable hash of source row/key fields. |
| `metadata_json` | Optional compact structured metadata, excluding raw full text. |

## `prior_label_bridge`

Mapping table for prior label systems and derived columns. This table exists to make label provenance explicit.

Expected columns:

| Column | Description |
| --- | --- |
| `source_label_system` | Prior system name, for example `wikitactics` or `codex_label_mapping`. |
| `source_label` | Original source label or column name. |
| `bridge_task` | Intended bridge task such as `knowledge_staking`, `knowledge_integration`, `coordination`, `personal_attack`, or `control`. |
| `bridge_value` | Normalized bridge value when applicable. |
| `bridge_confidence` | Qualitative confidence such as `direct`, `derived`, `weak`, or `unknown`. |
| `notes` | Provenance and caveats. |
| `source_file` | Source mapping file, usually `../CODEX_STUFF/config/label_mapping.json` or a column profile. |

Important: WikiTactics labels are bridge/benchmark labels, not final theory labels. They can seed tests, sanity checks, examples, and prior-label comparisons, but final knowledge-staking and knowledge-integration labels require a project codebook and recoding process.

## `run_outputs`

One row per local run artifact.

Expected columns:

| Column | Description |
| --- | --- |
| `run_id` | Stable local run identifier. |
| `run_type` | Workflow type, for example `inventory`, `schema_check`, `sample_build`, or `offline_eval`. |
| `created_at` | UTC creation timestamp. |
| `input_manifest_hash` | Hash of source-map/config metadata used for the run. |
| `output_path` | Repo-local ignored path such as `outputs/` or `data/interim/`. |
| `status` | `success`, `failed`, or `partial`. |
| `notes` | Short notes, excluding raw data dumps. |

## Source Role Summary

| Source | Expected role |
| --- | --- |
| `../data/escalated.json` | Candidate canonical source for escalated dispute/conversation units and source disputes. |
| `../data/not_escalated.json` | Candidate canonical source for non-escalated dispute/conversation units and source disputes. |
| `../data/escalated_conversations_df.csv` | Candidate tabular source for escalated conversation coding units. |
| `../data/non_escalated_conversations_df.csv` | Candidate tabular source for non-escalated conversation coding units. |
| `../data/escalated_disputes_df.csv` | Candidate tabular source for escalated dispute metadata. |
| `../data/non_escalated_disputes_df.csv` | Candidate tabular source for non-escalated dispute metadata. |
| `../data/wikitactics.json` | Candidate WikiTactics source for utterances and bridge/benchmark labels. |
| `../data/wikitactics_df_full_clean.csv` | Candidate denormalized WikiTactics feature/label table for bridge labels and controls. |
| `../data/process_wikitactics_df.csv` | Prior processed WikiTactics table for bridge labels and quality checks. |
| `../data/sample_ks_for_gpt.csv` | Prior sample for knowledge-staking exploration; not canonical raw corpus input. |
| `../data/knowledge_staking_sequences.xlsx` | Prior qualitative/exploratory sequence artifact. |
| `../data/sequences_qualitative.xlsx` | Prior qualitative/exploratory sequence artifact. |
| `../CODEX_STUFF/config/label_mapping.json` | Prior label bridge/mapping source. |
| `../CODEX_STUFF/data_inventory/column_profiles/*.json` | Prior metadata and schema profile source; not raw data. |

## Implementation Rules

- Source files are read-only.
- Use the source map in `configs/source_files.example.yaml` as the tracked template for expected source roles.
- Tests must use synthetic fixtures or temporary directories, not sibling data.
- Generated run outputs belong in ignored paths such as `data/interim/`, `outputs/`, or `logs/`.
- API calls and remote model invocations are out of scope for these contracts.
