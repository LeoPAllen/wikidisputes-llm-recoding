# Offline Batch Mode

Batch mode prepares provider request files and parses completed result files without submitting API jobs.

## Prepare Requests

```sh
wikicode prepare-batch --config configs/coding.default.yaml --task knowledge_staking
```

The command writes under ignored repo-local `outputs/batch_runs/{run_id}/`:

- `{task}_requests.jsonl`: one request per coding unit.
- `batch_manifest.json`: run id, task, request count, model profile, model alias, and `submitted=false`.
- `cost_estimate.json`: approximate prompt characters/tokens. It does not apply provider pricing.
- `llm_requests.jsonl`: canonical request metadata table used by local runs.

Each request has a `custom_id` formatted as:

```text
{run_id}::{unit_id}::{task}
```

The request body includes the configured model alias from `model_profiles`, the rendered system/user messages, JSON response formatting, and metadata for run id, unit id, task, prompt hash, codebook hash, schema hash, model profile, and model alias.

## Submit Elsewhere

This repository does not submit the batch file. Upload/submission, provider job ids, credentials, and remote polling remain outside this no-API workflow unless a later task explicitly authorizes them.

## Parse Results

After a provider returns completed JSONL, parse it with:

```sh
wikicode parse-batch-results \
  --batch-dir outputs/batch_runs/RUN_ID \
  --results-jsonl path/to/provider_results.jsonl
```

The parser accepts common result shapes:

- OpenAI-style batch lines with `response.body.choices[0].message.content`.
- Lines with `output_text`, `content`, or `response_text`.

Parsed outputs are validated through the same structured parser used by `wikicode run`. Successful rows write the normal run artifacts in the batch directory:

- `coding_results_long.jsonl`
- `llm_requests.jsonl`
- `llm_responses.jsonl`
- `raw_responses/*.json`
- `manifest.json`

Failed lines write to `parse_failed/*.json` and are also routed into `adjudication_queue.jsonl` with `reason=parse_failure`.

## Guardrails

- `prepare-batch` performs no network calls and sets `submitted=false`.
- API keys, provider job ids, and credential-bearing request headers must not be stored in tracked files.
- Raw full-corpus data and bulk generated artifacts remain outside git or under ignored repo-local output directories.
