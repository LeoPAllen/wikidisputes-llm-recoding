#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

CONFIG_PATH="configs/coding.default.yaml"
GOLD_PATH="tests/fixtures/synthetic_gold.csv"
PATHS_CONFIG="configs/paths.local.yaml"
TASK_FOR_COST="knowledge_staking"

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

run_step() {
  printf '\n==> %s\n' "$1"
}

need_file "$CONFIG_PATH"
need_file "$GOLD_PATH"
need_file "scripts/build_synthetic_fixtures.py"

WIKICODE="$(resolve_wikicode)"
PYTHON_BIN="$(resolve_python)"

export PYTHONPATH="$ROOT_DIR/src${PYTHONPATH:+:$PYTHONPATH}"
export WIKIDISPUTES_ENABLE_OPENAI_COMPATIBLE=0
export WIKIDISPUTES_ENABLE_LITELLM=0

printf 'repo: %s\n' "$ROOT_DIR"
printf 'wikicode: %s\n' "$WIKICODE"
printf 'python: %s\n' "$PYTHON_BIN"
printf 'mode: no-api/mock-only\n'

if [[ -f "$PATHS_CONFIG" ]]; then
  run_step "validate local paths"
  "$WIKICODE" validate-paths --paths-config "$PATHS_CONFIG"
else
  printf '\n==> validate local paths\n'
  printf 'skipped: %s not present\n' "$PATHS_CONFIG"
fi

run_step "validate coding config"
"$WIKICODE" validate-config --config "$CONFIG_PATH"

run_step "build synthetic fixtures"
"$PYTHON_BIN" scripts/build_synthetic_fixtures.py

run_step "prepare canonical units"
"$WIKICODE" prepare-units --config "$CONFIG_PATH"

run_step "run mock coding"
run_output="$("$WIKICODE" run --config "$CONFIG_PATH" --provider mock)"
printf '%s\n' "$run_output"
manifest_path="$(printf '%s\n' "$run_output" | extract_value "manifest")"
[[ -n "$manifest_path" ]] || fail "could not find manifest path in mock run output"
run_dir="$(dirname "$manifest_path")"
[[ -d "$run_dir" ]] || fail "mock run directory not found: $run_dir"

run_step "validate against synthetic gold"
"$WIKICODE" validate-run --run-dir "$run_dir" --gold "$GOLD_PATH"

run_step "build adjudication queue"
"$WIKICODE" build-adjudication-queue --run-dir "$run_dir"

run_step "build sequence features"
"$WIKICODE" build-features --run-dir "$run_dir"

run_step "estimate cost without API"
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
printf 'coding run: %s\n' "$run_dir"
printf 'manifest: %s\n' "$manifest_path"
printf 'coding results: %s\n' "$run_dir/coding_results_long.jsonl"
printf 'llm requests: %s\n' "$run_dir/llm_requests.jsonl"
printf 'llm responses: %s\n' "$run_dir/llm_responses.jsonl"
printf 'raw responses: %s\n' "$run_dir/raw_responses"
printf 'validation report: %s\n' "$run_dir/validation_report.json"
printf 'adjudication queue: %s\n' "$run_dir/adjudication_queue.jsonl"
printf 'utterance features: %s\n' "$run_dir/utterance_sequence_features.jsonl"
printf 'dispute features: %s\n' "$run_dir/dispute_sequence_features.jsonl"
printf 'cost estimate: %s\n' "$cost_estimate"
printf 'batch cost estimate: %s\n' "$batch_dir/cost_estimate.json"
printf 'batch requests: %s\n' "$batch_dir/${TASK_FOR_COST}_requests.jsonl"
printf '\nstatus: ok\n'
