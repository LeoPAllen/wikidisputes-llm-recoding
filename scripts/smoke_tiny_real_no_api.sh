#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

CONFIG_PATH="configs/coding.tiny_real.example.yaml"
PATHS_CONFIG="configs/paths.local.yaml"
UNITS_PATH="tests/fixtures/tiny_real_units.csv"
GOLD_PATH="tests/fixtures/tiny_real_gold_bridge.csv"
TASK_FOR_COST="knowledge_staking"
MAX_DISPUTES="${MAX_DISPUTES:-3}"
MAX_UTTERANCES="${MAX_UTTERANCES:-15}"
REDACT_USERNAMES="${REDACT_USERNAMES:-1}"

fail() {
  printf 'error: %s\n' "$*" >&2
  exit 1
}

need_file() {
  if [[ ! -f "$1" ]]; then
    fail "required file not found: $1"
  fi
}

resolve_wikicode() {
  if command -v wikicode >/dev/null 2>&1; then
    command -v wikicode
    return
  fi
  if [[ -x ".venv/bin/wikicode" ]]; then
    printf '%s\n' ".venv/bin/wikicode"
    return
  fi
  fail "wikicode not found. Activate an environment with wikidisputes-coding installed, or run python -m pip install -e '.[dev]'."
}

resolve_python() {
  if [[ -x ".venv/bin/python" ]]; then
    printf '%s\n' ".venv/bin/python"
    return
  fi
  if command -v python3 >/dev/null 2>&1; then
    command -v python3
    return
  fi
  if command -v python >/dev/null 2>&1; then
    command -v python
    return
  fi
  fail "python not found. Activate a Python environment before running this script."
}

extract_value() {
  local key="$1"
  awk -F': ' -v key="$key" '$1 == key {print $2; exit}'
}

configured_data_dir() {
  local value
  value="$(awk -F':' '$1 ~ /^[[:space:]]*external_data_dir[[:space:]]*$/ {print $2; exit}' "$PATHS_CONFIG" | xargs)"
  if [[ -z "$value" ]]; then
    value="../data"
  fi
  value="${value%\"}"
  value="${value#\"}"
  value="${value%\'}"
  value="${value#\'}"
  if [[ "$value" = /* ]]; then
    printf '%s\n' "$value"
  else
    printf '%s\n' "$ROOT_DIR/$value"
  fi
}

candidate_data_available() {
  local data_dir="$1"
  [[ -f "$data_dir/escalated_conversations_df.csv" ]] && return 0
  [[ -f "$data_dir/non_escalated_conversations_df.csv" ]] && return 0
  [[ -f "$data_dir/wikitactics_df_full_clean.csv" ]] && return 0
  [[ -f "$data_dir/process_wikitactics_df.csv" ]] && return 0
  return 1
}

csv_data_rows() {
  local path="$1"
  if [[ ! -f "$path" ]]; then
    printf '0\n'
    return
  fi
  awk 'END {if (NR > 0) print NR - 1; else print 0}' "$path"
}

run_step() {
  printf '\n==> %s\n' "$1"
}

need_file "$CONFIG_PATH"
need_file "scripts/build_tiny_real_fixtures.py"

WIKICODE="$(resolve_wikicode)"
PYTHON_BIN="$(resolve_python)"

export PYTHONPATH="$ROOT_DIR/src${PYTHONPATH:+:$PYTHONPATH}"
export WIKIDISPUTES_ENABLE_OPENAI_COMPATIBLE=0
export WIKIDISPUTES_ENABLE_LITELLM=0

printf 'repo: %s\n' "$ROOT_DIR"
printf 'wikicode: %s\n' "$WIKICODE"
printf 'python: %s\n' "$PYTHON_BIN"
printf 'mode: tiny-real/no-api/mock-only\n'
printf 'max_disputes: %s\n' "$MAX_DISPUTES"
printf 'max_utterances: %s\n' "$MAX_UTTERANCES"
printf 'redact_usernames: %s\n' "$REDACT_USERNAMES"

if [[ ! -f "$PATHS_CONFIG" ]]; then
  printf '\n==> validate local paths\n'
  printf 'skipped: %s not present; tiny-real smoke needs local sibling data paths\n' "$PATHS_CONFIG"
  printf 'status: skipped\n'
  exit 0
fi

run_step "validate local paths"
"$WIKICODE" validate-paths --paths-config "$PATHS_CONFIG"

DATA_DIR="$(configured_data_dir)"
if [[ ! -d "$DATA_DIR" ]]; then
  printf '\n==> check sibling data\n'
  printf 'skipped: data directory not found: %s\n' "$DATA_DIR"
  printf 'status: skipped\n'
  exit 0
fi
if ! candidate_data_available "$DATA_DIR"; then
  printf '\n==> check sibling data\n'
  printf 'skipped: no supported tiny-real source files found in %s\n' "$DATA_DIR"
  printf 'status: skipped\n'
  exit 0
fi

run_step "build tiny real fixtures"
redaction_args=()
if [[ "$REDACT_USERNAMES" != "0" && "$REDACT_USERNAMES" != "false" ]]; then
  redaction_args=(--redact-usernames)
fi
build_output="$("$PYTHON_BIN" scripts/build_tiny_real_fixtures.py \
  --paths-config "$PATHS_CONFIG" \
  --max-disputes "$MAX_DISPUTES" \
  --max-utterances "$MAX_UTTERANCES" \
  "${redaction_args[@]}")"
printf '%s\n' "$build_output"
utterances="$(printf '%s\n' "$build_output" | extract_value "utterances")"
if [[ -z "$utterances" || "$utterances" = "0" ]]; then
  printf 'status: skipped\n'
  exit 0
fi

run_step "validate tiny-real coding config"
"$WIKICODE" validate-config --config "$CONFIG_PATH"

run_step "prepare coding units"
"$WIKICODE" prepare-units --config "$CONFIG_PATH"

run_step "run mock coding"
run_output="$("$WIKICODE" run --config "$CONFIG_PATH" --provider mock)"
printf '%s\n' "$run_output"
manifest_path="$(printf '%s\n' "$run_output" | extract_value "manifest")"
[[ -n "$manifest_path" ]] || fail "could not find manifest path in mock run output"
run_dir="$(dirname "$manifest_path")"
[[ -d "$run_dir" ]] || fail "mock run directory not found: $run_dir"

bridge_rows="$(csv_data_rows "$GOLD_PATH")"
if [[ "$bridge_rows" -gt 0 ]]; then
  run_step "build WikiTactics bridge validation report"
  "$WIKICODE" validate-run --run-dir "$run_dir" --gold "$GOLD_PATH"
else
  printf '\n==> build WikiTactics bridge validation report\n'
  printf 'skipped: no bridge labels found in %s\n' "$GOLD_PATH"
fi

run_step "build adjudication queue"
"$WIKICODE" build-adjudication-queue --run-dir "$run_dir"

run_step "build sequence features"
"$WIKICODE" build-features --run-dir "$run_dir"

run_step "estimate hypothetical API pilot cost without API"
cost_output="$("$WIKICODE" estimate-cost --config "$CONFIG_PATH")"
printf '%s\n' "$cost_output"
cost_estimate="$(printf '%s\n' "$cost_output" | extract_value "cost_estimate")"
[[ -n "$cost_estimate" && -f "$cost_estimate" ]] || fail "cost estimate not found: $cost_estimate"

run_step "prepare batch files without submitting"
batch_output="$("$WIKICODE" prepare-batch --config "$CONFIG_PATH" --task "$TASK_FOR_COST")"
printf '%s\n' "$batch_output"
batch_dir="$(printf '%s\n' "$batch_output" | extract_value "batch_dir")"
[[ -n "$batch_dir" && -d "$batch_dir" ]] || fail "batch directory not found in cost estimate output"

printf '\n==> output paths\n'
printf 'tiny real units: %s\n' "$ROOT_DIR/$UNITS_PATH"
printf 'bridge gold: %s\n' "$ROOT_DIR/$GOLD_PATH"
printf 'coding run: %s\n' "$run_dir"
printf 'manifest: %s\n' "$manifest_path"
printf 'coding results: %s\n' "$run_dir/coding_results_long.jsonl"
printf 'llm requests: %s\n' "$run_dir/llm_requests.jsonl"
printf 'llm responses: %s\n' "$run_dir/llm_responses.jsonl"
printf 'raw responses: %s\n' "$run_dir/raw_responses"
if [[ "$bridge_rows" -gt 0 ]]; then
  printf 'bridge validation report: %s\n' "$run_dir/validation_report.json"
fi
printf 'adjudication queue: %s\n' "$run_dir/adjudication_queue.jsonl"
printf 'utterance features: %s\n' "$run_dir/utterance_sequence_features.jsonl"
printf 'dispute features: %s\n' "$run_dir/dispute_sequence_features.jsonl"
printf 'cost estimate: %s\n' "$cost_estimate"
printf 'batch cost estimate: %s\n' "$batch_dir/cost_estimate.json"
printf 'batch requests: %s\n' "$batch_dir/${TASK_FOR_COST}_requests.jsonl"
printf '\nstatus: ok\n'
