# WikiTactics Bridge

Version: `v0.1.0`

## Definition

The WikiTactics bridge records how prior WikiTactics labels and related derived columns can be used as bridge/benchmark signals for this project.

WikiTactics labels are not final theory labels. They can support quality checks, benchmark comparisons, seed examples, and prior-label analysis, but final knowledge staking, knowledge integration, and control labels require this codebook and an explicit recoding workflow.

## Unit of Analysis

The primary unit is one utterance/comment.

Prior utterances are interpretive context. Bridge labels imported from WikiTactics should be attached to the target utterance represented in the source table, not to the surrounding conversation.

## Inclusion Rules

Create bridge records when:

- A WikiTactics source column or JSON label directly attaches to a target utterance.
- A prior label mapping in `../CODEX_STUFF/config/label_mapping.json` maps a WikiTactics label to a bridge category.
- A derived WikiTactics column such as `knowledge_staking`, `consensus_building`, `personal_attacks`, or `assent_presence` is used as a benchmark/proxy.
- A column profile or prior inventory is used as metadata to validate source expectations.

## Exclusion Rules

Do not treat bridge labels as final theory labels.

Do not import labels when:

- The row/unit match is ambiguous.
- The label is dispute-level but is being attached to an utterance without a documented rule.
- A binary fallback is available but an explicit source label contradicts it.
- The source is a prior sample artifact that is not canonical for the current workflow.

## Subdimensions

- `bridge_staking`: prior labels that may proxy staking-like moves.
- `bridge_integration`: prior labels that may proxy integration-like moves.
- `bridge_control`: prior labels that may proxy controls such as personal attack, repeated argument, derailing, or exit.
- `bridge_policy_or_warrant`: prior labels that may proxy policy, context, or warrant moves.
- `bridge_unknown`: prior labels retained for audit but not mapped to a theory construct.

## Co-occurrence Rules

Bridge labels can co-occur with final labels but must remain separately identified with `source_label_system = wikitactics` or another prior system.

When writing `gold_labels_long`, use a distinct task such as `wikitactics_bridge` for bridge labels. Final recoding tasks should use `knowledge_staking`, `knowledge_integration`, or `control`.

## Evidence-Span Requirement

Bridge records should preserve label provenance, source column, source value, and target `unit_id`. They do not need a new evidence span unless a human coder is adjudicating the bridge label.

If a bridge label is manually reviewed, record the minimal evidence span from the target utterance and keep the bridge provenance separate.

## Abstain/Unclear Policy

Use `bridge_unmapped` or abstain when:

- A source label has no defensible bridge mapping.
- A fallback binary column is too coarse for a theory construct.
- The row-to-unit linkage is uncertain.
- Prior labels conflict and no priority rule applies.

## Positive Examples

- A prior "counterargument with new evidence" label can be retained as a staking bridge signal.
- A prior "suggesting a compromise" label can be retained as an integration bridge signal.
- A prior personal attack label can be retained as a control bridge signal.
- A label-mapping JSON entry can create a `prior_label_bridge` row without becoming a final theory label.

## Negative Examples

- Do not convert every prior `knowledge_staking` binary value directly into final `knowledge_staking=true`.
- Do not treat `consensus_building` as final integration without reviewing the target utterance.
- Do not treat `escalation_label` as an utterance-level control.
- Do not infer self-resolution from `escalation_label=0` without dispute-level validation.

## Edge Cases

- **Multiple prior labels:** Retain all bridge labels in long format when possible; use priority only for derived single-state summaries.
- **Fallback columns:** Binary fallbacks are weaker than explicit source labels and should be marked as fallback-derived.
- **Disagreement hierarchy labels:** These may bridge to staking challenges or controls depending on content, but do not settle final labels.
- **Policy-like labels:** Contextualisation and policy references may bridge to staking warrants, integration clarification, or controls depending on target utterance use.
