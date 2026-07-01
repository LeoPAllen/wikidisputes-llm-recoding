#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

CONFIG_PATH="${CONFIG_PATH:-configs/coding.pilot.example.yaml}"
TASK="${TASK:-knowledge_staking}"
CONFIRM_FLAG="--i-understand-this-will-use-api-credits"

fail() {
  printf 'error: %s\n' "$*" >&2
  exit 2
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

yaml_value_after_key() {
  local key="$1"
  awk -F':' -v key="$key" '$1 ~ "^[[:space:]]*" key "[[:space:]]*$" {sub(/^[[:space:]]*/, "", $2); print $2; exit}' "$CONFIG_PATH"
}

profile_value() {
  local profile="$1"
  local key="$2"
  awk -F':' -v profile="$profile" -v key="$key" '
    $1 ~ "^[[:space:]]*" profile "[[:space:]]*$" {in_profile=1; next}
    in_profile && $0 ~ /^[[:space:]]{2}[A-Za-z0-9_]+:/ {exit}
    in_profile && $1 ~ "^[[:space:]]*" key "[[:space:]]*$" {
      sub(/^[[:space:]]*/, "", $2)
      print $2
      exit
    }
  ' "$CONFIG_PATH"
}

task_model_profile() {
  local task="$1"
  awk -F':' -v task="$task" '
    $1 ~ "^[[:space:]]*" task "[[:space:]]*$" {in_task=1; next}
    in_task && $0 ~ /^[[:space:]]{2}[A-Za-z0-9_]+:/ {exit}
    in_task && $1 ~ /^[[:space:]]*model_profile[[:space:]]*$/ {
      sub(/^[[:space:]]*/, "", $2)
      print $2
      exit
    }
  ' "$CONFIG_PATH"
}

strip_scalar() {
  local value="$1"
  value="${value%%#*}"
  value="$(printf '%s' "$value" | xargs)"
  value="${value%\"}"
  value="${value#\"}"
  value="${value%\'}"
  value="${value#\'}"
  printf '%s\n' "$value"
}

extract_json_number() {
  local path="$1"
  local key="$2"
  awk -F':' -v key="\"$key\"" '$1 ~ key {gsub(/[ ,]/, "", $2); print $2; exit}' "$path"
}

has_confirmation=0
for arg in "$@"; do
  if [[ "$arg" == "$CONFIRM_FLAG" ]]; then
    has_confirmation=1
  else
    fail "unknown argument: $arg"
  fi
done

if [[ "$has_confirmation" != "1" ]]; then
  fail "refusing to run without explicit confirmation flag: $CONFIRM_FLAG"
fi

need_file "$CONFIG_PATH"
WIKICODE="$(resolve_wikicode)"

export PYTHONPATH="$ROOT_DIR/src${PYTHONPATH:+:$PYTHONPATH}"

profile_name="$(strip_scalar "$(task_model_profile "$TASK")")"
[[ -n "$profile_name" ]] || fail "could not find model profile for task: $TASK"
provider="$(strip_scalar "$(profile_value "$profile_name" "provider")")"
model="$(strip_scalar "$(profile_value "$profile_name" "model")")"
enable_flag_env="$(strip_scalar "$(profile_value "$profile_name" "enable_flag_env")")"
key_env_var="$(strip_scalar "$(profile_value "$profile_name" "key_env_var")")"
input_rate="$(strip_scalar "$(profile_value "$profile_name" "input_cost_per_1m_tokens_usd")")"
output_rate="$(strip_scalar "$(profile_value "$profile_name" "output_cost_per_1m_tokens_usd")")"
max_output_tokens="$(strip_scalar "$(profile_value "$profile_name" "max_output_tokens")")"
cost_cap="$(strip_scalar "$(yaml_value_after_key "max_estimated_cost_usd")")"
max_units="$(strip_scalar "$(yaml_value_after_key "max_units")")"
require_cache="$(strip_scalar "$(yaml_value_after_key "require_cache")")"
require_raw_logging="$(strip_scalar "$(yaml_value_after_key "require_raw_response_logging")")"
require_manifest="$(strip_scalar "$(yaml_value_after_key "require_manifest")")"

[[ -n "$provider" ]] || fail "provider is required in model profile: $profile_name"
[[ -n "$model" ]] || fail "model is required in model profile: $profile_name"
[[ -n "$enable_flag_env" ]] || fail "enable_flag_env is required in model profile: $profile_name"
[[ -n "$key_env_var" ]] || fail "key_env_var is required in model profile: $profile_name"
[[ -n "$cost_cap" ]] || fail "cost_controls.max_estimated_cost_usd is required"
[[ -n "$max_units" ]] || fail "cost_controls.max_units is required"
[[ "$max_units" -le 5 ]] || fail "pilot max_units must be tiny; got $max_units"
[[ "$require_cache" == "true" ]] || fail "cost_controls.require_cache must be true"
[[ "$require_raw_logging" == "true" ]] || fail "cost_controls.require_raw_response_logging must be true"
[[ "$require_manifest" == "true" ]] || fail "cost_controls.require_manifest must be true"

printf 'config: %s\n' "$CONFIG_PATH"
printf 'task: %s\n' "$TASK"
printf 'provider: %s\n' "$provider"
printf 'model_profile: %s\n' "$profile_name"
printf 'model: %s\n' "$model"
printf 'max_units: %s\n' "$max_units"
printf 'cost_cap_usd: %s\n' "$cost_cap"

printf '\n==> validate pilot config\n'
"$WIKICODE" validate-config --config "$CONFIG_PATH"

printf '\n==> dry-run cost estimate without submitting\n'
batch_output="$("$WIKICODE" prepare-batch --config "$CONFIG_PATH" --task "$TASK")"
printf '%s\n' "$batch_output"
cost_estimate_path="$(printf '%s\n' "$batch_output" | awk -F': ' '$1 == "cost_estimate" {print $2; exit}')"
[[ -n "$cost_estimate_path" && -f "$cost_estimate_path" ]] || fail "cost estimate file was not created"
prompt_tokens="$(extract_json_number "$cost_estimate_path" "approx_prompt_tokens")"
request_count="$(extract_json_number "$cost_estimate_path" "request_count")"
[[ -n "$prompt_tokens" && -n "$request_count" ]] || fail "could not read token estimate"

estimated_cost="$(
  awk -v prompt="$prompt_tokens" \
      -v requests="$request_count" \
      -v input_rate="$input_rate" \
      -v output_rate="$output_rate" \
      -v output_tokens="$max_output_tokens" \
      'BEGIN {printf "%.8f", (prompt * input_rate / 1000000) + (requests * output_tokens * output_rate / 1000000)}'
)"

printf '\nprovider: %s\n' "$provider"
printf 'model_profile: %s\n' "$profile_name"
printf 'model: %s\n' "$model"
printf 'estimated_cost_usd: %s\n' "$estimated_cost"
printf 'cost_cap_usd: %s\n' "$cost_cap"

awk -v estimate="$estimated_cost" -v cap="$cost_cap" 'BEGIN {exit (estimate <= cap ? 0 : 1)}' \
  || fail "estimated cost $estimated_cost exceeds cap $cost_cap"

if [[ "${!enable_flag_env:-}" != "1" ]]; then
  fail "required enable flag is missing or not 1: $enable_flag_env"
fi
if [[ -z "${!key_env_var:-}" ]]; then
  fail "required API credential env var is missing: $key_env_var"
fi

printf '\npreflight_status: ok\n'
printf 'next_step_blocked: live API execution is intentionally not wired into this script yet.\n'
printf 'status: stopped_before_real_api_call\n'
