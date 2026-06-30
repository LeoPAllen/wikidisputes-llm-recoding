# Source File Map

This map records the known sibling files and how they should be treated by local no-API workflows. It is a contract for source roles, not a command to copy data into this repository.

The sibling source files remain read-only. Implementations should use relative paths from the repo root and should write only ignored repo-local outputs.

## Canonical Source Map

| Source file | Format | Inventory rows/length | Expected role | Canonical targets | Notes |
| --- | --- | ---: | --- | --- | --- |
| `../data/escalated.json` | JSON | 217 | Candidate input | `coding_units`, `source_disputes` | JSON top-level keys are `conversation` and `dispute`; use as an escalated source when nested structure is needed. |
| `../data/not_escalated.json` | JSON | 9006 | Candidate input | `coding_units`, `source_disputes` | Large JSON; inspect with streaming or metadata-first scripts. Do not load just to sample raw text. |
| `../data/escalated_conversations_df.csv` | CSV | 4441 | Candidate input | `coding_units` | Columns include `id`, `user`, `time`, `type`, `reply_to`, `text`, `toxicity`, `severe_toxicity`, `conv_id`, and `pagetitle`. |
| `../data/non_escalated_conversations_df.csv` | CSV | 133019 | Candidate input | `coding_units` | Large tabular source for non-escalated utterances; summarize before processing. |
| `../data/escalated_disputes_df.csv` | CSV | 217 | Candidate input | `source_disputes` | Columns include `date`, `filer`, `id`, `mediator`, `outcome`, `pages`, `url`, `users`, and `timestamp`. |
| `../data/non_escalated_disputes_df.csv` | CSV | 9006 | Candidate input | `source_disputes` | Columns include `before`, `after`, `sec_name`, `pagetitle`, `tag_name`, `start_timestamp`, and `end_timestamp`. |
| `../data/wikitactics.json` | JSON | 213 | Candidate input | `coding_units`, `gold_labels_long`, `prior_label_bridge` | WikiTactics utterances and labels are bridge/benchmark material, not final theory labels. |
| `../data/wikitactics_df_full_clean.csv` | CSV | 3865 | Candidate input | `coding_units`, `gold_labels_long`, `prior_label_bridge` | Denormalized WikiTactics table with dialogue, disagreement hierarchy, consensus, knowledge-staking, and control columns. |
| `../data/process_wikitactics_df.csv` | CSV | 3765 | Prior processed input | `gold_labels_long`, `prior_label_bridge` | Prior processed WikiTactics table useful for label bridge checks and regressions. |
| `../data/sample_ks_for_gpt.csv` | CSV | 1044735 | Prior output | `prior_label_bridge` | Prior knowledge-staking sample artifact. Do not treat as canonical full-corpus input. |
| `../data/knowledge_staking_sequences.xlsx` | XLSX | 0 | Prior qualitative artifact | `prior_label_bridge` | Prior sequence artifact; previous inventory reported no parseable columns with row 1 as header. |
| `../data/sequences_qualitative.xlsx` | XLSX | 29 | Prior qualitative artifact | `prior_label_bridge` | Prior qualitative workbook; previous inventory warned some sheets may have data rows as headers. |
| `../CODEX_STUFF/config/label_mapping.json` | JSON | 1 mapping file | Prior label bridge | `prior_label_bridge` | Source of prior label-to-category mappings and fallbacks. |
| `../CODEX_STUFF/data_inventory/column_profiles/*.json` | JSON | metadata files | Prior metadata | `prior_label_bridge`, validation only | Prior column profiles, row counts, dtypes, missingness, and warnings. These are metadata, not raw data. |

## Target Table Routing

| Target table | Primary sources | Secondary or bridge sources |
| --- | --- | --- |
| `coding_units` | `escalated.json`, `not_escalated.json`, `escalated_conversations_df.csv`, `non_escalated_conversations_df.csv`, `wikitactics.json`, `wikitactics_df_full_clean.csv` | `process_wikitactics_df.csv` for cross-checks only |
| `gold_labels_long` | Future project recoding outputs | `wikitactics.json`, `wikitactics_df_full_clean.csv`, `process_wikitactics_df.csv` as bridge/benchmark labels |
| `source_disputes` | `escalated_disputes_df.csv`, `non_escalated_disputes_df.csv`, dispute objects inside `escalated.json` and `not_escalated.json` | Conversation tables for cross-checking `conv_id` and page title coverage |
| `prior_label_bridge` | `../CODEX_STUFF/config/label_mapping.json`, WikiTactics label columns, column profiles | Qualitative sequence workbooks and prior knowledge-staking samples |
| `run_outputs` | Local generated outputs only | Inventory/config hashes for provenance |

## WikiTactics Label Rule

WikiTactics labels are bridge/benchmark labels. They can support source validation, benchmark comparisons, and early smoke tests, but they are not final theory labels for this project. Final theory labels for knowledge staking, knowledge integration, and controls must come from the project codebook and explicit recoding workflow.

## Handling Notes

- Treat `../data/not_escalated.json`, `../data/non_escalated_conversations_df.csv`, and `../data/sample_ks_for_gpt.csv` as large files. Use streaming, chunked, or metadata-first inspection.
- Never commit source rows, raw text samples, or full-corpus derivatives.
- Keep machine-specific local source paths in ignored local config files.
- Keep generated inventories and run outputs in ignored repo-local paths unless they are deliberately lightweight documentation like this map.
