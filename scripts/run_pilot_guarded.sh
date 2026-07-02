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

profile_name=""
provider=""
model=""
enable_flag_env=""
key_env_var=""
max_output_tokens=""
cost_cap=""
max_units=""
require_cache=""
require_raw_logging=""
require_manifest=""

while IFS='=' read -r key value; do
  case "$key" in
    model_profile) profile_name="$value" ;;
    provider) provider="$value" ;;
    model) model="$value" ;;
    enable_flag_env) enable_flag_env="$value" ;;
    key_env_var) key_env_var="$value" ;;
    max_output_tokens) max_output_tokens="$value" ;;
    cost_cap_eur) cost_cap="$value" ;;
    max_units) max_units="$value" ;;
    require_cache) require_cache="$value" ;;
    require_raw_response_logging) require_raw_logging="$value" ;;
    require_manifest) require_manifest="$value" ;;
  esac
done < <("$WIKICODE" pilot-guard-config --config "$CONFIG_PATH" --task "$TASK" --format shell)

[[ -n "$provider" ]] || fail "provider is required in model profile: $profile_name"
[[ -n "$model" ]] || fail "model is required in model profile: $profile_name"
[[ -n "$enable_flag_env" ]] || fail "enable_flag_env is required in model profile: $profile_name"
[[ -n "$key_env_var" ]] || fail "key_env_var is required in model profile: $profile_name"
[[ -n "$cost_cap" ]] || fail "cost_controls.max_estimated_cost_eur is required"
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
printf 'cost_cap_eur: %s\n' "$cost_cap"

printf '\n==> validate pilot config\n'
"$WIKICODE" validate-config --config "$CONFIG_PATH"

printf '\n==> dry-run cost estimate without submitting\n'
cost_output="$("$WIKICODE" estimate-cost --config "$CONFIG_PATH" --override-cost-limit)"
printf '%s\n' "$cost_output"
cost_estimate_path=""
estimated_cost=""
while IFS= read -r line; do
  case "$line" in
    cost_estimate:\ *) cost_estimate_path="${line#cost_estimate: }" ;;
    estimated_cost_eur:\ *) estimated_cost="${line#estimated_cost_eur: }" ;;
  esac
done <<< "$cost_output"
[[ -n "$cost_estimate_path" && -f "$cost_estimate_path" ]] || fail "cost estimate file was not created"
[[ -n "$estimated_cost" ]] || fail "could not read EUR cost estimate"

printf '\nprovider: %s\n' "$provider"
printf 'model_profile: %s\n' "$profile_name"
printf 'model: %s\n' "$model"
printf 'estimated_cost_eur: %s\n' "$estimated_cost"
printf 'cost_cap_eur: %s\n' "$cost_cap"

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
