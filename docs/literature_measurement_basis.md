# Literature And Measurement Basis

This note records the repo's measurement logic for implementation and auditability. It is not a literature review and does not add bibliographic claims beyond project-local documents.

## Measurement Logic

LLM labels are fallible measurements, not theoretical truth. A model output is an observed annotation produced under a specific codebook, prompt, schema, model profile, input context, and run configuration. It can be useful, but it is not self-validating.

The human-authored codebook controls construct meaning. Construct definitions, allowed labels, subdimensions, edge cases, and examples live in versioned codebook files. Model prompts and schemas must implement the codebook; they do not define the constructs independently.

WikiTactics is a benchmark and bridge source, not final ground truth for this project's theory labels. It can support fixture creation, bridge validation, sanity checks, and comparisons to prior label systems. Final claims about knowledge staking, knowledge integration, and discourse controls require labels coded under the project codebook.

Validation must compare against human-coded theory labels. Synthetic fixtures and WikiTactics bridge labels are useful engineering checks, but theory validation needs human-coded project labels with recorded codebook version and annotator/source provenance.

Prompt and model sensitivity should be reported. Runs that differ by prompt version, model profile, provider, context window, schema, or decoding settings should be treated as different measurement conditions. Stability reports should identify label flips, prompt hash changes, and model disagreement rather than hiding them.

Downstream sequence estimates should be checked for robustness to annotation choices. Sequence features and later statistical models should be rerun or stress-tested across plausible annotation variants, including low-confidence filtering, adjudicated versus unadjudicated labels, prompt/model alternatives, and unclear or parse-failed cases.

Cost controls are part of research design. Unit limits, task scope, model selection, batch preparation, cache use, retry limits, and cost caps shape what can be measured and remeasured. They should be documented before runs, preserved after runs, and treated as design constraints rather than operational afterthoughts.

## Required Provenance

Every coding run must preserve enough metadata to reconstruct the measurement condition:

- `codebook_version` and codebook hash.
- Prompt version or prompt template path, plus prompt hash and static-prefix hash.
- Schema version or schema path/hash.
- Model profile, provider, model alias, and any decoding defaults.
- Input unit ids, context hashes, input hashes, and context-window settings.
- Cost-control settings, including max units, retries, cache policy, and cost cap when applicable.
- Raw response paths, response hashes, parse status, and adjudication/failure routing.
- Run manifest path and run id.

Missing provenance should be treated as a measurement-quality problem.

## Implementation Guidance

- Keep codebook interpretation in versioned codebook files and schemas, not scattered through ad hoc script logic.
- Keep prompt rendering deterministic and hashable.
- Write raw responses and parsed long-format outputs for audit.
- Route parse failures, low-confidence cases, unclear cases, prompt instability, and model disagreement into adjudication.
- Keep full-corpus outputs and bulk generated artifacts in ignored repo-local directories.
- Do not treat a high agreement metric against bridge labels as construct validation.
- Do not compare sequence effects across runs unless differences in codebook, prompt, schema, model profile, and context handling are known.

## Funding Request Context

The local funding request frames the project as LLM-assisted recoding of WikiDisputes/WikiTactics data for dissertation research on Wikipedia dispute-resolution conversations. The implementation-relevant points are:

- Existing WikiDisputes and WikiTactics labels are valuable but do not directly define the project's knowledge staking and knowledge integration constructs.
- A theory-driven codebook is needed before scalable recoding.
- LLM coding is intended as an initial scalable measurement layer, followed by validation, sensitivity analysis, and adjudication of uncertain or inconsistent cases.
- Disputes should be coded as sequences, with utterances interpreted in prior conversational context.
- API budget and model choice affect pilot coding, first-pass coding, cross-model validation, adjudication, and reruns.

These points support the repository's current emphasis on codebook versioning, prompt/schema provenance, no-API smoke tests, guarded API pilots, validation, adjudication, sequence features, and cost controls.
