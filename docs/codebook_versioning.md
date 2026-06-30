# Codebook Versioning

This project uses versioned codebooks for all final theory labels and bridge labels.

Every output row that uses a codebook interpretation must record:

- `codebook_version`
- `codebook_hash`

## Version Format

Use semantic versions with a leading `v`, for example `v0.1.0`.

## Change Rules

- Patch version: typo fixes, formatting, broken links, or non-substantive wording that does not affect coding decisions.
- Minor version: clarified definitions, added examples, clarified edge cases, or added guidance that should improve consistency without changing construct meaning.
- Major version: changed ontology, changed construct meaning, changed unit of analysis, changed required output fields, or changed whether labels can co-occur.

## Hash Rule

The `codebook_hash` is the SHA-256 hash of the versioned codebook content listed in `codebooks/manifest.yaml`.

For `v0.1.0`, hash these files in path order:

1. `codebooks/v0.1.0/knowledge_staking.md`
2. `codebooks/v0.1.0/knowledge_integration.md`
3. `codebooks/v0.1.0/discourse_controls.md`
4. `codebooks/v0.1.0/wikitactics_bridge.md`
5. `codebooks/v0.1.0/examples.jsonl`

The manifest records the current hash. Outputs must copy the manifest hash exactly.

## Output Requirement

Any row in `gold_labels_long`, `prior_label_bridge`, or downstream coding output must include `codebook_version` and `codebook_hash`.

Bridge labels from WikiTactics or other prior systems must still record the project codebook version/hash when the bridge interpretation is used. They must also preserve `source_label_system`.

## Deprecation

Old versions remain in `codebooks/`. Do not rewrite prior version files except for patch-level corrections recorded in `CODEBOOK_CHANGELOG.md`. If construct meaning changes, create a new version directory.

## Relationship to WikiTactics

WikiTactics labels are bridge/benchmark labels, not final theory labels. They can be retained in `prior_label_bridge` and used for validation or comparison, but final knowledge staking, knowledge integration, and discourse control labels require explicit coding under a project codebook version.
