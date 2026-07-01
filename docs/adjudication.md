# Adjudication

The adjudication queue identifies units that should be reviewed by a human coder or adjudicator.

```sh
wikicode build-adjudication-queue --run-dir outputs/coding_runs/RUN_ID
```

The queue is written as:

- `outputs/coding_runs/RUN_ID/adjudication_queue.jsonl`

Current queue reasons:

- `parse_failure`: raw response could not be parsed as a structured result.
- `low_confidence`: confidence is below the local review threshold.
- `missing_evidence_span`: a positive label lacks a target-utterance evidence span.
- `unclear_true`: the model marked the output unclear.
- `prompt_instability`: the same unit/task has multiple prompt hashes.
- `model_disagreement`: multiple values appear for the same unit/task/label.
- `theoretically_important_sequence_position`: opening or early sequence positions are flagged for review.

Stability reports compare multiple run directories:

```sh
wikicode stability-report --runs outputs/coding_runs/RUN_A outputs/coding_runs/RUN_B
```

They flag label flips, subdimension instability, and prompt hash instability. These signals are review aids, not automatic truth labels.

WikiTactics remains a bridge/benchmark source, not final theory ground truth. Queue items derived from WikiTactics comparisons should be treated as audit prompts for project recoding, not as adjudicated labels.
