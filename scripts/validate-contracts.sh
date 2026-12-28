#!/usr/bin/env bash
# scripts/validate-contracts.sh
# Validates consistency of workflow contracts in Orchestrail.
# Run with bash /path/to/orchestrail/scripts/validate-contracts.sh.
# Exit 0 = all pass. Exit 1 = failures found.

set -e

SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd -- "$SCRIPT_DIR/.." && pwd -P)"
# Every fixture and child uses one physical temporary directory; exit 2 when unusable.
TMPDIR="$(bash "$SCRIPT_DIR/physical-tmpdir.sh")" || exit 2
export TMPDIR

test_retired_workflow_contract() {
  python3 - "$REPO_ROOT" <<'PYRETIREDWORKFLOW'
from pathlib import Path
import re
import runpy
import sys

root = Path(sys.argv[1])
retired = ("pipeline", "phase-" + "pipeline")
failures = []

for name in retired:
    if (root / "workflows" / f"{name}.md").exists():
        failures.append(f"retired workflow source remains: {name}")

delivery = (root / "workflows/deliver-spec.md").read_text()
if "Invocation: `/deliver-spec <spec-path> [--base <branch>]`" not in delivery:
    failures.append("the delivery command signature changed")

context = runpy.run_path(str(root / "scripts/measure-context.py"))
registry = context["condition_registry"](root)
if set(registry["run.orchestrator"]) != {"none", "spec-run"}:
    failures.append("active orchestrator vocabulary must contain only none and spec-run")

retired_option = re.compile(r"--pipeline[ \t]+(?:" + "|".join(retired) + r")(?![\w-])")
for source in (root / "workflows").glob("*.md"):
    instruction = source.read_text()
    if retired_option.search(instruction) and source.stem != "retro":
        failures.append(f"{source.name}: retired telemetry producer remains")
    if "Do Now applied automatically" in instruction:
        failures.append(f"{source.name}: retired proposal event remains")

finalize = (root / "workflows/execution-finalize.md").read_text()
for expected in (
    "keep every proposal pending",
    "Create pending subtasks",
    "Apply approved items now",
    "Discard only Do Now proposals",
):
    if expected not in finalize:
        failures.append(f"execution-finalize.md: missing retained proposal behavior: {expected}")

if failures:
    print("\n".join(failures))
    sys.exit(1)
PYRETIREDWORKFLOW
}

if [ "${1:-}" = --retired-workflow-only ]; then
  [ "$#" -eq 1 ] || { echo 'Unexpected retirement contract argument' >&2; exit 1; }
  test_retired_workflow_contract
  exit $?
fi

usage_warning_acceptance() {
  local file
  for file in \
    tests/usage-alert-status.py \
    tests/usage-collection-segments.py \
    tests/usage-duration-warnings.py \
    tests/usage-status-canonical-bindings.py \
    tests/usage-status-cli-integration.py \
    tests/usage-status-coverage-integration.py \
    tests/usage-status-delivery-integration.py \
    tests/usage-status-duration-integration.py \
    tests/usage-status-duration-kinds.py \
    tests/usage-status-duration-precision.py \
    tests/usage-status-fraction-coverage.py \
    tests/usage-status-input-schema.py \
    tests/usage-status-integration.py \
    tests/usage-status-large-authority.py \
    tests/usage-status-large-parts.py \
    tests/usage-status-multiple-bundles.py \
    tests/usage-status-no-pricing.py \
    tests/usage-status-owner-scopes.py \
    tests/usage-status-output-relocation.py \
    tests/usage-status-parts-cli.py \
    tests/usage-status-revision.py \
    tests/usage-status-scope-evidence.py \
    tests/usage-status-scoped-completeness.py \
    tests/usage-warning-delivery-boundary.py \
    tests/usage-warning-delivery-durability.py \
    tests/usage-warning-delivery.py; do
    python3 "$REPO_ROOT/$file" "$@" || return 1
  done
}

if [ "${1:-}" = --usage-warning-only ]; then
  shift
  usage_warning_acceptance "$@"
  exit $?
fi

usage_report_acceptance() {
  local file
  for file in \
    tests/usage-accepted-outcomes.py \
    tests/usage-analyze-cli-errors.py \
    tests/usage-analyze-cli-evidence.py \
    tests/usage-context-evidence-timing.py \
    tests/usage-duration-analysis.py \
    tests/usage-empty-retrospective.py \
    tests/usage-fixed-corpus.py \
    tests/usage-frozen-context-evidence.py \
    tests/usage-frozen-pricing-inputs.py \
    tests/usage-group-statistics.py \
    tests/usage-multibundle-report.py \
    tests/usage-outcome-tool-cost.py \
    tests/usage-outcome-unattributed-workload.py \
    tests/usage-offline-acceptance.py \
    tests/usage-report-consumer.py \
    tests/usage-report-dimensions.py \
    tests/usage-report-epochs.py \
    tests/usage-report-evidence-fields.py \
    tests/usage-report-exports.py \
    tests/usage-report-multibundle-fields.py \
    tests/usage-report-optional-pricing.py \
    tests/usage-report-overlap-ownership.py \
    tests/usage-report-overlap-tools.py \
    tests/usage-resolved-report-integration.py \
    tests/usage-retrospective-integration.py \
    tests/usage-retrospective-outcome-timing.py \
    tests/usage-unpriced-accepted-outcome.py \
    tests/usage-unpriced-report.py; do
    python3 "$REPO_ROOT/$file" "$@" || return 1
  done
}

if [ "${1:-}" = --usage-report-only ]; then
  shift
  usage_report_acceptance "$@"
  exit $?
fi

usage_resolution_acceptance() {
  local file
  for file in \
    tests/usage-causal-ownership.py \
    tests/usage-cumulative-epochs.py \
    tests/usage-exact-cost.py \
    tests/usage-inventory-completeness.py \
    tests/usage-ownership-empty-scope.py \
    tests/usage-price-applicability.py \
    tests/usage-price-evidence-schema.py \
    tests/usage-producer-epochs-bundle.py \
    tests/usage-producer-epochs-cli.py \
    tests/usage-producer-epochs.py \
    tests/usage-producer-measurement-finality.py \
    tests/usage-producer-resolution.py \
    tests/usage-producer-streams.py \
    tests/usage-resolution-cache-capabilities.py \
    tests/usage-resolution-conditional.py \
    tests/usage-resolution-correction-order.py \
    tests/usage-resolution-coverage.py \
    tests/usage-resolution-empty-scope.py \
    tests/usage-resolution-epochs.py \
    tests/usage-resolution-evidence.py \
    tests/usage-resolution-integration.py \
    tests/usage-resolution-measurement-finality.py \
    tests/usage-resolution-no-prices.py \
    tests/usage-resolution-ownership.py \
    tests/usage-resolution-partial-stream.py \
    tests/usage-resolution-privacy.py \
    tests/usage-resolution-regressions.py \
    tests/usage-resolution-report-evidence.py \
    tests/usage-resolution-response-details.py \
    tests/usage-resolution-revisions.py \
    tests/usage-resolution-token-components.py \
    tests/usage-resolution-tokens.py \
    tests/usage-resolution-tool-ownership.py \
    tests/usage-resolution-tools.py \
    tests/usage-response-identity.py \
    tests/usage-stream-revisions.py; do
    python3 "$REPO_ROOT/$file" "$@" || return 1
  done
}

if [ "${1:-}" = --usage-resolution-only ]; then
  shift
  usage_resolution_acceptance "$@"
  exit $?
fi

if [ "${1:-}" = --usage-publication-only ]; then
  shift
  python3 "$REPO_ROOT/tests/usage-usage-publication.py" "$@" || exit $?
  python3 "$REPO_ROOT/tests/usage-publication-cli.py" "$@" || exit $?
  python3 "$REPO_ROOT/tests/usage-publication-provenance.py" "$@" || exit $?
  python3 "$REPO_ROOT/tests/usage-authority-permit.py" "$@" || exit $?
  python3 "$REPO_ROOT/tests/usage-authority-rsa.py" "$@" || exit $?
  python3 "$REPO_ROOT/tests/usage-authority-rsa-permit.py" "$@" || exit $?
  python3 "$REPO_ROOT/tests/usage-publication-run-race.py" "$@" || exit $?
  python3 "$REPO_ROOT/tests/usage-publication-close-nonblocking.py" "$@" || exit $?
  python3 "$REPO_ROOT/tests/usage-publication-late-import.py" "$@" || exit $?
  exec python3 "$REPO_ROOT/tests/usage-legacy-recovery.py" "$@"
fi

if [ "${1:-}" = --usage-source-normalization-only ]; then
  shift
  python3 "$REPO_ROOT/tests/usage-source-normalization.py" "$@"
  exec python3 "$REPO_ROOT/tests/usage-normalize-cli.py" "$@"
fi

if [ "${1:-}" = --usage-bounded-source-reads-only ]; then
  shift
  exec python3 "$REPO_ROOT/tests/usage-bounded-source-reads.py" "$@"
fi

if [ "${1:-}" = --usage-contract-export-only ]; then
  shift
  exec python3 "$REPO_ROOT/tests/usage-contract-export.py" "$@"
fi

if [ "${1:-}" = --usage-current-snapshot-only ]; then
  shift
  exec python3 "$REPO_ROOT/tests/usage-current-run-snapshot-schema.py" "$@"
fi

# Check publication receipt schemas with offline fixtures.
if [ "${1:-}" = --usage-projection-only ]; then
  shift
  python3 "$REPO_ROOT/tests/usage-lifecycle-projection-schema.py" "$@"
  python3 "$REPO_ROOT/tests/usage-lifecycle-projection-states.py" "$@"
  python3 "$REPO_ROOT/tests/usage-lifecycle-projection-no-prices.py" "$@"
  python3 "$REPO_ROOT/tests/usage-lifecycle-projection-token-scalars.py" "$@"
  python3 "$REPO_ROOT/tests/usage-lifecycle-projection-trust.py" "$@"
  python3 "$REPO_ROOT/tests/usage-lifecycle-authority.py" "$@"
  exec python3 "$REPO_ROOT/tests/usage-lifecycle-projection.py" "$@"
fi

if [ "${1:-}" = --usage-receipt-only ]; then
  shift
  exec python3 "$REPO_ROOT/tests/usage-usage-receipt-schema.py" "$@"
fi

# Check explicit analysis corpus manifests with offline fixtures.
if [ "${1:-}" = --usage-analysis-corpus-only ]; then
  shift
  exec python3 "$REPO_ROOT/tests/usage-analysis-corpus-schema.py" "$@"
fi

# Check warning policy schemas with offline fixtures.
if [ "${1:-}" = --usage-warning-policy-only ]; then
  shift
  exec python3 "$REPO_ROOT/tests/usage-warning-policy-schema.py" "$@"
fi

# Check named pricing scenarios with offline fixtures.
if [ "${1:-}" = --usage-pricing-scenario-only ]; then
  shift
  exec python3 "$REPO_ROOT/tests/usage-pricing-scenario-schema.py" "$@"
fi

# Check immutable price snapshot schemas with offline fixtures.
if [ "${1:-}" = --usage-price-snapshot-only ]; then
  shift
  exec python3 "$REPO_ROOT/tests/usage-price-snapshot-schema.py" "$@"
fi

# Check diagnostic registry behavior with offline fixtures.
if [ "${1:-}" = --usage-diagnostic-registry-only ]; then
  shift
  exec python3 "$REPO_ROOT/tests/usage-diagnostic-registry.py" "$@"
fi

# Check registered diagnostic measurement schemas with offline fixtures.
if [ "${1:-}" = --usage-diagnostic-only ]; then
  shift
  exec python3 "$REPO_ROOT/tests/usage-diagnostic-schema.py" "$@"
fi

# Check collection segment schemas with offline fixtures.
if [ "${1:-}" = --usage-segment-only ]; then
  shift
  exec python3 "$REPO_ROOT/tests/usage-collection-segment-schema.py" "$@"
fi

# Check bounded attribution metadata.
if [ "${1:-}" = --usage-attribution-only ]; then
  shift
  exec python3 "$REPO_ROOT/tests/usage-attribution-schema.py" "$@"
fi

# Check independent inventory declarations.
if [ "${1:-}" = --usage-inventory-only ]; then
  shift
  exec python3 "$REPO_ROOT/tests/usage-inventory-schema.py" "$@"
fi

# Check explicit source selection schemas.
if [ "${1:-}" = --usage-selection-only ]; then
  shift
  exec python3 "$REPO_ROOT/tests/usage-source-selection.py" "$@"
fi

# Check counter normalization using explicit offline profiles.
if [ "${1:-}" = --usage-source-profiles-only ]; then
  shift
  exec python3 "$REPO_ROOT/tests/usage-source-profiles.py" "$@"
fi

# Check synthetic source-profile schemas.
if [ "${1:-}" = --usage-entity-only ]; then
  shift
  exec python3 "$REPO_ROOT/tests/usage-entity-schemas.py" "$@"
fi

# Check sanitized observation and bundle schemas.
if [ "${1:-}" = --usage-envelope-only ]; then
  shift
  exec python3 "$REPO_ROOT/tests/usage-observation-bundle-schema.py" "$@"
fi

# Check typed usage schema with isolated offline fixtures.
if [ "${1:-}" = --usage-schema-only ]; then
  shift
  exec python3 "$REPO_ROOT/tests/usage-typed-schema.py" "$@"
fi

# Check canonical usage encoding with isolated offline fixtures.
if [ "${1:-}" = --usage-canonical-only ]; then
  shift
  exec python3 "$REPO_ROOT/tests/usage-canonical-encoding.py" "$@"
fi

# Run every cached-selection contract with fictional isolated inputs and no providers.
if [ "${1:-}" = --model-workflow-only ]; then
  shift
  model_workflow_status=0
  for model_suite in model-catalog.py model-selection.py model-plan.py model-workflow.py; do
    python3 "$REPO_ROOT/tests/$model_suite" "$@" || model_workflow_status=1
  done
  python3 "$REPO_ROOT/tests/workflow-instructions.py" || model_workflow_status=1
  exit "$model_workflow_status"
fi

# Check compatible plan columns and visible resolution with isolated offline fixtures.
if [ "${1:-}" = --model-plan-only ]; then
  shift
  exec python3 "$REPO_ROOT/tests/model-plan.py" "$@"
fi

# Exercise conservative selection using fictional capability and cost evidence.
if [ "${1:-}" = --model-selection-only ]; then
  shift
  exec python3 "$REPO_ROOT/tests/model-selection.py" "$@"
fi

# Exercise local catalog validation and refresh using only disposable offline fixtures.
if [ "${1:-}" = --model-catalog-only ]; then
  shift
  exec python3 "$REPO_ROOT/tests/model-catalog.py" "$@"
fi

# Inspect focused shell delivery boundaries without reading runtime stores.
if [ "${1:-}" = --hook-shell-quality-only ]; then
  shift
  exec bash "$REPO_ROOT/tests/hook-shell-quality.sh" "$@"
fi

# Run exact timing and complete lifecycle fixtures in disposable roots.
if [ "${1:-}" = --hook-timing-only ]; then
  shift
  exec bash "$REPO_ROOT/tests/hook-timing.sh" "$@"
fi

# Exercise workflow prompt integration without invoking models or real user stores.
if [ "${1:-}" = --hook-workflow-only ]; then
  shift
  exec bash "$REPO_ROOT/tests/hook-workflow-contract.sh" "$@"
fi

# Run user hook lifecycle acceptance without deploying to the current home.
if [ "${1:-}" = --hook-install-only ]; then
  shift
  exec bash "$REPO_ROOT/tests/hook-install.sh" "$@"
fi

# Run native hook acceptance independently of deployment and historical stores.
if [ "${1:-}" = --hook-adapter-only ]; then
  shift
  exec bash "$REPO_ROOT/tests/log-step-hook.sh" "$@"
fi

# Run git-rails decision fixtures in disposable repositories with isolated homes.
if [ "${1:-}" = --git-rails-only ]; then
  shift
  exec bash "$REPO_ROOT/tests/git-rails.sh" "$@"
fi

# Run the state tool acceptance suite against disposable task fixtures.
if [ "${1:-}" = --state-tool-only ]; then
  shift
  exec python3 "$REPO_ROOT/tests/state-tool.py" "$@"
fi

# Resolve private patterns from an explicit local override or user config. Keep the
# pattern file outside the repository so it does not publish the identifiers it guards.
hygiene_patterns_path() {
  local config_home candidate
  if [ "${ORCHESTRAIL_HYGIENE_DENYLIST+x}" = x ]; then
    [ -n "$ORCHESTRAIL_HYGIENE_DENYLIST" ] || return 1
    printf '%s\n' "$ORCHESTRAIL_HYGIENE_DENYLIST"
    return 0
  fi
  if [ -n "${XDG_CONFIG_HOME:-}" ]; then
    config_home="$XDG_CONFIG_HOME"
  elif [ -n "${HOME:-}" ]; then
    config_home="$HOME/.config"
  else
    return 2
  fi
  candidate="$config_home/orchestrail/hygiene-patterns.txt"
  [ -e "$candidate" ] || return 2
  printf '%s\n' "$candidate"
}

# Scan the working contents of all indexed paths, including newly staged files.
# Only the original source specification is exempt.
run_public_hygiene() (
  local root="$1" denylist="${2:-}" scratch line file status count=0 bad=0
  root="$(cd "$root" && pwd -P)" || { echo 'Hygiene root is unavailable'; return 1; }
  if [ -z "$denylist" ] || [ ! -f "$denylist" ] || [ ! -r "$denylist" ]; then
    echo 'Hygiene pattern file is missing or unreadable'; return 1
  fi
  scratch="$(mktemp -d "${TMPDIR:-/tmp}/tracked-hygiene.XXXXXX")" || return 1
  trap 'rm -rf "$scratch"' EXIT
  : > "$scratch/patterns" || return 1
  while IFS= read -r line || [ -n "$line" ]; do
    case "$line" in
      *[![:space:]]*) ;;
      *) continue ;;
    esac
    case "${line#"${line%%[![:space:]]*}"}" in \#*) continue ;; esac
    printf '%s\n' "$line" >> "$scratch/patterns" || return 1
  done < "$denylist"
  if [ ! -s "$scratch/patterns" ]; then
    echo 'Hygiene pattern file has no literal patterns'; return 1
  fi
  if [ "$(git -C "$root" rev-parse --show-toplevel)" != "$root" ]; then
    echo 'Hygiene root must be the repository root'; return 1
  fi
  if ! git -C "$root" ls-files --cached -z > "$scratch/files"; then
    echo 'Hygiene tracked-file enumeration failed'; return 1
  fi
  # An empty index is an error: there is no tracked publication scope to verify.
  if [ ! -s "$scratch/files" ]; then
    echo 'Hygiene scan requires tracked files'; return 1
  fi
  while IFS= read -r -d '' file; do
    count=$((count + 1))
    case "$file" in
      .ai/specs/completed/00-sensitive-data-scrub.md) continue ;;
    esac
    if [ -L "$root/$file" ]; then
      # Git stores link text; do not follow a target outside the repository.
      if ! readlink -- "$root/$file" > "$scratch/link"; then
        printf 'Hygiene cannot read symlink: %q\n' "$file"; bad=1; continue
      fi
      line="$scratch/link"
    elif [ -f "$root/$file" ] && [ -r "$root/$file" ]; then
      line="$root/$file"
    else
      printf 'Hygiene tracked file is missing or unreadable: %q\n' "$file"; bad=1; continue
    fi
    status=0
    grep -Fia -f "$scratch/patterns" -- "$line" > /dev/null || status=$?
    case "$status" in
      0) printf 'Hygiene forbidden token in tracked file: %q\n' "$file"; bad=1 ;;
      1) ;;
      *) printf 'Hygiene scan error for tracked file: %q\n' "$file"; bad=1 ;;
    esac
  done < "$scratch/files"
  [ "$count" -gt 0 ] && [ "$bad" -eq 0 ]
)

# Standalone scanner: --root selects a repository; --denylist selects a local pattern file.
if [ "${1:-}" = --hygiene-only ]; then
  shift
  hygiene_root="$REPO_ROOT"
  hygiene_denylist=''
  while [ "$#" -gt 0 ]; do
    case "$1" in
      --root|--denylist)
        [ "$#" -ge 2 ] && [ -n "$2" ] || { echo 'Missing hygiene option value' >&2; exit 1; }
        case "$1" in
          --root) hygiene_root="$2" ;;
          --denylist) hygiene_denylist="$2" ;;
        esac
        shift 2 ;;
      *) echo 'Unknown hygiene option' >&2; exit 1 ;;
    esac
  done
  if [ -z "$hygiene_denylist" ]; then
    status=0
    hygiene_denylist="$(hygiene_patterns_path)" || status=$?
    if [ "$status" -ne 0 ]; then
      echo 'Hygiene patterns are not configured; set ORCHESTRAIL_HYGIENE_DENYLIST or pass --denylist' >&2
      exit 1
    fi
  fi
  run_public_hygiene "$hygiene_root" "$hygiene_denylist"
  exit $?
fi
# Compare canonical Markdown JSON tables with the helper's effective shared export.
validate_run_log_contract() {
  python3 - "$REPO_ROOT" <<'PYRUNLOGCONTRACT'
from pathlib import Path
import json, re, subprocess, sys
root = Path(sys.argv[1])
errors = []
def fail(field, reason):
    errors.append(f'run-log contract {field}: {reason}')
try:
    text = (root/'rules/contract-run-log.md').read_text()
    output = subprocess.check_output(['bash', str(root/'scripts/log-step.sh'), 'contract'], text=True)
    runtime = {}
    for line in output.splitlines():
        key, separator, value = line.partition('=')
        if not separator or key in runtime:
            fail(key, 'malformed or duplicate runtime definition')
        runtime[key] = value
    availability = runtime.pop('usage.availability', None)
    registry = runtime.pop('usage.registry', None)
    if availability not in ('available', 'unavailable'):
        fail('usage.availability', 'missing or invalid usage availability')
    elif (availability == 'available') != (registry is not None):
        fail('usage.registry', 'registry availability does not match the export')
    elif registry is not None:
        try:
            if not isinstance(json.loads(registry), dict):
                raise ValueError('expected object')
        except ValueError:
            fail('usage.registry', 'invalid registry JSON')
    documented = {}
    for heading in ('Runtime vocabulary', 'Legacy normalization'):
        matches = list(re.finditer(r'^### '+re.escape(heading)+r'\s*$', text, re.M))
        if len(matches) != 1:
            fail(heading.lower(), 'missing or duplicate canonical table section')
        elif not re.match(r'\s*\| Runtime key \| Canonical JSON value \|\n\|---\|---\|\n\| `',
                          text[matches[0].end():]):
            fail(heading.lower(), 'missing canonical table header or rows')
    for line in text.splitlines():
        match = re.fullmatch(r'\| `([^`]+)` \| ([^|]+) \|', line)
        if not match:
            continue
        key, encoded = match.groups()
        if key in documented:
            fail(key, 'duplicate documentation row')
        try:
            value = json.loads(encoded)
        except ValueError:
            fail(key, 'invalid canonical JSON value'); continue
        if not isinstance(value, (str, list)) or isinstance(value,list) and (
                not value or not all(isinstance(item,str) and item for item in value)):
            fail(key, 'expected exact string or nonempty string array'); continue
        documented[key] = value
    if not runtime:
        fail('tables', 'empty runtime export')
    for key in sorted(runtime.keys() | documented.keys()):
        if key not in runtime:
            fail(key, 'extra documentation value or missing runtime definition'); continue
        if key not in documented:
            fail(key, 'missing documentation value or extra runtime definition'); continue
        raw, expected = runtime[key], documented[key]
        is_set = key.startswith('step.') or key == 'run-end.outcome' or key in ('count.fields', 'hook.required', 'hook.boundary', 'hook.timing_source', 'hook.span_kind')
        if isinstance(expected,list) != is_set:
            fail(key, 'canonical value has the wrong JSON type'); continue
        if isinstance(expected,list):
            actual = raw.split(' ' if key in ('count.fields', 'hook.required') else '|')
            if len(expected) != len(set(expected)) or len(actual) != len(set(actual)):
                fail(key, 'duplicate enum or count value')
            if set(actual) != set(expected):
                fail(key, 'runtime and documentation values differ')
        elif raw != expected or not raw:
            fail(key, 'runtime and documentation mapping or bound differ')
    prefix_key = 'alias.gate.NEEDS_WORK_PREFIX'
    if prefix_key in runtime:
        # Check the documented boundary meaning independently of regex spelling.
        samples = [('NEEDS WORK',False), ('NEEDS WORKING',False), ('NEEDS WORK_',False),
                   ('needs work: text',False), ('XNEEDS WORK: text',False)]
        samples += [('NEEDS WORK'+boundary+suffix,True)
                    for boundary in (' ', '\t', '\n', '\r', '\v', '\f', ':', '-')
                    for suffix in ('', 'review', 'review\ncontinued')]
        probe = 'pattern=$1; shift; for value in "$@"; do if [[ "$value" =~ $pattern ]]; then echo yes; else echo no; fi; done'
        result = subprocess.check_output(['bash','-c',probe,'contract-boundary',runtime[prefix_key],
                                          *(value for value,_ in samples)],text=True).splitlines()
        if result != ['yes' if accepted else 'no' for _,accepted in samples]:
            fail(prefix_key, 'NEEDS WORK prefix boundary semantics differ')
except (OSError, ValueError, subprocess.SubprocessError) as error:
    fail('tables', f'cannot read canonical contract: {type(error).__name__}')
if errors:
    print('\n'.join(errors)); sys.exit(1)
print('run-log contract: pass')
PYRUNLOGCONTRACT
}

if [ "${1:-}" = --run-log-contract-only ]; then
  [ "$#" -eq 1 ] || { echo 'Unexpected run-log contract argument' >&2; exit 1; }
  validate_run_log_contract
  exit $?
fi

if [ "$#" -gt 0 ]; then
  echo 'Usage: scripts/validate-contracts.sh [--hygiene-only [--root PATH] [--denylist PATH]]' >&2
  exit 1
fi

cd "$REPO_ROOT"

# Warn about committed rule changes since the last version change. Compare Git
# ancestry rather than timestamps so same-second commits and merges remain valid.
warn_stale_contract_version() {
  local version_commit newer_rules
  [ -f VERSION ] || return 0
  version_commit="$(git log -1 --format=%H -- VERSION 2>/dev/null)" || return 0
  [ -n "$version_commit" ] || return 0
  # Include staged and unstaged contents: a pending version update clears the warning.
  git diff --quiet "$version_commit" -- VERSION 2>/dev/null || return 0
  newer_rules="$(git log --format=%H "$version_commit..HEAD" -- rules/ 2>/dev/null)" || return 0
  if [ -n "$newer_rules" ]; then
    echo '[WARN] Rules changed after VERSION; update the contract version before release.' >&2
  fi
  return 0
}
warn_stale_contract_version

PASS=0
FAIL=0
SKIP=0

# Opt-in result observability for test runners; focused flags exit before this point.
# ORCHESTRAIL_TEST_TIMINGS=1 prints "  time_ms=<n>" after each result block: the time
# since the previous result, or since the version warning for the first, read from
# /proc/uptime, else from Bash's EPOCHREALTIME. Any other value, or no readable clock,
# adds nothing.
# ORCHESTRAIL_TEST_RESULTS=<file> appends one NUL-terminated "<PASS|FAIL|SKIP><TAB>
# <description>" record per result and keeps each acceptance group's complete output
# in <file>.groups/<NN>.log, indexed by <file>.groups/index.tsv as "<NN><TAB><name>".
# A path that is not a writable regular file writes nothing. Neither variable changes
# any other output, result or the exit status.
read_result_uptime_ms() {
  local seconds fraction
  if ! read -r seconds _ 2>/dev/null < /proc/uptime; then
    # The locale may print the fraction after a comma.
    seconds="${EPOCHREALTIME-}"
    seconds="${seconds/,/.}"
    [ -n "$seconds" ] || return 1
  fi
  case "$seconds" in
    *.*) fraction="${seconds#*.}000"; seconds="${seconds%%.*}" ;;
    *) fraction=000 ;;
  esac
  case "$seconds$fraction" in
    ''|*[!0-9]*) return 1 ;;
  esac
  RESULT_UPTIME_MS=$((10#$seconds * 1000 + 10#${fraction:0:3}))
}

RESULT_TIMINGS=0
RESULT_UPTIME_MS=0
if [ "${ORCHESTRAIL_TEST_TIMINGS-}" = 1 ] && read_result_uptime_ms; then
  RESULT_TIMINGS=1
fi

RESULTS_FILE=
ACCEPTANCE_GROUP_DIR=
ACCEPTANCE_GROUP_ORDINAL=1
ACCEPTANCE_GROUP_LOG=/dev/null
if [ -n "${ORCHESTRAIL_TEST_RESULTS-}" ] && [ ! -d "$ORCHESTRAIL_TEST_RESULTS" ] &&
  { : >> "$ORCHESTRAIL_TEST_RESULTS"; } 2>/dev/null &&
  [ -f "$ORCHESTRAIL_TEST_RESULTS" ] && [ -w "$ORCHESTRAIL_TEST_RESULTS" ]; then
  RESULTS_FILE="$ORCHESTRAIL_TEST_RESULTS"
  if mkdir -p -- "$RESULTS_FILE.groups" 2>/dev/null && [ -w "$RESULTS_FILE.groups" ] &&
    rm -f -- "$RESULTS_FILE.groups/index.tsv" "$RESULTS_FILE.groups"/[0-9][0-9].log 2>/dev/null; then
    ACCEPTANCE_GROUP_DIR="$RESULTS_FILE.groups"
    ACCEPTANCE_GROUP_LOG="$ACCEPTANCE_GROUP_DIR/01.log"
  fi
fi
OBSERVE_RESULTS=
if [ -n "$RESULTS_FILE" ] || [ "$RESULT_TIMINGS" = 1 ]; then
  OBSERVE_RESULTS=1
fi

# These usage groups discard their output at the call site. While group logs are kept,
# each runs through a same-named wrapper that sends that output to its group log instead.
if [ -n "$ACCEPTANCE_GROUP_DIR" ]; then
  for acceptance_function in usage_warning_acceptance usage_report_acceptance usage_resolution_acceptance; do
    eval "kept_$(declare -f "$acceptance_function")"
    eval "$acceptance_function() { kept_$acceptance_function \"\$@\" > \"\$ACCEPTANCE_GROUP_LOG\" 2>&1; }"
  done
  unset acceptance_function
fi

# Keep an acceptance group's complete output in its log without changing its result.
keep_acceptance_output() {
  printf '%s\n' "$1" 2>/dev/null > "$ACCEPTANCE_GROUP_LOG" || :
}

# Record one result for the opt-in results file, group index and timing line.
observe_result() {
  local status="$1" desc="$2" previous elapsed
  if [ -n "$RESULTS_FILE" ]; then
    printf '%s\t%s\0' "$status" "$desc" 2>/dev/null >> "$RESULTS_FILE" || :
    if [ -n "$ACCEPTANCE_GROUP_DIR" ] && [ -e "$ACCEPTANCE_GROUP_LOG" ]; then
      printf '%02d\t%s\n' "$ACCEPTANCE_GROUP_ORDINAL" "$desc" 2>/dev/null >> "$ACCEPTANCE_GROUP_DIR/index.tsv" || :
      ACCEPTANCE_GROUP_ORDINAL=$((ACCEPTANCE_GROUP_ORDINAL + 1))
      printf -v ACCEPTANCE_GROUP_LOG '%s/%02d.log' "$ACCEPTANCE_GROUP_DIR" "$ACCEPTANCE_GROUP_ORDINAL"
    fi
  fi
  if [ "$RESULT_TIMINGS" = 1 ]; then
    previous="$RESULT_UPTIME_MS"
    if read_result_uptime_ms; then
      elapsed=$((RESULT_UPTIME_MS - previous))
      [ "$elapsed" -ge 0 ] || elapsed=0
      echo "  time_ms=$elapsed"
    fi
  fi
  return 0
}

check() {
  local desc="$1"
  local result="$2"
  # Keep interpolated result labels stable across source file moves.
  case "$desc" in
    "ORCH: rules/contract-"*".md exists"|"ORCH: rules/contract-"*".md is always_on"|\
    "ORCH: base_commit in canonical leaf block (contract-"*".md)"|\
    "ORCH: no obsolete commit number ban in contract-"*".md")
      desc=${desc//contract-git-flow.md/git-flow.md}
      desc=${desc//contract-orchestration.md/orchestration.md}
      desc=${desc//contract-phases.md/workflow-globals.md}
      desc=${desc//contract-state-files.md/workflow-reference.md}
      ;;
  esac
  if [ "$result" = "pass" ]; then
    echo "[PASS] $desc"
    PASS=$((PASS + 1))
    [ -z "${OBSERVE_RESULTS-}" ] || observe_result PASS "$desc"
  elif [[ "$result" == skip:* ]]; then
    echo "[SKIP] $desc: ${result#skip: }"
    SKIP=$((SKIP + 1))
    [ -z "${OBSERVE_RESULTS-}" ] || observe_result SKIP "$desc"
  else
    echo "[FAIL] $desc: $result"
    FAIL=$((FAIL + 1))
    [ -z "${OBSERVE_RESULTS-}" ] || observe_result FAIL "$desc"
  fi
}
# <<< result helpers

# >>> acceptance scheduler
# Acceptance groups are registered with `acceptance_group <name> <expression>`, or with
# `acceptance_literal_group` reading the group's sequential result text on stdin: exactly
# the two lines `check "<name>" \` and `  "$(<expression>)"`, the name free of quotes,
# backslashes, `$` and backquotes; any other text exits 2 before any group runs. Groups
# are run by `run_acceptance_groups`, which prints `check "<name>" "$(<expression>)"` for
# each group in registration order, the expression reading stdin from /dev/null.
# ORCHESTRAIL_TEST_JOBS sets the number of groups that run at once: unset, the usable CPUs
# up to 4 (the affinity reduced to the rounded-up cgroup v2 `cpu.max` quota, else 1); set,
# a positive integer without leading zeros, clamped to 37, else the run exits 2 before its
# first result. Focused flags exit earlier and never read it. With one job, or before bash
# 5.1, which lacks `wait -n -p`, every group runs in this shell. With more, each group
# runs in its own worker: a background subshell in its own process group, ignoring the
# terminal's background read and write stops, whose stdout, stderr, result, status and
# group log go to private files, replayed at the group's block once every earlier block is
# printed; a worker that leaves no complete record reports `acceptance worker record
# missing`. Only groups named in ACCEPTANCE_PARALLEL_GROUPS run beside others; any other
# group runs alone. Workers start the groups named in ACCEPTANCE_FIRST_GROUPS first, in that
# list's order, then the others in registration order; a listed name that is not registered,
# or is listed twice, exits 2 before any group runs, whatever the job count. A worker owns its process group, every process whose environment holds
# its ORCHESTRAIL_ACCEPTANCE_WORKER entry (which reaches descendants that start new
# sessions) and their descendants. Each worker's group is recorded with its leader's start
# identity and owned only while that leader is absent or keeps the identity; processes are
# read from /proc, else from `ps`. When a worker ends, its remaining processes are stopped
# (TERM, then KILL after 2 s) before its slot is reused, and the region returns only after
# every owned process has ended. When waiting for the workers fails three times in a row,
# the region stops every worker, starts no further group and reports each group without a
# complete record as missing. INT or TERM stops every owned process the same way and exits
# 130 or 143 without a summary.
ACCEPTANCE_JOBS=1
if [ "${ORCHESTRAIL_TEST_JOBS+set}" = set ]; then
  if ! [[ "$ORCHESTRAIL_TEST_JOBS" =~ ^[1-9][0-9]*$ ]]; then
    printf 'ERROR: ORCHESTRAIL_TEST_JOBS must be a positive integer without leading zeros, not %q\n' \
      "$ORCHESTRAIL_TEST_JOBS" >&2
    exit 2
  fi
  if [ "${#ORCHESTRAIL_TEST_JOBS}" -gt 2 ] || [ "$ORCHESTRAIL_TEST_JOBS" -gt 37 ]; then
    ACCEPTANCE_JOBS=37
  else
    ACCEPTANCE_JOBS="$ORCHESTRAIL_TEST_JOBS"
  fi
else
  acceptance_cpus="$(env -u OMP_NUM_THREADS -u OMP_THREAD_LIMIT nproc 2>/dev/null)" ||
    acceptance_cpus="$(getconf _NPROCESSORS_ONLN 2>/dev/null)" || acceptance_cpus=1
  if [[ "$acceptance_cpus" =~ ^[1-9][0-9]{0,5}$ ]]; then
    # The cgroup v2 quota of this process's own cgroup, rounded up, bounds the affinity.
    acceptance_cgroup=
    acceptance_quota=
    acceptance_period=
    acceptance_extra=
    if [ -r /proc/self/cgroup ]; then
      while IFS= read -r acceptance_line; do
        case "$acceptance_line" in
          0::*) acceptance_cgroup="${acceptance_line#0::}"; break ;;
        esac
      done < /proc/self/cgroup || :
    fi
    acceptance_cpu_max="/sys/fs/cgroup/${acceptance_cgroup#/}/cpu.max"
    if [ -n "$acceptance_cgroup" ] && [ -r "$acceptance_cpu_max" ]; then
      read -r acceptance_quota acceptance_period acceptance_extra < "$acceptance_cpu_max" || :
    fi
    if [[ "$acceptance_quota" =~ ^[0-9]{1,18}$ && "$acceptance_period" =~ ^[0-9]{1,18}$ ]] &&
      [ -z "$acceptance_extra" ] && [ $((10#$acceptance_quota)) -gt 0 ] &&
      [ $((10#$acceptance_period)) -gt 0 ]; then
      acceptance_quota=$(((10#$acceptance_quota + 10#$acceptance_period - 1) / 10#$acceptance_period))
      [ "$acceptance_quota" -ge "$acceptance_cpus" ] || acceptance_cpus="$acceptance_quota"
    fi
    ACCEPTANCE_JOBS=$((acceptance_cpus < 4 ? acceptance_cpus : 4))
  fi
  unset acceptance_cpus acceptance_cgroup acceptance_line acceptance_cpu_max acceptance_quota \
    acceptance_period acceptance_extra
fi

ACCEPTANCE_NAMES=()
ACCEPTANCE_EXPRESSIONS=()
ACCEPTANCE_PARALLEL_GROUPS=()
ACCEPTANCE_FIRST_GROUPS=()
ACCEPTANCE_RUN_DIR=
ACCEPTANCE_EXCLUSIVE=0
declare -A ACCEPTANCE_RUNNING=()
declare -A ACCEPTANCE_GROUPS=()

acceptance_group() {
  ACCEPTANCE_NAMES+=("$1")
  ACCEPTANCE_EXPRESSIONS+=("$2")
}

acceptance_literal_group() {
  local head='^check "([^"\\$`]+)" \\$' tail='^  "\$\((.+)\)"$' name
  local -a lines=()
  mapfile -t lines
  if [ "${#lines[@]}" -ne 2 ] || ! [[ "${lines[0]}" =~ $head ]]; then
    printf 'ERROR: an acceptance group must be two literal result lines, not %q\n' "${lines[*]-}" >&2
    exit 2
  fi
  name="${BASH_REMATCH[1]}"
  if ! [[ "${lines[1]}" =~ $tail ]]; then
    printf 'ERROR: acceptance group %s must end with one "$(<expression>)" line, not %q\n' \
      "$name" "${lines[1]}" >&2
    exit 2
  fi
  acceptance_group "$name" "${BASH_REMATCH[1]}"
}

acceptance_is_parallel() {
  local name
  for name in "${ACCEPTANCE_PARALLEL_GROUPS[@]}"; do
    [ "$name" != "$1" ] || return 0
  done
  return 1
}

# Stop the processes owned by the workers with the given marker (a trailing slash matches
# every worker of this run) and process groups: TERM, then KILL after 2 s, until all ended.
# A group is `<group>`, owned without a leader check, or `<group>:<start identity>`, owned
# only while its leader is absent or has that start identity. The process table comes from
# /proc where it exists, else from `ps`; without either, one warning line is printed.
acceptance_stop_owned() {
  python3 -I - "$@" <<'PYACCEPTANCESTOP' || :
import os
import signal
import subprocess
import sys
import time

PROC = "/proc"
marker = os.fsencode("ORCHESTRAIL_ACCEPTANCE_WORKER=" + sys.argv[1])
every_worker = marker.endswith(b"/")
groups = {}
for value in sys.argv[2:]:
    group, separator, identity = value.partition(":")
    if group.isdigit():
        groups[int(group)] = " ".join(identity.split()) if separator else None
GRACE_SECONDS = 2.0
marks = {}
# A started stop completes; the validator handles INT and TERM once it returns.
signal.signal(signal.SIGINT, signal.SIG_IGN)
signal.signal(signal.SIGTERM, signal.SIG_IGN)


class Unavailable(Exception):
    pass


def live(state):
    return state not in (b"Z", b"X")


def proc_table():
    table = {}
    for entry in os.listdir(PROC):
        if entry.isdigit():
            try:
                with open(f"{PROC}/{entry}/stat", "rb") as handle:
                    fields = handle.read().rpartition(b")")[2].split()
                table[int(entry)] = (fields[0], int(fields[1]), int(fields[2]), fields[19].decode())
            except (OSError, IndexError, ValueError):
                pass
    return table


def ps_lines(*options):
    try:
        completed = subprocess.run(["ps", *options], stdin=subprocess.DEVNULL, capture_output=True,
                                   env=dict(os.environ, LC_ALL="C"), timeout=30)
    except (OSError, subprocess.SubprocessError) as error:
        raise Unavailable(f"ps failed: {error}") from None
    if completed.returncode != 0:
        detail = completed.stderr.decode(errors="replace").strip().splitlines()[:1]
        raise Unavailable(": ".join([f"ps exited with status {completed.returncode}", *detail]))
    return completed.stdout.splitlines()


def ps_table():
    table = {}
    for line in ps_lines("-A", "-o", "pid=,ppid=,pgid=,stat=,lstart="):
        fields = line.split()
        try:
            table[int(fields[0])] = (fields[3][:1], int(fields[1]), int(fields[2]),
                                     b" ".join(fields[4:]).decode())
        except (IndexError, ValueError):
            pass
    if not table:
        raise Unavailable("ps listed no processes")
    return table


def process_table():
    try:
        return proc_table() if os.path.isdir(PROC) else ps_table()
    except OSError as error:
        raise Unavailable(str(error)) from None


def token_marked(listing):
    listing = b" " + listing
    return (b" " + marker) in listing if every_worker else (b" " + marker + b" ") in listing + b" "


def environment_marks(pids):
    """Return the given processes whose environment holds the marker."""
    if os.path.isdir(PROC):
        found = set()
        for pid in pids:
            try:
                with open(f"{PROC}/{pid}/environ", "rb") as handle:
                    items = handle.read().split(b"\0")
            except OSError:
                items = []
            if any(item == marker or (every_worker and item.startswith(marker)) for item in items):
                found.add(pid)
        return found
    try:
        lines = ps_lines("-E", "-ww", "-A", "-o", "pid=,command=")
    except Unavailable:
        return set()
    found = set()
    for line in lines:
        head, _, listing = line.strip().partition(b" ")
        if head.isdigit() and int(head) in pids and token_marked(listing):
            found.add(int(head))
    return found


def owned(table):
    protected, pid = set(), os.getpid()
    while pid in table and pid not in protected:
        protected.add(pid)
        pid = table[pid][1]
    protected.update(child for child, entry in table.items() if entry[1] == os.getpid())
    recorded = {group for group, identity in groups.items()
                if identity is None or group not in table or table[group][3] == identity}
    candidates = {pid for pid, (state, _, _, _) in table.items() if pid not in protected and live(state)}
    unread = {pid for pid in candidates if table[pid][2] not in recorded and (pid, table[pid][3]) not in marks}
    if unread:
        marked = environment_marks(unread)
        marks.update(((pid, table[pid][3]), pid in marked) for pid in unread)
    found = {pid for pid in candidates if table[pid][2] in recorded or marks[pid, table[pid][3]]}
    children = {}
    for pid, (_, parent, _, _) in table.items():
        children.setdefault(parent, []).append(pid)
    pending = list(found)
    while pending:
        for child in children.get(pending.pop(), ()):
            if child not in found and child not in protected and live(table[child][0]):
                found.add(child)
                pending.append(child)
    return found


began, terminated = time.monotonic(), set()
while True:
    try:
        table = process_table()
    except Unavailable as error:
        reason = " ".join(str(error).split()) or "no process table"
        print(f"WARNING: acceptance cleanup unavailable: {reason}", file=sys.stderr)
        sys.exit(1)
    alive = owned(table)
    if not alive:
        break
    elapsed = time.monotonic() - began
    number = signal.SIGTERM if elapsed < GRACE_SECONDS else signal.SIGKILL
    for pid in alive:
        if number == signal.SIGKILL or (pid, table[pid][3]) not in terminated:
            try:
                os.kill(pid, number)
            except OSError:
                pass
            terminated.add((pid, table[pid][3]))
    if elapsed > GRACE_SECONDS + 5:
        sys.exit(1)
    time.sleep(0.02)
PYACCEPTANCESTOP
}

acceptance_interrupt() {
  trap '' INT TERM
  local pid
  local -a groups=("${ACCEPTANCE_GROUPS[@]}")
  if [ -n "$ACCEPTANCE_RUN_DIR" ]; then
    # A worker interrupted before its record keeps its group without a leader check.
    for pid in "${!ACCEPTANCE_RUNNING[@]}"; do
      [ -n "${ACCEPTANCE_GROUPS[$pid]+set}" ] || groups+=("$pid")
    done
    acceptance_stop_owned "$ACCEPTANCE_RUN_DIR/" "${groups[@]}"
    rm -rf -- "$ACCEPTANCE_RUN_DIR"
  fi
  exit "$1"
}

# Record the process group of worker $1 with its leader's start identity: the starttime in
# /proc where /proc exists, else the `ps` lstart with single spaces. A worker whose identity
# cannot be read is not recorded; its environment marker still owns its processes.
acceptance_record_group() {
  local identity= stat= IFS=' '
  local -a fields=()
  if [ -d /proc ]; then
    { read -r stat < "/proc/$1/stat"; } 2>/dev/null || :
    read -r -a fields <<< "${stat##*)}" || :
    identity="${fields[19]-}"
  else
    identity="$(LC_ALL=C ps -o lstart= -p "$1" 2>/dev/null)" || identity=
    read -r -a fields <<< "$identity" || :
    identity="${fields[*]-}"
  fi
  if [ -n "$identity" ]; then
    ACCEPTANCE_GROUPS[$1]="$1:$identity"
  fi
}

# Start the worker of group $1 in its own process group with private output files.
acceptance_start_worker() {
  local index="$1" base="$ACCEPTANCE_RUN_DIR/$1"
  set -m
  (
    trap '' TTIN TTOU
    export ORCHESTRAIL_ACCEPTANCE_WORKER="$base"
    ACCEPTANCE_GROUP_LOG=/dev/null
    [ -z "$ACCEPTANCE_GROUP_DIR" ] || ACCEPTANCE_GROUP_LOG="$base.log"
    started=0
    finished=0
    ! read_result_uptime_ms || started="$RESULT_UPTIME_MS"
    result="$(eval "${ACCEPTANCE_EXPRESSIONS[index]}")" || :
    ! read_result_uptime_ms || finished="$RESULT_UPTIME_MS"
    printf '%s' "$result" > "$base.result"
    printf '%s\n' "$((finished > started ? finished - started : 0))" > "$base.status.tmp"
    mv -f -- "$base.status.tmp" "$base.status"
  ) > "$base.stdout" 2> "$base.stderr" < /dev/null &
  ACCEPTANCE_RUNNING[$!]="$index"
  set +m
  acceptance_record_group "$!"
}

# Print the block of group $1 from its worker's private files.
acceptance_replay() {
  local index="$1" base="$ACCEPTANCE_RUN_DIR/$1" duration result
  cat -- "$base.stdout" 2>/dev/null || :
  cat -- "$base.stderr" >&2 2>/dev/null || :
  if [ -f "$base.status" ] && [ -f "$base.result" ] && read -r duration < "$base.status" &&
    [[ "$duration" =~ ^[0-9]+$ ]]; then
    result=
    IFS= read -r -d '' result < "$base.result" || :
    if [ -n "$ACCEPTANCE_GROUP_DIR" ] && [ -e "$base.log" ]; then
      mv -f -- "$base.log" "$ACCEPTANCE_GROUP_LOG" 2>/dev/null || :
    fi
    if [ "$RESULT_TIMINGS" = 1 ] && read_result_uptime_ms; then
      RESULT_UPTIME_MS=$((RESULT_UPTIME_MS - duration))
    fi
    check "${ACCEPTANCE_NAMES[index]}" "$result"
  else
    check "${ACCEPTANCE_NAMES[index]}" 'acceptance worker record missing'
  fi
}

# Whether group $1 may start now: a parallel group while fewer than the jobs run and no
# other group runs alone, any other group only when nothing runs.
acceptance_admissible() {
  local running="${#ACCEPTANCE_RUNNING[@]}"
  if [ "$ACCEPTANCE_EXCLUSIVE" = 1 ]; then
    return 1
  fi
  if acceptance_is_parallel "${ACCEPTANCE_NAMES[$1]}"; then
    [ "$running" -lt "$ACCEPTANCE_JOBS" ]
  else
    [ "$running" -eq 0 ]
  fi
}

acceptance_run_workers() {
  local count="${#ACCEPTANCE_NAMES[@]}" next=0 printed=0 failures=0 pid index status
  local name
  local -a ended=() order=()
  local -A finished=() first=()
  # Start order: the groups named in ACCEPTANCE_FIRST_GROUPS in that order, then the others
  # in registration order. Blocks are still printed in registration order.
  for name in "${ACCEPTANCE_FIRST_GROUPS[@]}"; do
    for ((index = 0; index < count; index++)); do
      if [ "${ACCEPTANCE_NAMES[index]}" = "$name" ]; then
        order+=("$index")
        first[$index]=1
      fi
    done
  done
  for ((index = 0; index < count; index++)); do
    [ -n "${first[$index]+set}" ] || order+=("$index")
  done
  ACCEPTANCE_RUNNING=()
  ACCEPTANCE_GROUPS=()
  ACCEPTANCE_EXCLUSIVE=0
  ACCEPTANCE_RUN_DIR="$(mktemp -d "${TMPDIR:-/tmp}/validator-acceptance.XXXXXX" 2>/dev/null)" ||
    ACCEPTANCE_RUN_DIR=
  if [ -z "$ACCEPTANCE_RUN_DIR" ]; then
    for ((index = 0; index < count; index++)); do
      check "${ACCEPTANCE_NAMES[index]}" 'acceptance worker record missing'
    done
    return 0
  fi
  trap 'acceptance_interrupt 130' INT
  trap 'acceptance_interrupt 143' TERM
  while [ "$printed" -lt "$count" ]; do
    while [ "$next" -lt "$count" ] && acceptance_admissible "${order[next]}"; do
      acceptance_is_parallel "${ACCEPTANCE_NAMES[${order[next]}]}" || ACCEPTANCE_EXCLUSIVE=1
      acceptance_start_worker "${order[next]}"
      next=$((next + 1))
    done
    while [ "$printed" -lt "$count" ] && [ -n "${finished[$printed]+set}" ]; do
      acceptance_replay "$printed"
      printed=$((printed + 1))
    done
    [ "${#ACCEPTANCE_RUNNING[@]}" -gt 0 ] || continue
    pid=
    status=0
    wait -n -p pid || status=$?
    if [ -z "$pid" ] && [ "$status" -eq 127 ]; then
      # No job is left to wait for: every recorded worker has ended.
      ended=("${!ACCEPTANCE_RUNNING[@]}")
    elif [ -n "$pid" ] && [ -n "${ACCEPTANCE_RUNNING[$pid]+set}" ]; then
      ended=("$pid")
    elif [ -n "$pid" ]; then
      failures=0
      continue
    else
      failures=$((failures + 1))
      [ "$failures" -ge 3 ] || continue
      # Waiting keeps failing: stop every worker and start no further group.
      printf 'ERROR: acceptance workers cannot be awaited (wait status %s); stopping them\n' \
        "$status" >&2
      ended=("${!ACCEPTANCE_RUNNING[@]}")
      for ((index = next; index < count; index++)); do
        finished[${order[index]}]=1
      done
      next="$count"
    fi
    failures=0
    for pid in "${ended[@]}"; do
      index="${ACCEPTANCE_RUNNING[$pid]}"
      unset 'ACCEPTANCE_RUNNING[$pid]'
      # After wait, an unrecorded process group may already belong to another job.
      acceptance_stop_owned "$ACCEPTANCE_RUN_DIR/$index" ${ACCEPTANCE_GROUPS[$pid]+"${ACCEPTANCE_GROUPS[$pid]}"}
      acceptance_is_parallel "${ACCEPTANCE_NAMES[index]}" || ACCEPTANCE_EXCLUSIVE=0
      finished[$index]=1
    done
  done
  acceptance_stop_owned "$ACCEPTANCE_RUN_DIR/" "${ACCEPTANCE_GROUPS[@]}"
  trap - INT TERM
  rm -rf -- "$ACCEPTANCE_RUN_DIR"
  ACCEPTANCE_RUN_DIR=
}

# Exit 2 unless every name in ACCEPTANCE_FIRST_GROUPS is a registered group listed once.
acceptance_check_first_groups() {
  local name registered index
  local -A listed=()
  for name in "${ACCEPTANCE_FIRST_GROUPS[@]}"; do
    registered=0
    for ((index = 0; index < ${#ACCEPTANCE_NAMES[@]}; index++)); do
      [ "${ACCEPTANCE_NAMES[index]}" != "$name" ] || registered=1
    done
    if [ "$registered" = 0 ] || [ -n "${listed[$name]+set}" ]; then
      printf 'ERROR: ACCEPTANCE_FIRST_GROUPS must name each registered acceptance group at most once, not %q\n' \
        "$name" >&2
      exit 2
    fi
    listed[$name]=1
  done
}

run_acceptance_groups() {
  local index
  acceptance_check_first_groups
  if [ "$ACCEPTANCE_JOBS" -gt 1 ] && [ "${#ACCEPTANCE_NAMES[@]}" -gt 0 ] &&
    { [ "${BASH_VERSINFO[0]}" -gt 5 ] ||
      { [ "${BASH_VERSINFO[0]}" -eq 5 ] && [ "${BASH_VERSINFO[1]}" -ge 1 ]; }; }; then
    acceptance_run_workers
  else
    for ((index = 0; index < ${#ACCEPTANCE_NAMES[@]}; index++)); do
      check "${ACCEPTANCE_NAMES[index]}" "$(eval "${ACCEPTANCE_EXPRESSIONS[index]}" < /dev/null)"
    done
  fi
  ACCEPTANCE_NAMES=()
  ACCEPTANCE_EXPRESSIONS=()
}
# <<< acceptance scheduler

# ── Group 1: Protected section writers ───────────────────────────────

check "## Task Analysis has writer" \
  "$(grep -ql '## Task Analysis' workflows/discovery-analyze.md 2>/dev/null && echo pass || echo 'discovery-analyze.md missing ## Task Analysis')"

check "decomposition: complete has writer" \
  "$(grep -ql 'decomposition: complete' workflows/discovery-decompose.md 2>/dev/null && echo pass || echo 'discovery-decompose.md missing decomposition: complete')"

check "## Solution Design has writer" \
  "$(grep -ql '## Solution Design' workflows/discovery-design.md 2>/dev/null && echo pass || echo 'discovery-design.md missing ## Solution Design')"

check "## Subtask Progress has writer" \
  "$(grep -ql '## Subtask Progress' workflows/atomic-execution-implement.md 2>/dev/null && echo pass || echo 'atomic-execution-implement.md missing ## Subtask Progress')"

check "## Execution Report has writer" \
  "$(grep -ql '## Execution Report' workflows/execution-execute.md 2>/dev/null && echo pass || echo 'execution-execute.md missing ## Execution Report')"

check "## Contract Check has writer" \
  "$(grep -ql '## Contract Check' workflows/validation-contract.md 2>/dev/null && echo pass || echo 'validation-contract.md missing ## Contract Check')"

check "## Code Review has writer" \
  "$(grep -ql '## Code Review' workflows/validation-review.md 2>/dev/null && echo pass || echo 'validation-review.md missing ## Code Review')"

check "## Issue List has writer" \
  "$(grep -ql '## Issue List' workflows/validation-issues.md 2>/dev/null && echo pass || echo 'validation-issues.md missing ## Issue List')"

check "## Fix-Tasks has writer" \
  "$(grep -ql '## Fix-Tasks' workflows/validation-create-fixes.md 2>/dev/null && echo pass || echo 'validation-create-fixes.md missing ## Fix-Tasks')"

check "## Deferred has writer" \
  "$(grep -ql '## Deferred' workflows/validation-finalize.md 2>/dev/null && echo pass || echo 'validation-finalize.md missing ## Deferred')"

# ── Group 2: Atomic status vocabulary ────────────────────────────────

# Anchored to the definition line, not to a bare mention: every one of these words also
# appears elsewhere in the file (## Phases, the plan.md table, the composite fields), so a
# substring check passed even when the vocabulary line itself was deleted.
ATOMIC_STATUS_LINE="$(grep 'Status values for atomic-execution / atomic-validation:' rules/contract-phases.md 2>/dev/null || true)"
check "Atomic status vocabulary line present in workflow-globals" \
  "$([ -n "$ATOMIC_STATUS_LINE" ] && echo pass || echo 'contract-phases.md has no atomic-status vocabulary definition line')"

for status in not-started in-progress complete blocked skipped failed; do
  check "Atomic status '$status' defined in workflow-globals vocabulary line" \
    "$(printf '%s' "$ATOMIC_STATUS_LINE" | grep -q "\`$status\`" && echo pass || echo "contract-phases.md atomic status vocabulary is missing: $status")"
done

# ── Group 3: plan.md status vocabulary ───────────────────────────────

# Anchored to a table row in the "Subtask statuses in plan.md" table, for the same reason.
for status in not-started in-progress done reviewed deferred blocked not-reached; do
  check "plan.md status '$status' has a row in the workflow-globals status table" \
    "$(grep -qE "^\| \`$status\` \|" rules/contract-state-fixes.md 2>/dev/null && echo pass || echo "contract-phases.md plan.md status table is missing a row for: $status")"
done

# ── Group 4: pd-analyze reads correct root files ─────────────────────


check "pd-analyze references memory/state.md" \
  "$(grep -q 'memory/state\.md' workflows/discovery-analyze.md 2>/dev/null && echo pass || echo 'discovery-analyze.md missing memory/state.md reference')"

check "pd-analyze references principles/architecture.md" \
  "$(grep -q 'principles/architecture\.md' workflows/discovery-analyze.md 2>/dev/null && echo pass || echo 'discovery-analyze.md missing principles/architecture.md reference')"

# ── Group 5: pae-implement reads runbook, not CLAUDE.md for commands ─

check "pae-implement references runbook.md" \
  "$(grep -q 'runbook\.md' workflows/atomic-execution-implement.md 2>/dev/null && echo pass || echo 'atomic-execution-implement.md missing runbook.md reference')"

# ── Group 6: Status Translation Table completeness ───────────────────
# Note: Status Translation Table was moved to contract-state-files.md in Step 1.
# These checks target contract-state-files.md, not contract-phases.md.

check "Translation table: complete (atomic-execution)" \
  "$(grep -q 'complete.*atomic-execution' rules/contract-state-progress.md 2>/dev/null && echo pass || echo 'Status Translation Table missing: complete (atomic-execution)')"

check "Translation table: complete (atomic-validation)" \
  "$(grep -q 'complete.*atomic-validation' rules/contract-state-progress.md 2>/dev/null && echo pass || echo 'Status Translation Table missing: complete (atomic-validation)')"

# Each row is asserted as a source→target mapping, not as a bare mention of the word:
# deleting the whole table used to leave these three checks passing.
check "Translation table: blocked → blocked row" \
  "$(grep -qE "^\| \`blocked\` +\| +\`blocked\`" rules/contract-state-progress.md 2>/dev/null && echo pass || echo 'Status Translation Table missing the blocked → blocked row')"

check "Translation table: skipped → not-reached row" \
  "$(grep -qE "^\| \`skipped\` +\| +\`not-reached\`" rules/contract-state-progress.md 2>/dev/null && echo pass || echo 'Status Translation Table missing the skipped → not-reached row')"

check "Translation table: failed → blocked row" \
  "$(grep -qE "^\| \`failed\` +\| +\`blocked\`" rules/contract-state-progress.md 2>/dev/null && echo pass || echo 'Status Translation Table missing the failed → blocked row')"

# ── Group 7: pd-archive exists ───────────────────────────────────────

check "pd-archive.md exists" \
  "$([ -f workflows/discovery-archive.md ] && echo pass || echo 'workflows/discovery-archive.md not found (created in Step 6)')"

# ── Group 8: state-archive pointer protection in compress-state ───────

check "compress-state protects state-archive pointers" \
  "$(grep -q 'state-archive' workflows/compress-state.md 2>/dev/null && echo pass || echo 'compress-state.md missing state-archive.md pointer protection (added in Step 7)')"

# ── Group 9: Composite block format in contract-phases ──────────────

check "workflow-globals has [composite] block kind" \
  "$(grep -q '\[composite\]' rules/contract-phases.md 2>/dev/null && echo pass || echo 'contract-phases.md missing [composite] block kind')"

check "workflow-globals has rollup: field" \
  "$(grep -q 'rollup:' rules/contract-phases.md 2>/dev/null && echo pass || echo 'contract-phases.md missing rollup: field definition')"

check "workflow-globals has integration-validation: field" \
  "$(grep -q 'integration-validation:' rules/contract-phases.md 2>/dev/null && echo pass || echo 'contract-phases.md missing integration-validation: field definition')"

check "phase-composite-validation.md exists" \
  "$([ -f workflows/composite-validation.md ] && echo pass || echo 'workflows/composite-validation.md not found')"

check "pav-close triggers composite validation" \
  "$(grep -q 'composite-validation' workflows/atomic-validation-close.md 2>/dev/null && echo pass || echo 'atomic-validation-close.md missing composite validation trigger')"

check "pe-execute handles composite rows" \
  "$(grep -q 'composite' workflows/execution-execute.md 2>/dev/null && echo pass || echo 'execution-execute.md missing composite row handling')"

check "pe-finalize has composite reconciliation" \
  "$(grep -q 'composite' workflows/execution-finalize.md 2>/dev/null && echo pass || echo 'execution-finalize.md missing composite reconciliation')"

check "pae-finalize has composite rollup step" \
  "$(grep -q 'rollup' workflows/atomic-execution-finalize.md 2>/dev/null && echo pass || echo 'atomic-execution-finalize.md missing composite rollup step')"

# B-2 regression: contract-phases declared the [composite] block "written by pd-decompose",
# but pd-decompose only ever wrote the ## Decomposition marker. Every composite task
# dead-ended at its first composite subtask because five readers stop on a missing block.
# Grepping for "[composite]" alone is not enough — the string also occurs in reader files;
# the writer must emit the block header AND carry the upsert rule that makes a re-run safe.
check "COMPOSITE: pd-decompose writes the ## Subtask Progress section" \
  "$(grep -q 'Initialise `## Subtask Progress`' workflows/discovery-decompose.md 2>/dev/null && echo pass || echo 'discovery-decompose.md does not initialise ## Subtask Progress — the composite and leaf blocks every pe-*/pae-*/pav-* reader depends on have no writer')"

check "COMPOSITE: pd-decompose emits the [composite] block header itself" \
  "$(grep -qE '^ *\[composite\] T-XX \| <name> \| rollup: not-started \| integration-validation: not-started' workflows/discovery-decompose.md 2>/dev/null && echo pass || echo 'discovery-decompose.md does not emit a [composite] block header with rollup: not-started and integration-validation: not-started')"

check "COMPOSITE: pd-decompose writes children: in the block it creates" \
  "$(grep -qE '^ *children: T-XXa' workflows/discovery-decompose.md 2>/dev/null && echo pass || echo 'discovery-decompose.md writes no children: line — execution-execute and composite-validation both read that field')"

# The upsert rule is the half that keeps a Guard-confirmed re-run from destroying progress.
PD_UPSERT="$(awk '/\*\*Upsert semantics/,/tripwire/' workflows/discovery-decompose.md 2>/dev/null || true)"
check "COMPOSITE: pd-decompose upserts by ID (no duplicate block)" \
  "$(printf '%s' "$PD_UPSERT" | grep -qi 'never write a duplicate block' && echo pass || echo 'discovery-decompose.md ## Subtask Progress step has no no-duplicate-block rule — a re-run appends a second block for the same T-XX')"

check "COMPOSITE: pd-decompose re-run never resets a status past not-started" \
  "$(printf '%s' "$PD_UPSERT" | grep -qi 'never reset a block whose' && printf '%s' "$PD_UPSERT" | grep -q 'beyond `not-started`' && echo pass || echo 'discovery-decompose.md ## Subtask Progress step does not forbid resetting a status already beyond not-started — a re-run wipes recorded progress')"

# Writer and readers must agree on the field name, not merely both mention composites.
for reader in workflows/execution-execute.md workflows/composite-validation.md; do
  check "COMPOSITE: $(basename $reader) reads children: — the field pd-decompose writes" \
    "$(grep -q 'children:' "$reader" 2>/dev/null && grep -qE '^ *children: T-XXa' workflows/discovery-decompose.md 2>/dev/null && echo pass || echo "$reader and workflows/discovery-decompose.md disagree on the composite children field name")"
done

# ── Group 10: Classifier and depth-2 cap ─────────────────────────────

check "pd-decompose references autonomous classifier (S1-S5)" \
  "$(grep -q 'S1\|S2\|S3\|S4\|S5' workflows/discovery-decompose.md 2>/dev/null && echo pass || echo 'discovery-decompose.md missing S1-S5 signal references')"

check "pd-decompose enforces depth-2 cap" \
  "$(grep -qi 'depth-2\|depth 2' workflows/discovery-decompose.md 2>/dev/null && echo pass || echo 'discovery-decompose.md missing depth-2 cap enforcement')"

check "workflow-reference has Autonomous Subtask Classifier" \
  "$(grep -q 'Autonomous Subtask Classifier' rules/protocol-subtask-classifier.md 2>/dev/null && echo pass || echo 'protocol-subtask-classifier.md missing Autonomous Subtask Classifier section')"

check "workflow-reference has Type 2 nesting rule (S2>=2 AND S5>=2)" \
  "$(grep -q 'S2 ≥ 2' rules/protocol-subtask-classifier.md 2>/dev/null && echo pass || echo 'protocol-subtask-classifier.md missing Type 2 rule (S2 >= 2 AND S5 >= 2)')"

check "workflow-reference has Type 3 rule (S4 AND S3>=2)" \
  "$(grep -q 'S4.*S3\|Type 3' rules/protocol-subtask-classifier.md 2>/dev/null && echo pass || echo 'protocol-subtask-classifier.md missing Type 3 rule')"

check "pv-create-fixes has D8 sibling naming" \
  "$(grep -q 'sibling letter\|D8' workflows/validation-create-fixes.md 2>/dev/null && echo pass || echo 'validation-create-fixes.md missing D8 sibling-letter naming')"

check "pv-create-fixes reverts composite on fix creation" \
  "$(grep -q 'Revert\|integration-validation.*not-started' workflows/validation-create-fixes.md 2>/dev/null && echo pass || echo 'validation-create-fixes.md missing parent composite reversion')"

check "pd-finalize exempts composites from Steps-count rule" \
  "$(grep -q 'type: composite\|composite.*Steps' workflows/discovery-finalize.md 2>/dev/null && echo pass || echo 'discovery-finalize.md missing composite Steps-count exemption')"

check "pae-implement has tripwire check" \
  "$(grep -qi 'tripwire' workflows/atomic-execution-implement.md 2>/dev/null && echo pass || echo 'atomic-execution-implement.md missing tripwire check section')"

check "## Decomposition Decisions in workflow-reference" \
  "$(grep -q 'Decomposition Decisions' rules/protocol-subtask-classifier.md 2>/dev/null && echo pass || echo 'protocol-subtask-classifier.md missing Decomposition Decisions format')"

# ── Group 11: C-1 regression — no domain terms in Type 3 logic ───────
# Logic must use abstract role names; domain terms (client, server) allowed only in example blocks.

check "C-1: pd-decompose Type 3 instruction uses producer not client" \
  "$(grep -A20 'When Type 3 re-slicing is selected' workflows/discovery-decompose.md 2>/dev/null | grep -q 'producer' && echo pass || echo 'discovery-decompose.md Type 3 instruction missing producer role — may have regressed to client/server')"

check "C-1: workflow-reference Type 3 rule uses producer not client/server" \
  "$(grep -A5 'When Type 3 applies' rules/protocol-subtask-classifier.md 2>/dev/null | grep -q 'producer' && echo pass || echo 'protocol-subtask-classifier.md Type 3 rule missing producer role — may have regressed to client/server')"

check "C-1: PIPELINE.md Type 3 description uses producer not client" \
  "$(grep 'Vertical re-sliced' docs/PIPELINE.md 2>/dev/null | grep -q 'producer' && echo pass || echo 'PIPELINE.md Type 3 row missing producer role — may have regressed to client/server')"

check "C-1: pd-decompose Execution Strategy template uses producer not client" \
  "$(grep 'Execution Strategy.*states\|states.*ordering' workflows/discovery-decompose.md 2>/dev/null | grep -q 'producer' && echo pass || echo 'discovery-decompose.md Execution Strategy template uses client/server — regression')"

# ── Group 12: C-2 regression — ID scheme is defined ──────────────────

check "C-2: pd-decompose Type 3 defines base ID assignment rule" \
  "$(grep -q 'base.*min\|min.*AA.*BB' workflows/discovery-decompose.md 2>/dev/null && echo pass || echo 'discovery-decompose.md missing Type 3 base ID assignment rule')"

check "C-2: pd-decompose Type 3 has collision-safety rule" \
  "$(grep -qi 'collision' workflows/discovery-decompose.md 2>/dev/null && echo pass || echo 'discovery-decompose.md missing collision-safety rule for Type 3 IDs')"

check "C-2: workflow-reference Type 3 rule has collision-safety" \
  "$(grep -qi 'collid' rules/protocol-subtask-classifier.md 2>/dev/null && echo pass || echo 'protocol-subtask-classifier.md missing collision-safety rule for Type 3 IDs')"

check "C-2: pd-decompose collision rule specifies shift quantum 'upward by 1'" \
  "$(grep -q 'upward by 1' workflows/discovery-decompose.md 2>/dev/null && echo pass || echo 'discovery-decompose.md collision rule missing required shift quantum (upward by 1)')"

check "C-2: workflow-reference collision rule specifies shift quantum 'upward by 1'" \
  "$(grep -q 'upward by 1' rules/protocol-subtask-classifier.md 2>/dev/null && echo pass || echo 'protocol-subtask-classifier.md collision rule missing required shift quantum (upward by 1)')"

check "C-2: pd-decompose collision rule has loop termination ('until...free')" \
  "$(grep -q 'until.*free' workflows/discovery-decompose.md 2>/dev/null && echo pass || echo 'discovery-decompose.md collision rule missing loop termination condition (until...free)')"

check "C-2: workflow-reference collision rule has loop termination ('until...free')" \
  "$(grep -q 'until.*free' rules/protocol-subtask-classifier.md 2>/dev/null && echo pass || echo 'protocol-subtask-classifier.md collision rule missing loop termination condition (until...free)')"

check "C-2: neither collision-rule source uses wrong-direction shift ('downward')" \
  "$(grep -l 'downward' workflows/discovery-decompose.md rules/protocol-subtask-classifier.md 2>/dev/null | grep -q '.' && echo 'collision rule contains wrong-direction shift (downward) — behavioral regression' || echo pass)"

# ── Group 13: C-3 regression — tripwire uses structure not ID pattern ─

check "C-3: pae-implement tripwire checks plan.md or state.md structure (not ID pattern)" \
  "$(grep -A20 'Depth-2 cap constraint' workflows/atomic-execution-implement.md 2>/dev/null | grep -q 'plan\.md\|state\.md\|children:' && echo pass || echo 'atomic-execution-implement.md depth-2 check must use plan.md/state.md structure, not ID regex')"

check "C-3: pae-implement tripwire does not rely on letter-suffix ID pattern" \
  "$(grep -A10 'Depth-2 cap constraint' workflows/atomic-execution-implement.md 2>/dev/null | grep -qF 'T-\d+[a-z]' && echo 'depth-2 check still uses raw regex ID pattern — regression' || echo pass)"

# ── Group 14: M-1 regression — cross-cutting work rule present ────────

check "M-1: pd-decompose Type 3 has cross-cutting work rule" \
  "$(grep -qi 'cross-cutting\|shared.*all capabilities\|all capabilities.*shared' workflows/discovery-decompose.md 2>/dev/null && echo pass || echo 'discovery-decompose.md missing cross-cutting work rule for Type 3')"

check "M-1: workflow-reference Type 3 rule has cross-cutting work rule" \
  "$(grep -qi 'cross-cutting\|shared.*all capabilities\|all capabilities.*shared' rules/protocol-subtask-classifier.md 2>/dev/null && echo pass || echo 'protocol-subtask-classifier.md missing cross-cutting work rule for Type 3')"

# ── Group 15: M-2 regression — compress-state points to contract-state-files ──

check "M-2: compress-state references workflow-reference for Protected Sections" \
  "$(grep -q 'contract-state-files.*Protected Sections\|contract-state-files → ## Protected' workflows/compress-state.md 2>/dev/null && echo pass || echo 'compress-state.md does not reference contract-state-files for Protected Sections Contract')"

check "M-2: compress-state does not reference workflow-globals for Protected Sections" \
  "$(grep -q 'contract-phases.*Protected Sections' workflows/compress-state.md 2>/dev/null && echo 'compress-state.md still references contract-phases for Protected Sections — regression' || echo pass)"

# ── Group 16: M-3 — Type 3 limitation documented ─────────────────────

check "M-3: PIPELINE.md documents Type 3 no-integration-validation limitation" \
  "$(grep -qi 'Known Limitations\|no.*whole-group\|no automatic.*integration' docs/PIPELINE.md 2>/dev/null && echo pass || echo 'PIPELINE.md missing Type 3 integration-validation limitation documentation')"

# ── Group 17: TDD step wiring ────────────────────────────────────────

check "TDD: rules/tdd.md exists" \
  "$([ -f rules/contract-tdd.md ] && echo pass || echo 'rules/contract-tdd.md not found')"

rule_loads_always() {
  python3 -I - "$1" <<'PYRULELOAD'
import json
from pathlib import Path
import sys

try:
    text = Path(sys.argv[1]).read_bytes().decode("utf-8")
    lines = text.replace("\r\n", "\n").split("\n")
    if lines[0] != "---":
        sys.exit(1)
    end = lines.index("---", 1)
    loads = [line for line in lines[1:end] if line.startswith("load:")]
    if len(loads) != 1 or not loads[0].startswith("load: ") or "\t" in loads[0]:
        sys.exit(1)
    raw = loads[0].removeprefix("load: ").rstrip(" ")
    value = json.loads(raw) if raw.startswith('"') else raw
except (OSError, ValueError):
    sys.exit(1)
sys.exit(0 if value == "always" else 1)
PYRULELOAD
}

check "TDD: rules/tdd.md is always_on" \
  "$(rule_loads_always rules/contract-tdd.md && echo pass || echo 'rules/contract-tdd.md must declare load: always in its front matter')"

check "TDD: workflows/pae-tests.md exists" \
  "$([ -f workflows/atomic-execution-tests.md ] && echo pass || echo 'workflows/atomic-execution-tests.md not found')"

check "TDD: phase-atomic-execution calls pae-tests" \
  "$(grep -q 'atomic-execution-tests' workflows/atomic-execution.md 2>/dev/null && echo pass || echo 'atomic-execution.md does not invoke /atomic-execution-tests')"

check "TDD: pae-tests runs before pae-implement in orchestrator" \
  "$(awk '/Run child workflows in order/,/atomic-execution-finalize/' workflows/atomic-execution.md 2>/dev/null | grep -n 'atomic-execution-tests\|atomic-execution-implement' | head -2 | head -1 | grep -q 'atomic-execution-tests' && echo pass || echo 'atomic-execution.md lists atomic-execution-implement before atomic-execution-tests — TDD order regression')"

check "TDD: atomic-tests field defined in workflow-globals" \
  "$(grep -q 'atomic-tests:' rules/contract-phases.md 2>/dev/null && echo pass || echo 'contract-phases.md missing atomic-tests: field definition')"

check "TDD: atomic-tests field defined in workflow-reference" \
  "$(grep -q 'atomic-tests:' rules/contract-state-progress.md 2>/dev/null && echo pass || echo 'contract-state-files.md missing atomic-tests: field in Subtask Progress format')"

for tstatus in red green n-a; do
  check "TDD: atomic-tests status '$tstatus' in workflow-globals" \
    "$(grep -q "\`$tstatus\`" rules/contract-phases.md 2>/dev/null && echo pass || echo "contract-phases.md missing atomic-tests status: $tstatus")"
done

check "TDD: backward compatibility for missing atomic-tests documented" \
  "$(grep -qi 'pre-TDD' rules/contract-phases.md 2>/dev/null && echo pass || echo 'contract-phases.md missing pre-TDD backward-compatibility rule for absent atomic-tests field')"

check "TDD: pae-implement guards on RED before implementing" \
  "$(grep -q 'atomic-tests:' workflows/atomic-execution-implement.md 2>/dev/null && echo pass || echo 'atomic-execution-implement.md missing TDD gate on atomic-tests')"

# The word "weaken" appears in the permitted-amendment prose too, so a bare mention survived
# even when the prohibition itself was inverted. Match the prohibition, not the topic.
check "TDD: pae-implement forbids weakening the RED set" \
  "$(grep -qE 'RED test set may not be weakened|may not be weakened' workflows/atomic-execution-implement.md 2>/dev/null && grep -qE 'Do not delete, rename, comment out, or mark' workflows/atomic-execution-implement.md 2>/dev/null && echo pass || echo 'atomic-execution-implement.md no longer states that the RED test set may not be weakened, or lost the concrete list of forbidden edits — the frozen-contract rule is then unenforceable')"

check "TDD: tdd rule and pae-implement agree that weakening needs a recorded amendment" \
  "$(grep -q 'tdd: test amended' rules/contract-tdd-green.md 2>/dev/null && grep -q 'tdd: test amended' workflows/atomic-execution-implement.md 2>/dev/null && echo pass || echo 'the tdd: test amended record is missing from rules/contract-tdd-green.md or workflows/atomic-execution-implement.md — an amendment could then be made with no audit line for /atomic-validation-check to find')"

# pae-finalize mentions atomic-tests in its Pre-check as well, so a bare mention passed even
# with the preservation instruction deleted. Match the instruction: preserve, never downgrade.
check "TDD: pae-finalize preserves atomic-tests" \
  "$(grep -qE 'Preserve .atomic-tests:. as set by' workflows/atomic-execution-finalize.md 2>/dev/null && grep -qiE 'never remove or downgrade it' workflows/atomic-execution-finalize.md 2>/dev/null && echo pass || echo 'atomic-execution-finalize.md step 1 no longer instructs preserving atomic-tests without removing or downgrading it — the TDD audit trail can be dropped at finalization')"

check "TDD: pav-check audits the test set" \
  "$(grep -q 'atomic-tests' workflows/atomic-validation-check.md 2>/dev/null && echo pass || echo 'atomic-validation-check.md missing TDD check')"

check "TDD: test-level gate defined in tdd rule" \
  "$(grep -q 'smoke' rules/contract-tdd-tests.md 2>/dev/null && grep -q 'contract' rules/contract-tdd-tests.md 2>/dev/null && echo pass || echo 'rules/contract-tdd-tests.md missing test-level gate levels (unit/integration/contract/smoke/none)')"

# The word "justification" survives in the rejected-reasons prose, so requiring the record must
# be matched as a mandate plus the literal notes: line /pae-tests writes and /pav-check audits.
check "TDD: 'none' level requires justification" \
  "$(grep -qE 'Justification record \(mandatory when .none.\)' rules/contract-tdd-tests.md 2>/dev/null && grep -qE '^tdd: none —' rules/contract-tdd-tests.md 2>/dev/null && echo pass || echo 'rules/contract-tdd-tests.md no longer mandates the tdd: none — <...> justification record, so an n-a subtask can be closed with no reason for /atomic-validation-check to audit')"

check "TDD: the none-justification line has a writer and an auditor" \
  "$(grep -q 'tdd: none —' workflows/atomic-execution-tests.md 2>/dev/null && grep -qE 'n-a. → verify the justification|unjustified' workflows/atomic-validation-check.md 2>/dev/null && echo pass || echo 'the tdd: none justification line is written by no workflow or audited by none — /atomic-execution-tests must write it and /atomic-validation-check must check it')"

check "TDD: pae-tests enforces observed RED (not assumed)" \
  "$(grep -qi 'expected reason' workflows/atomic-execution-tests.md 2>/dev/null && echo pass || echo 'atomic-execution-tests.md missing expected-reason RED verification')"

check "TDD: pae-tests requires test: command from runbook" \
  "$(grep -q 'runbook' workflows/atomic-execution-tests.md 2>/dev/null && echo pass || echo 'atomic-execution-tests.md missing runbook test: command requirement')"

check "TDD: ## Test Plan has writer (pd-decompose)" \
  "$(grep -q '## Test Plan' workflows/discovery-decompose.md 2>/dev/null && echo pass || echo 'discovery-decompose.md missing ## Test Plan section in description.md template')"

check "TDD: ## Test Plan verified by pd-finalize" \
  "$(grep -q '## Test Plan' workflows/discovery-finalize.md 2>/dev/null && echo pass || echo 'discovery-finalize.md missing ## Test Plan verification')"

check "TDD: pd-finalize checks six sections not five" \
  "$(grep -q 'all six sections' workflows/discovery-finalize.md 2>/dev/null && echo pass || echo 'discovery-finalize.md still verifies five sections — ## Test Plan not enforced')"

check "TDD: subtask-description template has ## Test Plan" \
  "$(grep -q '## Test Plan' templates/subtask-description.md 2>/dev/null && echo pass || echo 'templates/subtask-description.md missing ## Test Plan section')"

check "TDD: quick-flow mandates inline TDD step" \
  "$(grep -q '## TDD (quick)' rules/contract-quick-execution.md 2>/dev/null && echo pass || echo 'contract-quick-flow.md missing inline TDD step / ## TDD (quick) section')"

check "TDD: compress-state protects the tdd audit trail" \
  "$(grep -q 'atomic-tests\|tdd:' workflows/compress-state.md 2>/dev/null && echo pass || echo 'compress-state.md does not protect atomic-tests / tdd: notes lines')"

check "TDD: workflow-globals has Test-first execution principle" \
  "$(grep -qi 'Test-first execution' rules/contract-execution-control.md 2>/dev/null && echo pass || echo 'contract-phases.md missing Test-first execution global principle')"

check "TDD: testing-standards links to the executing workflow" \
  "$(grep -q 'atomic-execution-tests' principles/testing-standards.md 2>/dev/null && echo pass || echo 'principles/testing-standards.md TDD sequence not linked to /atomic-execution-tests executor')"

check "TDD: PIPELINE.md documents the three-step atomic cycle" \
  "$(grep -q 'atomic-execution-tests' docs/PIPELINE.md 2>/dev/null && echo pass || echo 'PIPELINE.md missing atomic-execution-tests in atomic cycle / child workflow table')"

deployment_rule_evidence() (
  local fixture
  fixture="$(mktemp -d "${TMPDIR:-/tmp}/deployment-rules.XXXXXX")" || return 1
  trap 'rm -rf -- "$fixture"' EXIT
  export HOME="$fixture/home" XDG_CONFIG_HOME="$fixture/config" XDG_STATE_HOME="$fixture/state"
  python3 -I - "$REPO_ROOT" "$fixture" <<'PYDEPLOYMENTRULES'
import os
from pathlib import Path
import re
import subprocess
import sys

checkout, fixture = map(Path, sys.argv[1:])
home = Path(os.environ["HOME"])
config = Path(os.environ["XDG_CONFIG_HOME"])
registered = fixture / "registered project"
new_project = fixture / "new project"


def relative_path(value):
    segments = value.split("/")
    if any(part in (".", "..") or not re.fullmatch(r"[A-Za-z0-9._-]+", part) for part in segments):
        raise SystemExit(f"Invalid adapter fixture path: {value}")
    return Path(value)


def global_path(value):
    if not value.startswith("$HOME/"):
        raise SystemExit(f"Invalid global adapter fixture path: {value}")
    return home / relative_path(value.removeprefix("$HOME/"))


adapters = {}
for directory in sorted((checkout / "harness").iterdir()):
    name = directory.name
    declaration = directory / "deploy.env"
    if (directory.is_symlink() or not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", name)
            or not declaration.is_file()):
        continue
    if declaration.is_symlink():
        raise SystemExit(f"Expected a regular adapter declaration: {declaration}")
    values = dict(line.split("=", 1) for line in declaration.read_text(encoding="utf-8").splitlines()
                  if line and not line.startswith("#"))
    project_path = values.get("project_skills_link_dir")
    adapters[name] = (global_path(values["skills_dir"]), global_path(values["always_on_path"]),
                      relative_path(project_path) if project_path is not None else None)

link_adapters = [(skills, links) for skills, _, links in adapters.values() if links is not None]
if not link_adapters:
    raise SystemExit("No adapter declares a project skill link directory")

for _, links in link_adapters:
    (registered / links).mkdir(parents=True, exist_ok=True)
new_project.mkdir()
registry = config / "orchestrail/projects"
registry.parent.mkdir(parents=True)
registry.write_text(f"{registered}\n", encoding="utf-8")


def run_engine(command, *options):
    result = subprocess.run(
        [sys.executable, "-I", str(checkout / "scripts/deploy-skills.py"),
         command, "--from", str(checkout), *options],
        cwd=fixture, capture_output=True, text=True, timeout=20,
    )
    if result.returncode:
        raise SystemExit(result.stderr or result.stdout)


home.mkdir(exist_ok=True)
installation = subprocess.run(
    ["bash", str(checkout / "scripts/install.sh"), "--from", str(checkout),
     *(arg for name in adapters for arg in ("--harness", name))],
    cwd=fixture, capture_output=True, text=True, timeout=60,
)
if installation.returncode:
    raise SystemExit(installation.stderr or installation.stdout)
run_engine("project-pass")
rules = {f"rule-{path.stem}": path for path in (checkout / "rules").iterdir()
         if path.suffix == ".md" and path.is_file()}
if not rules:
    raise SystemExit("The deployment fixture has no rule sources")
for name, (skills, always_on, _) in adapters.items():
    if not always_on.is_file():
        raise SystemExit(f"{name} did not produce its declared always-on file: {always_on}")
    for skill, rule in sorted(rules.items()):
        target = skills / skill / "SKILL.md"
        if not target.is_file() or target.read_bytes() != rule.read_bytes():
            raise SystemExit(f"{name} did not deploy {rule.name} as {target}")

run_engine("link-project", "--project", str(new_project))
for outcome, project in (("refresh", registered), ("setup", new_project)):
    for skills, links in link_adapters:
        for skill in rules:
            target = project / links / skill
            if not target.is_symlink() or target.resolve() != skills / skill:
                raise SystemExit(f"Missing {outcome} link for {skill}: {target}")

for name in adapters:
    print(f"adapter:{name}")
for skill in sorted(rules):
    print(f"installed:{skill}")
    print(f"refresh:{skill}")
    print(f"setup:{skill}")
PYDEPLOYMENTRULES
)

RULE_SKILL_EVIDENCE="$(deployment_rule_evidence)" || RULE_SKILL_EVIDENCE=""

check "TDD: scripts/sync.sh deploys tdd.md to projects" \
  "$(grep -qF 'bash "$ROOT/scripts/install.sh" --from "$ROOT"' scripts/sync.sh && grep -qxF 'installed:rule-contract-tdd' <<< "$RULE_SKILL_EVIDENCE" && echo pass || echo 'sync must deploy rules/contract-tdd.md as a global rule skill via the deployment engine')"

check "TDD: scripts/setup-new-project.sh deploys tdd.md" \
  "$(grep -qF 'link-project --from "$WORKFLOWS_SRC" --project "$PROJECT_DIR"' scripts/setup-new-project.sh && grep -qxF 'setup:rule-contract-tdd' <<< "$RULE_SKILL_EVIDENCE" && echo pass || echo 'setup must link the deployed rules/contract-tdd.md rule skill through the declared adapters')"

check "TDD: pv-create-fixes requires Test Plan for fix-tasks" \
  "$(grep -q '## Test Plan' workflows/validation-create-fixes.md 2>/dev/null && echo pass || echo 'validation-create-fixes.md missing Test Plan requirement for fix-tasks')"

# ── Group 18: Orchestration + git flow ───────────────────────────────

for f in rules/contract-git-flow.md rules/contract-orchestration.md workflows/spec-run.md \
         workflows/restack.md workflows/validation-classify-fixes.md; do
  check "ORCH: $f exists" \
    "$([ -f "$f" ] && echo pass || echo "$f not found")"
done

for f in rules/contract-git-flow.md rules/contract-orchestration.md; do
  check "ORCH: $f is always_on" \
    "$(rule_loads_always "$f" && echo pass || echo "$f must declare load: always in its front matter")"
done

# base_commit is the single input that makes restack strategy-agnostic.
# Assert it is in the canonical leaf-block FORMAT, not merely mentioned in prose.
for f in rules/contract-phases.md rules/contract-state-files.md; do
  check "ORCH: base_commit in canonical leaf block ($(basename $f))" \
    "$(grep -qE '^  base_commit:' "$f" 2>/dev/null && echo pass || echo "$f leaf-block format is missing the base_commit: line — restack cannot survive a squash merge without it")"
done

check "ORCH: git-flow records base_commit and forbids recomputing it" \
  "$(grep -qE '^base_commit:' rules/contract-git-publication.md 2>/dev/null && grep -qi 'never\*\* recomputed\|never recomputed' rules/contract-git-publication.md 2>/dev/null && echo pass || echo 'contract-git-flow.md must both record base_commit in the state block and state it is never recomputed')"

for f in workflows/spec-run.md workflows/restack.md; do
  check "ORCH: $(basename $f) consumes base_commit" \
    "$(grep -q 'base_commit' "$f" 2>/dev/null && echo pass || echo "$f does not use base_commit")"
done

check "ORCH: restack guard stops when base_commit is missing" \
  "$(grep -A3 'missing .base_commit:' workflows/restack.md 2>/dev/null | grep -qi 'stop' && echo pass || echo 'restack.md must stop when a subtask has no recorded base_commit')"

check "ORCH: compress-state protects the git audit trail" \
  "$(grep -q 'base_commit' workflows/compress-state.md 2>/dev/null && echo pass || echo 'compress-state.md does not protect base_commit / git fields')"

check "ORCH: restack uses rebase --onto (strategy-agnostic primitive)" \
  "$(grep -q 'rebase --onto' workflows/restack.md 2>/dev/null && echo pass || echo 'restack.md missing git rebase --onto primitive')"

# "conflict" appears in the explanation prose too. The contract is that the run STOPS and does
# not resolve the conflict itself — a policy flipped to auto-resolution kept the word.
RESTACK_FLAT="$(tr '\n' ' ' < workflows/restack.md 2>/dev/null | tr -s ' ' || true)"
check "ORCH: restack halts on conflict instead of auto-resolving" \
  "$(printf '%s' "$RESTACK_FLAT" | grep -qE 'On conflict\*\* → \*\*stop immediately\*\*' && printf '%s' "$RESTACK_FLAT" | grep -q 'Do not attempt automatic resolution' && echo pass || echo 'restack.md step 2 no longer stops immediately on a rebase conflict and refuses automatic resolution — a content decision would be made mechanically')"

# Safety rails
check "ORCH: git add -A forbidden in git-flow" \
  "$(grep -iE 'git add -A' rules/contract-git-flow.md 2>/dev/null | grep -qi 'forbidden' && echo pass || echo 'contract-git-flow.md must state git add -A is FORBIDDEN — only intentional, authorized paths may be staged')"

check "ORCH: spec-run repeats the blanket-add prohibition" \
  "$(grep -qi 'never .git add -A.\|never \`git add -A\`' workflows/spec-run.md 2>/dev/null && echo pass || echo 'spec-run.md must state explicit paths only, never git add -A')"

check "ORCH: force-push restricted to --force-with-lease" \
  "$(grep -q 'force-with-lease' rules/contract-git-flow.md 2>/dev/null && echo pass || echo 'contract-git-flow.md missing --force-with-lease restriction')"

check "ORCH: spec-run never merges pull requests" \
  "$(grep -qi 'never merges' workflows/spec-run.md 2>/dev/null && echo pass || echo 'spec-run.md must state it never merges a pull request')"

check "ORCH: git-flow forbids pushing to the base branch" \
  "$(grep -qi 'Forbidden, always' rules/contract-git-flow.md 2>/dev/null && echo pass || echo 'contract-git-flow.md missing absolute prohibitions table')"

check "ORCH: preflight accepts repository-owned tracked knowledge" \
  "$(grep -qF 'Tracked knowledge and state are accepted' rules/contract-git-branches.md 2>/dev/null && grep -qF 'Keep untracked consumer state excluded' rules/contract-git-branches.md 2>/dev/null && echo pass || echo 'contract-git-flow.md must accept tracked knowledge while keeping untracked consumer state local by default')"

# Commit attribution policy
check "ORCH: commits carry no AI authorship attribution" \
  "$(grep -q 'No authorship attribution' rules/contract-git-commits.md 2>/dev/null && echo pass || echo 'contract-git-flow.md missing the no-attribution commit rule')"

check "ORCH: no-attribution rule overrides harness defaults" \
  "$(grep -qi 'overrides any tool default' rules/contract-git-commits.md 2>/dev/null && echo pass || echo 'contract-git-flow.md must state the no-attribution rule overrides harness defaults that append a trailer')"

managed_instruction_sources=(
  'global-claude.md:harness/claude/always-on.md'
  'codex-global-AGENTS.md:harness/codex/always-on.md'
  'AGENTS.md:templates/AGENTS.md'
)
for entry in "${managed_instruction_sources[@]}"; do
  f=${entry%%:*}
  instruction_source=${entry#*:}
  check "ORCH: no-attribution rule present in $(basename $f)" \
    "$(grep -q 'Co-Authored-By' "$instruction_source" 2>/dev/null && grep -qi 'overrides any tool default' "$instruction_source" 2>/dev/null && echo pass || echo "$instruction_source missing the no-attribution commit rule — harness defaults would append an attribution trailer")"
done

# Repeated actions name their items, so that each command shows everything it changes.
explicit_items_required() {
  local flat
  grep -qxF '## Shell Commands (always-on)' "$1" 2>/dev/null || return 1
  flat="$(tr '\n' ' ' < "$1" | tr -s ' ')"
  printf '%s' "$flat" | grep -qF 'Never repeat a command with a loop, `xargs` or `find -exec`' || return 1
  printf '%s' "$flat" | grep -qF 'Name every item explicitly in one command'
}

check "ORCH: global instructions name every item instead of looping" \
  "$(explicit_items_required harness/claude/always-on.md && explicit_items_required harness/codex/always-on.md && echo pass || echo 'harness/<name>/always-on.md → ## Shell Commands must forbid loops, xargs and find -exec and require every item to be named explicitly')"

check "ORCH: Co-Authored-By named as forbidden" \
  "$(grep -q 'Co-Authored-By' rules/contract-git-commits.md 2>/dev/null && echo pass || echo 'contract-git-flow.md must name Co-Authored-By trailers as forbidden')"

# Role separation (A-prime): implementer and validator are distinct agents
check "ORCH: orchestration defines the four roles" \
  "$(grep -q 'Implementer' rules/contract-orchestration-roles.md 2>/dev/null && grep -q 'Validator' rules/contract-orchestration-roles.md 2>/dev/null && grep -q 'Arbiter' rules/contract-orchestration-roles.md 2>/dev/null && echo pass || echo 'contract-orchestration.md missing role definitions')"

check "ORCH: validator is a separate agent from the implementer" \
  "$(grep -q 'separate agent' rules/contract-orchestration-roles.md 2>/dev/null && echo pass || echo 'contract-orchestration.md must require a separate Validator agent — A-prime collapsed into A')"

check "ORCH: spec-run spawns a separate validator" \
  "$(grep -qi 'Spawn a \*\*separate\*\* sub-agent' workflows/spec-run.md 2>/dev/null && echo pass || echo 'spec-run.md does not spawn a separate Validator agent')"

check "ORCH: arbiter answers require a citation" \
  "$(grep -qi 'without a citation is not an answer' rules/contract-orchestration-roles.md 2>/dev/null && echo pass || echo 'contract-orchestration.md missing the arbiter citation rule')"

check "ORCH: sub-agents do not write shared files" \
  "$(grep -qi 'Shared-file discipline' rules/contract-orchestration-state.md 2>/dev/null && echo pass || echo 'contract-orchestration.md missing shared-file discipline section')"

# Sequential-only guarantee
check "ORCH: execution is declared strictly sequential" \
  "$(grep -qi 'strictly sequential' rules/contract-orchestration.md 2>/dev/null && echo pass || echo 'contract-orchestration.md must declare execution strictly sequential — Subtask Progress has no locking')"

check "ORCH: workflow-globals registers orchestrated mode" \
  "$(grep -q 'spec-run' rules/contract-phases.md 2>/dev/null && echo pass || echo 'contract-phases.md does not register /spec-run')"

# Class A/B escalation and the Discovery batch gate
SPECRUN_FLAT_GATE="$(tr '\n' ' ' < workflows/spec-run.md 2>/dev/null | tr -s ' ' || true)"

check "ORCH: class A/B escalation protocol defined" \
  "$(grep -q 'Class A' rules/protocol-orchestration-escalation.md 2>/dev/null && grep -q 'Class B' rules/protocol-orchestration-escalation.md 2>/dev/null && echo pass || echo 'contract-orchestration.md missing class A/B escalation protocol')"

check "ORCH: pd-analyze collects class-B into the batch" \
  "$(grep -q 'Open Questions (batch)' workflows/discovery-analyze.md 2>/dev/null && echo pass || echo 'discovery-analyze.md does not collect class-B ambiguities into ## Open Questions (batch)')"

check "ORCH: batch gate runs before the first branch" \
  "$(grep -qi 'before any branch is created' workflows/spec-run.md 2>/dev/null && echo pass || echo 'spec-run.md must gate the batch before creating the first branch')"

# Saying WHEN the gate runs is not the gate. The one planned human stop is the run actually
# stopping and waiting — a version that presented the questions and then answered them itself
# kept the timing sentence intact.
check "ORCH: the batch gate actually stops and waits for the human" \
  "$(printf '%s' "$SPECRUN_FLAT_GATE" | grep -q 'Then \*\*stop and wait\*\*' && echo pass || echo 'spec-run.md batch gate no longer stops and waits — class-B questions are reserved for the human by contract-orchestration and no agent, arbiter included, may answer them')"

check "ORCH: spec-run never resolves a class-B ambiguity itself" \
  "$(grep -q 'Never resolves a class-B ambiguity on the human.s behalf' workflows/spec-run.md 2>/dev/null && echo pass || echo 'spec-run.md dropped the never-resolves-class-B rail from ## What this workflow never does')"

check "ORCH: Open Questions (batch) marker registered" \
  "$(grep -q 'Open Questions (batch)' rules/contract-state-files.md 2>/dev/null && echo pass || echo 'contract-state-files.md missing ## Open Questions (batch) marker')"

# Stack model
check "ORCH: subtask branches stack on the previous subtask" \
  "$(grep -qi 'tip of branch N-1\|tip of subtask N-1' rules/contract-git-branches.md 2>/dev/null && echo pass || echo 'contract-git-flow.md must define branches as cut from the previous subtask tip')"

check "ORCH: stack merge dependency is stated, not hidden" \
  "$(grep -qi 'cannot be merged into' rules/contract-git-branches.md 2>/dev/null && echo pass || echo 'contract-git-flow.md must state plainly that a PR cannot be merged without its predecessors')"

# "draft" also appears in the recorded-state example (pr: #142 draft), so the bare word survived
# a policy flipped to "ready on creation". Match the policy line itself.
check "ORCH: PRs are draft during the run" \
  "$(tr '\n' ' ' < rules/contract-git-publication.md 2>/dev/null | tr -s ' ' | grep -qE 'State during the run\*\* = draft' && echo pass || echo 'contract-git-flow.md no longer states that a PR is a draft for the duration of the run — the stack could shift under the run while later subtasks are still being built')"

check "ORCH: PRs are promoted to ready after validation" \
  "$(grep -qi 'ready for review' rules/contract-git-publication.md 2>/dev/null && echo pass || echo 'contract-git-flow.md missing ready-for-review promotion step')"

check "ORCH: RED gets its own commit" \
  "$(grep -qE '^\| .test: ' rules/contract-git-commits.md 2>/dev/null && echo pass || echo 'contract-git-flow.md missing the separate RED commit row — the evidence tests came first')"

# Task numbers are optional in Git metadata. Internal paths remain private.
check "ORCH: Git metadata keeps internal paths private" \
  "$(grep -Fq 'Exclude the following from product content and Git metadata' rules/contract-git-commits.md && grep -Fq 'any path under' rules/contract-git-commits.md && echo pass || echo 'Keep internal paths out of Git metadata')"

check "ORCH: product content remains independent of planning records" \
  "$(grep -qi 'dangling reference\|file that does not exist in the repository' rules/contract-git-commits.md 2>/dev/null && echo pass || echo 'contract-git-flow.md must explain why product content cannot depend on internal planning references')"

check "ORCH: commit scopes allow task numbers" \
  "$(grep -Fq 'Commit scopes may include task, subtask or spec numbers' rules/contract-git-commits.md && echo pass || echo 'Allow task numbers as commit scopes')"

check "ORCH: branch names allow task numbers" \
  "$(grep -Fq 'Task, subtask and spec numbers are optional' rules/contract-git-branches.md && echo pass || echo 'Branch numbers must be optional')"

check "ORCH: numbered and unnumbered branch examples coexist" \
  "$(grep -Fq 'fix/T-04b-token-expiry' rules/contract-git-branches.md && grep -Fq 'feat/token-cache' rules/contract-git-branches.md && echo pass || echo 'Document both branch formats')"

# Detect stale prohibitions where branch names are selected.

for f in rules/contract-git-flow.md workflows/spec-run.md workflows/validation-create-fixes.md; do

  check "ORCH: no obsolete branch number ban in $(basename $f)" \
    "$(grep -qiE 'never from its identifier|feature-based, no identifiers|never encodes the subtask identifier|never writes a pipeline identifier' "$f" && echo "$f forbids task numbers in branch names" || echo pass)"
done

check "ORCH: PR stack line names predecessors by branch" \
  "$(grep -Fiq 'Name predecessors by branch' rules/contract-git-publication.md && echo pass || echo 'Name stack predecessors by branch')"

check "ORCH: code-quality forbids pipeline references in code" \
  "$(grep -qi 'AI-pipeline artifacts in code' principles/code-quality.md 2>/dev/null && echo pass || echo 'code-quality.md must forbid T-XX / ADR / .ai references in code and comments')"

for entry in "${managed_instruction_sources[@]}"; do
  f=${entry%%:*}
  instruction_source=${entry#*:}
  check "ORCH: optional Git numbers and product boundaries in $(basename $f)" \
    "$(grep -Fq 'Task, subtask and spec numbers are optional in branch names, commit scopes' "$instruction_source" && grep -Fq 'subjects and bodies, and pull request titles and descriptions' "$instruction_source" && grep -Fq 'No internal planning identifiers** in product code' "$instruction_source" && echo pass || echo "$instruction_source must separate Git numbers from product content")"
done

check "ORCH: report warns hashes are pre-merge" \
  "$(grep -qi 'pre-merge' workflows/spec-run.md 2>/dev/null && echo pass || echo 'spec-run.md report must state commit hashes are pre-merge')"

# Fix classification
check "ORCH: fix classification reuses the quick-flow gate" \
  "$(grep -qi 'quick-flow' workflows/validation-classify-fixes.md 2>/dev/null && echo pass || echo 'validation-classify-fixes.md must reuse the quick-flow gate rather than a new rule')"

check "ORCH: pv-create-fixes calls the classifier" \
  "$(grep -q 'validation-classify-fixes' workflows/validation-create-fixes.md 2>/dev/null && echo pass || echo 'validation-create-fixes.md does not call /validation-classify-fixes')"

check "ORCH: Fix Classification subsection permitted in workflow-globals" \
  "$(grep -q 'Fix Classification' rules/contract-state-fixes.md 2>/dev/null && echo pass || echo 'contract-phases.md ## Fix-Tasks format does not permit the ### Fix Classification subsection')"

# Optional model columns
# Bulk selection persists explicit provider decisions through the compatible updater;
# single recommendations remain chat-only. Legacy Model reading stays canonical.
PDSM_FLAT="$(tr '\n' ' ' < workflows/discovery-select-model.md 2>/dev/null | tr -s ' ' || true)"
check "ORCH: pd-select-model persists explicit optional model columns in bulk mode" \
  "$(printf '%s' "$PDSM_FLAT" | grep -qF 'Bulk mode writes only explicit' && printf '%s' "$PDSM_FLAT" | grep -qF 'Model (Claude)' && printf '%s' "$PDSM_FLAT" | grep -qF 'Model (Codex)' && printf '%s' "$PDSM_FLAT" | grep -qF -- '--update-plan PLAN --updates UPDATES.json' && echo pass || echo 'bulk selection must persist explicit provider-column decisions through the compatible plan updater')"

check "ORCH: pd-select-model keeps single recommendations chat-only" \
  "$(printf '%s' "$PDSM_FLAT" | grep -qF 'Single mode stays chat-only for recommendations.' && echo pass || echo 'single recommendations must not overwrite persisted bulk model decisions')"

check "ORCH: pd-select-model no longer claims it writes no files" \
  "$(grep -q 'writes \*\*no files at all\*\*' workflows/discovery-select-model.md 2>/dev/null && echo 'discovery-select-model.md still claims it writes no files — contradicts the Model column' || echo pass)"

# Deployment
for f in scripts/sync.sh scripts/setup-new-project.sh; do
  check "ORCH: $f deploys git-flow.md and orchestration.md" \
    "$(grep -qE '(install[.]sh"|link-project) --from ' "$f" && grep -qxF 'installed:rule-contract-git-flow' <<< "$RULE_SKILL_EVIDENCE" && grep -qxF 'installed:rule-contract-orchestration' <<< "$RULE_SKILL_EVIDENCE" && grep -qxF 'setup:rule-contract-git-flow' <<< "$RULE_SKILL_EVIDENCE" && grep -qxF 'setup:rule-contract-orchestration' <<< "$RULE_SKILL_EVIDENCE" && echo pass || echo "$f must use the deployment engine to make rules/contract-git-flow.md and rules/contract-orchestration.md available")"
done

check "ORCH: setup-new-project seeds .ai/ into .gitignore" \
  "$(grep -q '"\.ai/"' scripts/setup-new-project.sh 2>/dev/null && echo pass || echo 'scripts/setup-new-project.sh does not add .ai/ to GITIGNORE_ENTRIES — new consumers must keep local state ignored by default')"

# Exercise the real per-project policy block without deploying global skills.
test_sync_preserves_repository_knowledge_policy() (
  local fixture project_dir tracked untracked policy output
  fixture="$(mktemp -d "${TMPDIR:-/tmp}/knowledge-policy.XXXXXX")" || return 1
  trap 'rm -rf "$fixture"' EXIT
  export HOME="$fixture/home" XDG_CONFIG_HOME="$fixture/config" XDG_STATE_HOME="$fixture/state"
  tracked="$fixture/tracked"
  untracked="$fixture/untracked"
  mkdir -p "$HOME" "$XDG_CONFIG_HOME/orchestrail" "$fixture/source"/{workflows,rules,principles,harness} || return 1
  for project_dir in "$tracked" "$untracked"; do
    mkdir -p "$project_dir/.ai" || return 1
    git -C "$project_dir" init -q || return 1
    printf '%s\n' 'Knowledge fixture' > "$project_dir/.ai/README.md"
    printf '%s\n' 'local-cache/' > "$project_dir/.gitignore"
  done
  git -C "$tracked" add -- .ai/README.md || return 1
  printf '%s\n' "$tracked" "$untracked" > "$XDG_CONFIG_HOME/orchestrail/projects"
  for _ in first repeat; do
    output="$(python3 -I scripts/deploy-skills.py project-pass --from "$fixture/source")" || return 1
    policy="$(cmp -s "$tracked/.gitignore" <(printf '%s\n' 'local-cache/') && echo pass || echo 'Sync changed ignore policy for tracked knowledge')"
    if [ "$policy" != pass ]; then
      echo "$policy"; return 1
    fi
    if grep -q 'rm -r --cached' <<< "$output"; then
      echo 'Sync tells a tracked knowledge repository to remove its files'; return 1
    fi
    [ "$(grep -cxF '.ai/' "$untracked/.gitignore")" = 1 ] || {
      echo 'Sync must idempotently ignore untracked knowledge'; return 1
    }
  done
)

check "ORCH: sync preserves tracked knowledge and ignores untracked state by default" \
  "$(test_sync_preserves_repository_knowledge_policy && echo pass || echo 'sync must retain repository-owned tracking policy and idempotently ignore untracked consumer state')"

# ── Group 19: Cross-file reference integrity ─────────────────────────
# The reference tables were moved from contract-phases to contract-state-files; ten workflows
# kept citing the old location, so "load X from contract-phases" pointed at nothing.
for section in "Status Translation Table" "Decomposition Rules" "Entry Format" "Update Rules" "Protected Sections"; do
  check "REF: '$section' is not cited as living in workflow-globals" \
    "$(grep -rn 'contract-phases' rules/*.md workflows/*.md principles/*.md docs/USAGE.md 2>/dev/null | grep -q "$section" && echo "a file cites 'contract-phases' for '$section', which lives in contract-state-files — the reference does not resolve" || echo pass)"
done

for section in "## Status Translation Table" "## Decomposition Rules" "## .ai/memory/state.md Entry Format" "## .ai/project_state.md Update Rules" "## Protected Sections Contract" "## Autonomous Decision Protocol" "## Autonomous Subtask Classifier"; do
  case "$section" in
    "## Autonomous Decision Protocol") section_source=rules/protocol-autonomous-decision.md ;;
    "## Decomposition Rules"|"## Autonomous Subtask Classifier") section_source=rules/protocol-subtask-classifier.md ;;
    *) section_source=rules/contract-state-files.md ;;
  esac
  check "REF: workflow-reference actually defines '$section'" \
    "$(grep -qxF 'A reference to rule `<name>` resolves to skill `rule-<name>` on every supported harness.' rules/contract-phases.md 2>/dev/null && grep -qF "$section" "$section_source" 2>/dev/null && echo pass || echo "rules/contract-phases.md lacks the canonical resolution line or $section_source no longer defines '$section'")"
done

check "REF: pae-finalize cites workflow-reference for the translation table" \
  "$(grep -q 'Status Translation Table in contract-state-files' workflows/atomic-execution-finalize.md 2>/dev/null && echo pass || echo 'atomic-execution-finalize.md must cite contract-state-files for the Status Translation Table')"

check "REF: pav-close cites workflow-reference for the translation table" \
  "$(grep -q 'Status Translation Table in contract-state-files' workflows/atomic-validation-close.md 2>/dev/null && echo pass || echo 'atomic-validation-close.md must cite contract-state-files for the Status Translation Table')"

check "REF: rules/phase-discovery does not point at itself for ## Execution Modes" \
  "$(grep -q 'See .protocol-discovery-conduct.md → ## Execution Modes' rules/protocol-discovery-conduct.md 2>/dev/null && echo 'rules/protocol-discovery-conduct.md points at itself for ## Execution Modes — that section lives in the workflow' || echo pass)"

check "REF: pv-create-fixes does not claim the subtask template is deployed into projects" \
  "$(grep -q 'provided by scripts/setup-new-project.sh in the project' workflows/validation-create-fixes.md 2>/dev/null && echo 'validation-create-fixes.md points at a template that no script copies into a project' || echo pass)"

check "REF: phase-atomic-execution description names description.md, not a T-XX plan.md" \
  "$(sed -n '1,5p' workflows/atomic-execution.md | grep -q 'using its plan.md' && echo 'atomic-execution.md frontmatter still names a T-XX plan.md — that file does not exist in this structure' || echo pass)"

# ── Group 20: description.md six-section contract ────────────────────
# Every producer, verifier and reference must list the same six sections. contract-state-files
# lost "## Scope" while /pae-implement stops without it.
for f in rules/contract-state-files.md workflows/discovery-decompose.md templates/subtask-description.md docs/PIPELINE.md; do
  for sec in "## Goal" "## Context" "## Scope" "## Steps" "## Acceptance Criteria" "## Test Plan"; do
    check "DESC: $(basename $f) lists '$sec'" \
      "$(grep -qF "$sec" "$f" 2>/dev/null && echo pass || echo "$f does not list $sec — the six-section description.md contract disagrees between files")"
  done
done

check "DESC: pae-implement stops when ## Scope is missing" \
  "$(grep -q 'missing .## Scope. section' workflows/atomic-execution-implement.md 2>/dev/null && echo pass || echo 'atomic-execution-implement.md must stop when description.md has no ## Scope')"

# ── Group 21: RED digest has a writer ────────────────────────────────
# /pae-implement and /pav-check both read an AC→test-name mapping from notes:. Nothing wrote
# it — the mapping only reached the chat transcript.
check "TDD: pae-tests persists the RED digest to notes:" \
  "$(grep -q 'tdd: red digest' workflows/atomic-execution-tests.md 2>/dev/null && echo pass || echo 'atomic-execution-tests.md does not write the AC→test-name RED digest into notes: — atomic-execution-implement and atomic-validation-check read a line nothing writes')"

check "TDD: pae-tests writes the digest in every mode, not only batch" \
  "$(grep -q 'RED digest is written in every mode' workflows/atomic-execution-tests.md 2>/dev/null && echo pass || echo 'atomic-execution-tests.md must state the RED digest is recorded regardless of batch mode')"

check "TDD: pav-check reads the digest line by name" \
  "$(grep -q 'tdd: red digest' workflows/atomic-validation-check.md 2>/dev/null && echo pass || echo 'atomic-validation-check.md must name the tdd: red digest line it audits against')"

# ── Group 22: pd-archive is reachable ────────────────────────────────
# pd-archive's Guard stops unless discovery: complete. pd-finalize used to set that marker
# after invoking it, so the archive step could never run.
check "ARCH: pd-finalize sets discovery: complete BEFORE invoking /pd-archive" \
  "$(awk '/set .discovery: complete./{s=NR} /Run .\/discovery-archive/{a=NR} END{exit !(s && a && s < a)}' workflows/discovery-finalize.md 2>/dev/null && echo pass || echo 'discovery-finalize.md invokes /discovery-archive before setting discovery: complete — discovery-archive Guard step 2 stops, so archiving is unreachable')"

check "ARCH: pd-archive still guards on discovery: complete" \
  "$(grep -q 'discovery: complete' workflows/discovery-archive.md 2>/dev/null && echo pass || echo 'discovery-archive.md lost its discovery: complete guard')"

# ── Group 23: Protected sections cover every section with a later reader ─
for sec in "## Contract (quick)" "## TDD (quick)" "## Flow Escalation" "## Improvement Proposals" "## Open Questions (batch)"; do
  check "PROT: '$sec' is in the Protected Sections Contract" \
    "$(awk '/^## Protected Sections Contract/,/^## .ai\/memory\/state.md Entry Format/' rules/contract-state-files.md 2>/dev/null | grep -qF "$sec" && echo pass || echo "contract-state-files.md Protected Sections Contract does not protect $sec — /compress-state may delete it before its reader runs")"
done

check "PROT: pe-finalize still reads the improvement proposals it depends on" \
  "$(grep -q '## Improvement Proposals' workflows/execution-finalize.md 2>/dev/null && echo pass || echo 'execution-finalize.md no longer reads ## Improvement Proposals')"

# ── Group 24: quick tier keeps the test-first rule ───────────────────
check "QUICK: phase-execution quick branch runs the inline TDD step" \
  "$(grep -q 'Run the inline TDD step first' workflows/execution.md 2>/dev/null && echo pass || echo 'execution.md quick branch implements without the inline RED step that quick-flow and tdd mandate')"

check "QUICK: phase-execution quick branch records ## TDD (quick)" \
  "$(grep -q '## TDD (quick)' workflows/execution.md 2>/dev/null && echo pass || echo 'execution.md quick branch does not record the ## TDD (quick) section')"

# ── Group 25: rule deployment completeness ───────────────────────────
# Checking two named rules passed while quick-flow and all five phase-* rules were absent
# from scripts/setup-new-project.sh: a workflow saying "follow phase-atomic-execution rules" had
# nothing to follow in a freshly set-up project.
# Preserve the former Claude collision label while the deployment names migrate.
for rule in rules/*.md 'global-claude.md'; do
  name=$(basename "$rule")
  base="${name%.md}"
  # Claude Code and Codex have no rules directory: every rule is deployed as a skill under the
  # `rule-` prefix. The prefix is a correctness requirement — five basenames exist in both
  # workflows/ and rules/, so an unprefixed rule skill would overwrite a workflow skill.
  check "DEPLOY: the rule skill path rule-$base cannot collide with a workflow skill" \
    "$([ ! -f "workflows/rule-$base.md" ] && echo pass || echo "workflows/rule-$base.md exists, so the rule skill rule-$base and that workflow skill would deploy to the same path")"
  [ "$name" = "global-claude.md" ] && continue   # deployed as ~/.claude/CLAUDE.md, not as a project rule
  check "DEPLOY: scripts/setup-new-project.sh copies $name" \
    "$(grep -qF 'link-project --from "$WORKFLOWS_SRC" --project "$PROJECT_DIR"' scripts/setup-new-project.sh && grep -qxF "setup:rule-$base" <<< "$RULE_SKILL_EVIDENCE" && echo pass || echo "setup must link the deployed rule skill for $rule via the declared project adapter")"
  check "DEPLOY: scripts/sync.sh refreshes $name in existing projects" \
    "$(grep -qF 'bash "$ROOT/scripts/install.sh" --from "$ROOT"' scripts/sync.sh && grep -qxF "refresh:rule-$base" <<< "$RULE_SKILL_EVIDENCE" && echo pass || echo "sync must refresh registered project links to the deployed rule skill for $rule")"
done

# Both skill roots must receive *every* rule, not a hand-maintained subset: the deployment loop
# has to iterate "$RULES"/*.md. Before this, "load the `tdd` rule" pointed at a file that existed
# in neither Claude Code nor Codex.
check "DEPLOY: scripts/sync.sh deploys every rule as a Claude Code rule-* skill" \
  "$(grep -qF 'bash "$ROOT/scripts/install.sh" --from "$ROOT"' scripts/sync.sh && grep -qxF 'adapter:claude' <<< "$RULE_SKILL_EVIDENCE" && echo pass || echo 'sync must deploy rule-prefixed skills to the target declared by harness/claude/deploy.env')"

check "DEPLOY: scripts/sync.sh deploys every rule as a Codex rule-* skill" \
  "$(grep -qF 'bash "$ROOT/scripts/install.sh" --from "$ROOT"' scripts/sync.sh && grep -qxF 'adapter:codex' <<< "$RULE_SKILL_EVIDENCE" && echo pass || echo 'sync must deploy rule-prefixed skills to the target declared by harness/codex/deploy.env')"

for root in claude codex; do
  check "DEPLOY: the $root rule deployment uses the rule- prefix" \
    "$(grep -qxF "adapter:$root" <<< "$RULE_SKILL_EVIDENCE" && echo pass || echo "rule skills must be distinct from workflow skills at the target declared by harness/$root/deploy.env")"
done

check "DEPLOY: workflow-globals tells the reader how to resolve a rule reference per agent" \
  "$(grep -qxF 'A reference to rule `<name>` resolves to skill `rule-<name>` on every supported harness.' rules/contract-phases.md 2>/dev/null && echo pass || echo 'rules/contract-phases.md must contain the canonical rule-reference resolution line')"

check "DEPLOY: workflow-globals states that a skill is model-invoked, not always-on" \
  "$(tr '\n' ' ' < rules/contract-workflow-context.md 2>/dev/null | tr -s ' ' | grep -q 'A skill is model-invoked, not always-on' && echo pass || echo 'contract-phases does not record that deploying an always_on rule as a skill changes its trigger semantics — the reason the always-on essentials stay in global-claude/AGENTS.md')"

check "DEPLOY: USAGE deployment matrix shows the rule skills" \
  "$(grep -q 'skills/rule-<name>/SKILL.md' docs/USAGE.md 2>/dev/null && echo pass || echo 'docs/USAGE.md section 2 deployment matrix still says rules reach Claude Code only as global-claude and Codex not at all')"

check "DEPLOY: setup-all-repos captures a failing setup run (set -e safe)" \
  "$(grep -q 'if ! (cd "$dir" && bash "$WORKFLOWS_SRC/scripts/setup-new-project.sh")' scripts/setup-all-repos.sh 2>/dev/null && echo pass || echo 'scripts/setup-all-repos.sh runs scripts/setup-new-project.sh bare under set -e — the error branch below it can never execute')"

# ── Group 26: keep task numbers optional in Git metadata ───────
# Check guidance for obsolete bans while permitting numbered examples.

for f in rules/contract-phases.md rules/contract-state-files.md rules/contract-git-flow.md workflows/spec-run.md workflows/validation-create-fixes.md docs/USAGE.md; do
  check "ORCH: no obsolete commit number ban in $(basename $f)" \
    "$(grep -qiE 'never a (work-item id|subtask identifier|subtask, spec, or task identifier)|identifiers must never reach a commit message' "$f" && echo "$f forbids task numbers in commits" || echo pass)"
done

# ── Group 27: USAGE mirrors the canonical formats it documents ────────
check "USAGE: canonical Subtask Progress block carries atomic-tests" \
  "$(grep -q 'T-XX | <name> | atomic-tests:' docs/USAGE.md 2>/dev/null && echo pass || echo 'docs/USAGE.md documents the pre-TDD Subtask Progress block — it omits atomic-tests:')"

check "USAGE: does not claim the language rule sets a chat language" \
  "$(grep -qi 'chat replies in Russian\|Russian in chat' docs/USAGE.md 2>/dev/null && echo 'docs/USAGE.md claims contract-language.md sets a chat language; the rule explicitly refuses to' || echo pass)"

check "USAGE: compress-state default target matches the workflow" \
  "$(grep -q 'Default target: .\.ai/memory/state\.md' docs/USAGE.md 2>/dev/null && echo pass || echo 'docs/USAGE.md documents the wrong default target for /compress-state')"

# ── Group 28: every workflow is documented somewhere reachable ────────
check "test_retired_workflow_contract" \
  "$(test_retired_workflow_contract && echo pass || echo 'retired command and surviving workflow contracts differ')"

# A workflow that appears in no reference table is deployed but undiscoverable.
for wf in workflows/*.md; do
  name=$(basename "$wf" .md)
  check "DOC: $name appears in docs/USAGE.md" \
    "$(grep -q "$name" docs/USAGE.md 2>/dev/null && echo pass || echo "workflows/$name.md is deployed as a skill but appears nowhere in docs/USAGE.md")"
done

for name in discovery-archive discovery-select-model composite-validation validation-classify-fixes; do
  check "DOC: $name appears in the PIPELINE reference" \
    "$(grep -q "$name" docs/PIPELINE.md 2>/dev/null && echo pass || echo "PIPELINE.md does not list /$name")"
done

# ── Group 29: git safety rails, per operation ────────────────────────
# The prior check only asserted the phrase "Forbidden, always" appeared somewhere. These
# assert each dangerous operation still sits on a row that forbids or confines it — a row
# whose policy silently flipped to "allowed" would have passed before.
rail() {
  local op="$1" desc="$2"
  local line
  line="$(grep -F "$op" rules/contract-git-flow.md 2>/dev/null | grep '^|' | head -1)"
  if [ -z "$line" ]; then
    echo "contract-git-flow.md safety-rail table has no row for $desc"
  elif printf '%s' "$line" | grep -qiE 'forbidden|only inside|only .--force-with-lease'; then
    echo pass
  else
    echo "contract-git-flow.md safety-rail row for $desc no longer forbids or confines it: $line"
  fi
}
check "RAIL: git push --force is forbidden outside /restack"   "$(rail 'git push --force' 'git push --force')"
check "RAIL: gh pr merge is forbidden"                          "$(rail 'gh pr merge' 'gh pr merge')"
check "RAIL: blanket staging is forbidden"                      "$(rail 'git add -A' 'git add -A / . / --all')"
check "RAIL: git rebase outside /restack is forbidden"          "$(rail 'git rebase' 'git rebase outside /restack')"
check "RAIL: git reset --hard / git clean are forbidden"        "$(rail 'git reset --hard' 'git reset --hard / git clean')"
check "RAIL: branch deletion is forbidden"                      "$(rail 'Branch deletion' 'branch deletion')"
check "RAIL: pushing to the base branch is forbidden"           "$(rail 'any protected branch' 'push to base/protected branch')"

# Only /restack may carry the rebase / force-push primitives. PIPELINE.md describes restack,
# so it is allowed to name them; any other workflow naming them is a rail breach.
check "RAIL: rebase / force-push primitives appear only in restack (and the reference doc)" \
  "$(for f in workflows/*.md; do case "$(basename $f)" in restack.md|PIPELINE.md) continue;; esac; grep -qE 'git rebase --onto|--force-with-lease|push --force' "$f" && echo "$f"; done | grep -q . && echo "a workflow other than /restack carries a rebase or force-push command: $(for f in workflows/*.md; do case "$(basename $f)" in restack.md|PIPELINE.md) continue;; esac; grep -qE 'git rebase --onto|--force-with-lease|push --force' "$f" && basename $f; done | tr '\n' ' ')" || echo pass)"

check "RAIL: no workflow merges a pull request" \
  "$(grep -rlE '^[^|]*gh pr merge' workflows/*.md 2>/dev/null | grep -q . && echo 'a workflow contains a gh pr merge command' || echo pass)"

check "RAIL: no workflow stages with git add -A / git add ." \
  "$(grep -rnE 'git add (-A|\.|--all)' workflows/*.md 2>/dev/null | grep -viE 'never|forbidden|not' | grep -q . && echo 'a workflow instructs a blanket git add' || echo pass)"

# ── Group 30: the quick tier reaches the end of the pipeline ─────────
# quick skips pv-create-fixes, so anything that hard-requires ## Fix-Tasks dead-ends it.
check "QUICK: pv-finalize does not require ## Fix-Tasks on the quick tier" \
  "$(grep -q 'Exception — .flow: quick' workflows/validation-finalize.md 2>/dev/null && echo pass || echo 'validation-finalize.md Guard stops when ## Fix-Tasks is missing — on flow: quick that section is never written, so validation can never be finalized')"

check "QUICK: pv-contract reads the contract from ## Contract (quick) on the quick tier" \
  "$(grep -q '## Contract (quick)' workflows/validation-contract.md 2>/dev/null && echo pass || echo 'validation-contract.md reads only ## Solution Design — a quick task has no such section, so the contract check would find nothing')"

check "QUICK: pv-review reads the quick contract too" \
  "$(grep -q '## Contract (quick)' workflows/validation-review.md 2>/dev/null && echo pass || echo 'validation-review.md has no quick-tier source for the contract it reviews against')"

check "QUICK: pd-analyze writes the quick contract" \
  "$(grep -q '## Contract (quick)' workflows/discovery-analyze.md 2>/dev/null && echo pass || echo 'discovery-analyze.md does not write ## Contract (quick) — the quick tier would have no contract at all')"

check "QUICK: phase-discovery skips decompose+design on the quick tier" \
  "$(grep -qi 'skip Steps 2 and 3' workflows/discovery.md 2>/dev/null && echo pass || echo 'discovery.md does not branch on flow: quick')"

# ── Group 31: pv-classify-fixes ordering ─────────────────────────────
check "FIX: pv-classify-fixes creates ## Fix-Tasks itself when it runs first" \
  "$(tr '\n' ' ' < workflows/validation-classify-fixes.md 2>/dev/null | grep -q 'create .## Fix-Tasks. if it does not exist yet' && echo pass || echo 'validation-classify-fixes.md writes into a section validation-create-fixes has not created yet and does not say to create it')"

# ── Group 32: ADR index — one schema, shared by every writer ──────────
# pv-finalize used to initialise "| ADR | Task | Decision | Status | Date |" and append rows
# in that order, while the seeded template and /onboard-legacy-project both use
# "| Number | Title | Status | Date | Link |". Against a template-seeded index every appended
# value landed one column right of where it belonged. The header alone is not enough to check:
# the append row must use the same column order as the header the same file initialises.
ADR_HEADER='| Number | Title | Status | Date | Link |'

for writer in workflows/validation-finalize.md workflows/onboard-legacy-project.md templates/.ai/adr/index.md templates/.ai-umbrella/adr/index.md; do
  check "ADR: $writer uses the canonical index header" \
    "$(grep -qF "$ADR_HEADER" "$writer" 2>/dev/null && echo pass || echo "$writer does not carry the canonical ADR index header '$ADR_HEADER'")"
done

check "ADR: pv-finalize appends a row in the canonical column order" \
  "$(grep -qE '^ *.?\| NNNN \| .+ \| Accepted \| YYYY-MM-DD \| \[' workflows/validation-finalize.md 2>/dev/null && echo pass || echo 'validation-finalize.md appends an ADR index row whose column order does not match the header it initialises (expected: Number | Title | Status | Date | Link)')"

# The superseded schema may still be quoted in the specs/ documents that describe the defect;
# it must not survive anywhere that is executed or deployed.
ADR_OLD_HITS="$(grep -rlF 'ADR | Task | Decision | Status | Date' workflows/ rules/ templates/ principles/ docs/USAGE.md scripts/sync.sh scripts/setup-new-project.sh scripts/setup-all-repos.sh scripts/setup-umbrella.sh scripts/link-skills.sh 2>/dev/null || true)"
check "ADR: the superseded index schema appears in no deployed file" \
  "$([ -z "$ADR_OLD_HITS" ] && echo pass || echo "the superseded ADR index schema still lives in: $(printf '%s' "$ADR_OLD_HITS" | tr '\n' ' ')— two schemas cannot both be legal")"

# ── Group 33: composite integration-validation has one trigger owner ──
# pav-close step 5 and pe-execute step 1 both used to invoke /phase-composite-validation. The
# second invocation lands on the workflow's Step 0.3 "already complete — confirm? (yes/no)"
# Guard, which is an unplanned stop inside /spec-run. The check counts
# *invocations*, not mentions: a negated line ("do not call") is not an invocation, and a
# user-facing "Run /phase-composite-validation" report string is not one either.
# The backtick before /phase-... is matched as '.' — a backtick inside a single-quoted pattern
# in "$( … )" is not a backtick.
CCV_CALL_LINES="$(grep -n 'call ./composite-validation' workflows/*.md 2>/dev/null | grep -viE 'do \*\*not\*\* call|do not call|never call' || true)"
CCV_CALLERS="$(printf '%s\n' "$CCV_CALL_LINES" | sed -n 's/^\([^:]*\):.*/\1/p' | sort -u | tr '\n' ' ' | sed 's/ *$//')"

check "COMPOSITE: exactly one workflow invokes /phase-composite-validation" \
  "$([ "$CCV_CALLERS" = "workflows/atomic-validation-close.md" ] && echo pass || echo "the composite integration-validation trigger must be owned by atomic-validation-close alone; invokers found: ${CCV_CALLERS:-none}")"

# The non-owner has to say what it checks instead, or "verify the outcome" is unimplementable.
check "COMPOSITE: pe-execute verifies integration-validation instead of triggering it" \
  "$(grep -q 'integration-validation:' workflows/execution-execute.md 2>/dev/null && echo pass || echo 'execution-execute.md no longer names the integration-validation: field it must read in place of triggering composite validation')"

PE_FLAT="$(tr '\n' ' ' < workflows/execution-execute.md 2>/dev/null | tr -s ' ' || true)"
check "COMPOSITE: pe-execute records composite-stalled when the trigger never fired" \
  "$(printf '%s' "$PE_FLAT" | grep -q 'the trigger never fired. Record the composite as .composite-stalled.' && echo pass || echo 'execution-execute.md does not record composite-stalled in its verify branch — a composite whose trigger never fired leaves no trace in the Execution Report')"

check "COMPOSITE: composite-stalled is a documented Execution Report value" \
  "$(grep -q 'composite-stalled' docs/PIPELINE.md 2>/dev/null && grep -q 'composite-stalled' workflows/execution-finalize.md 2>/dev/null && echo pass || echo 'composite-stalled is written by execution-execute but not defined in PIPELINE.md or consumed by execution-finalize')"

# ── Group 34: fix-task naming — one vocabulary end to end ─────────────
# The classifier used to name shared groups T-XX-fixes / T-XX-fixes-a, while the creator minted
# T-NN-fix-<slug>, the canonical Created: format used T-XX-fix-<slug>, and pv-execute-fixes
# discovered work by the glob T-XX-fix-* — which matches neither "fixes" form. A shared group
# was created and then never executed. Checking that each file mentions "fix" is useless here;
# the shape of the name is the contract.
FIXNAME_BAD="$(grep -rnE 'T-[0-9A-Za-z]+-fixes' workflows/ rules/ templates/ docs/USAGE.md 2>/dev/null || true)"
check "FIXNAME: no fix-task name uses the unexecutable 'fixes' form" \
  "$([ -z "$FIXNAME_BAD" ] && echo pass || echo "a T-NN-fixes form survives and matches no downstream reader: $(printf '%s' "$FIXNAME_BAD" | head -3 | tr '\n' ' ')")"

check "FIXNAME: pv-execute-fixes uses the authoritative Created list for both fix forms" \
  "$(grep -q 'Created:' workflows/validation-execute-fixes.md && grep -q 'T-XX-fix-<slug>' workflows/validation-execute-fixes.md && grep -q 'T-XXc-fix-<slug>' workflows/validation-execute-fixes.md && echo pass || echo 'fix execution must read Created: and support top-level plus composite fix siblings')"

check "FIXNAME: workflow-globals Created: format uses the same shape" \
  "$(grep -qE '^Created: T-XX-fix-<slug>' rules/contract-state-fixes.md 2>/dev/null && echo pass || echo 'contract-phases ## Fix-Tasks Created: format no longer uses the T-XX-fix-<slug> shape that validation-execute-fixes globs for')"

# The classifier must name shared groups in the executable form, and say so for both kinds.
CLASSIFY_FLAT="$(tr '\n' ' ' < workflows/validation-classify-fixes.md 2>/dev/null | tr -s ' ' || true)"
check "FIXNAME: classifier names a shared group T-NN-fix-<group-slug>" \
  "$(printf '%s' "$CLASSIFY_FLAT" | grep -q 'T-NN-fix-<group-slug>' && echo pass || echo 'validation-classify-fixes.md does not name shared groups in the T-NN-fix-<group-slug> form that validation-execute-fixes can discover')"

CLASSIFY_BRANCHES="$(grep -E '^\| #[0-9]+ <title> \|' workflows/validation-classify-fixes.md 2>/dev/null | sed 's/.*| *\(T-[^|]*\) *|.*/\1/' | grep -c . || true)"
CLASSIFY_BAD_BRANCHES="$(grep -E '^\| #[0-9]+ <title> \|' workflows/validation-classify-fixes.md 2>/dev/null | sed 's/.*| *\(T-[^|]*\) *|.*/\1/' | grep -cvE '^T-[0-9A-Za-z]+[a-z]?-fix-' || true)"
check "FIXNAME: classifier's Branch column examples are all executable fix-task IDs" \
  "$([ "${CLASSIFY_BRANCHES:-0}" -ge 2 ] && [ "${CLASSIFY_BAD_BRANCHES:-1}" -eq 0 ] && echo pass || echo "validation-classify-fixes.md ### Fix Classification must show at least two Branch-column examples and every one must match T-<n>-fix-<slug> (found $CLASSIFY_BRANCHES rows, $CLASSIFY_BAD_BRANCHES non-conforming)")"

check "FIXNAME: the D8 child-fix form matches the same glob shape" \
  "$(grep -q 'T-04d-fix-<slug>' workflows/validation-create-fixes.md 2>/dev/null && printf '%s' 'T-04d-fix-x' | grep -qE '^T-[0-9]+[a-z]?-fix-' && echo pass || echo 'validation-create-fixes.md lost the T-04d-fix-<slug> child-fix form, or that form no longer matches the T-XX-fix-* glob')"

check "FIXNAME: creator groups shared issues into one fix-task" \
  "$(tr '\n' ' ' < workflows/validation-create-fixes.md 2>/dev/null | tr -s ' ' | grep -q 'Each .shared. group becomes \*\*one\*\* fix-task' && echo pass || echo 'validation-create-fixes.md still mints one fix-task per approved issue, so the classifier shared/dedicated split has no effect on what is created')"

# ── Group 35: the RED commit is physically reachable in orchestrated mode ─
# contract-git-flow requires a test-only `test:` commit per subtask ("the reviewable evidence that the
# tests came first"), but spec-run spawned one Implementer for /pae-tests → /pae-implement →
# /pae-finalize. A single spawn reports once, after GREEN, by which time implementation files
# are already in the tree and a test-only commit cannot be built. Naming the two commit points
# is not the contract — the contract is that the run stops between them.
SPECRUN_FLAT="$(tr '\n' ' ' < workflows/spec-run.md 2>/dev/null | tr -s ' ' || true)"
check "TDD-GIT: spec-run names a RED checkpoint, not just two commit points" \
  "$(printf '%s' "$SPECRUN_FLAT" | grep -qE 'report RED and wait|stops and reports' && echo pass || echo 'spec-run.md step 4.2 does not stop the Implementer at RED, so the test-only commit contract-git-flow requires cannot be created')"

check "TDD-GIT: spec-run commits test paths before implementation exists" \
  "$(printf '%s' "$SPECRUN_FLAT" | grep -q 'target_files:. holds test files only' && echo pass || echo 'spec-run.md step 4.2 does not state that only test files are staged at the RED commit — without it the test: commit can silently include implementation')"

check "TDD-GIT: spec-run resumes the same agent after the RED commit" \
  "$(printf '%s' "$SPECRUN_FLAT" | grep -q 'sends the \*\*same\*\* agent one message to continue' && echo pass || echo 'spec-run.md step 4.2 does not resume the same agent after the RED commit — a fresh agent loses the RED set the GREEN step must read')"

check "TDD-GIT: the n-a case still yields a single implementation commit" \
  "$(printf '%s' "$SPECRUN_FLAT" | grep -q 'atomic-tests: n-a' && printf '%s' "$SPECRUN_FLAT" | grep -q 'single implementation commit' && echo pass || echo 'spec-run.md step 4.2 does not carry the atomic-tests: n-a exception — contract-git-flow allows a single commit only in that case')"

# Ownership must still be one-sided: the Implementer writes code and tests, never git.
ORCH_IMPL_ROW="$(grep -E '^\| \*\*Implementer\*\* \|' rules/contract-orchestration-roles.md 2>/dev/null || true)"
check "TDD-GIT: orchestration Roles table still keeps git out of the Implementer" \
  "$([ -n "$ORCH_IMPL_ROW" ] && ! printf '%s' "$ORCH_IMPL_ROW" | grep -qi 'git' && printf '%s' "$ORCH_IMPL_ROW" | grep -q 'code, tests' && echo pass || echo 'contract-orchestration ## Roles Implementer row is missing, or now claims the Implementer writes git — spec-run 4.2 gives every commit to the orchestrator')"

ORCH_ORCH_ROW="$(grep -E '^\| \*\*Orchestrator\*\* \|' rules/contract-orchestration-roles.md 2>/dev/null || true)"
check "TDD-GIT: orchestration Roles table gives git operations to the orchestrator" \
  "$(printf '%s' "$ORCH_ORCH_ROW" | grep -q 'git operations' && echo pass || echo 'contract-orchestration ## Roles Orchestrator row no longer owns git operations, contradicting spec-run 4.2')"

check "TDD-GIT: orchestration Implementer section names the RED pause" \
  "$(tr '\n' ' ' < rules/contract-orchestration-roles.md 2>/dev/null | tr -s ' ' | grep -q 'pauses once, at RED' && echo pass || echo 'contract-orchestration ### Implementer does not mention the RED pause spec-run 4.2 depends on — the two files disagree on the sequence')"

# ── Group 36: shared-file discipline covers every file a sub-agent is told to write ─
# contract-orchestration listed plan.md among the files sub-agents must not write, while the mitigation
# clause named only architecture.md and .ai/memory/state.md — yet writing plan.md is the core
# job of /pae-finalize step 2 (Implementer) and /pav-close step 2 (Validator). The check is a
# mapping, not a mention: for every shared path a sub-agent workflow is instructed to update,
# that path must appear in the delta-return clause.
DELTA_CLAUSE="$(awk '/returns the proposed delta in its report/,/^## Escalation protocol/' rules/contract-orchestration-state.md 2>/dev/null || true)"
check "SHARED: orchestration still has a delta-return clause" \
  "$([ -n "$DELTA_CLAUSE" ] && echo pass || echo 'rules/contract-orchestration.md has no delta-return clause — every shared-file write instruction in a sub-agent workflow is then a flat contradiction')"

for wf in atomic-execution-tests atomic-execution-implement atomic-execution-finalize atomic-validation-check atomic-validation-propose atomic-validation-close composite-validation; do
  for path in "plan.md" "architecture.md" ".ai/memory/state.md" ".ai/project_state.md"; do
    if grep -qE "(Update|update|Set|set|Write|write)[^|]*$path" "workflows/$wf.md" 2>/dev/null; then
      check "SHARED: $path written by $wf is covered by the delta-return clause" \
        "$(printf '%s' "$DELTA_CLAUSE" | grep -qF "$path" && echo pass || echo "workflows/$wf.md instructs a sub-agent to write $path, which contract-orchestration ## Shared-file discipline forbids and its delta-return clause does not name")"
    fi
  done
done

# Both writers must say which mode they are in, or the delta-return route is unimplementable.
check "SHARED: pae-finalize step 2 names its orchestrated-mode behaviour" \
  "$(tr '\n' ' ' < workflows/atomic-execution-finalize.md 2>/dev/null | tr -s ' ' | grep -q 'Orchestrated mode (./spec-run.) — do not write the file' && echo pass || echo 'atomic-execution-finalize.md step 2 does not say what to do under /spec-run, where writing plan.md is forbidden')"

check "SHARED: pav-close step 2 names its orchestrated-mode behaviour" \
  "$(tr '\n' ' ' < workflows/atomic-validation-close.md 2>/dev/null | tr -s ' ' | grep -q 'Orchestrated mode (./spec-run.) — do not write the file' && echo pass || echo 'atomic-validation-close.md step 2 does not say what to do under /spec-run, where writing plan.md is forbidden')"

check "SHARED: the progress-block carve-out is not extended to plan.md" \
  "$(tr '\n' ' ' < rules/contract-orchestration-state.md 2>/dev/null | tr -s ' ' | grep -q 'does \*\*not\*\* extend to .plan.md.' && echo pass || echo 'contract-orchestration ## Shared-file discipline no longer states that the own-progress-block carve-out excludes plan.md')"

# ── Group 37: Discovery task naming preserves phase suffixes and collision stops ─
check "PIPE: phase-discovery Step 0.4b still derives the -p<N> suffix" \
  "$(grep -Fq 'NNN-<slug>-p<N>' workflows/discovery.md && grep -Fq '## Task directory naming' workflows/discovery.md && grep -Fq '## Task directory naming' workflows/bugfix.md && echo pass || echo 'discovery.md Step 0.4b no longer derives the -p<N> task directory — the shared naming rule is gone')"

check "PIPE: phase-discovery Step 0.5 still guards numeric-prefix collisions" \
  "$(grep -q 'Spec prefix collision' workflows/discovery.md 2>/dev/null && echo pass || echo 'discovery.md lost the numeric-prefix collision stop')"

# ── Group 38: proposal batch contract ─
# --batch must mean the same thing in every file that passes or receives it.
check "BATCH: workflow-globals fixes the single meaning of --batch" \
  "$(tr '\n' ' ' < rules/contract-phase-control.md 2>/dev/null | tr -s ' ' | grep -q 'record every proposal, prompt for nothing, apply nothing' && echo pass || echo 'contract-phases does not define --batch, so each caller is free to invent its own meaning')"

for f in workflows/atomic-validation-propose.md workflows/execution-execute.md workflows/atomic-validation.md workflows/validation-execute-fixes.md workflows/spec-run.md; do
  check "BATCH: $(basename $f) passes or receives --batch" \
    "$(grep -q -- '--batch' "$f" 2>/dev/null && echo pass || echo "$f is part of the --batch chain but never names the flag")"
done

check "BATCH: no caller reads --batch as apply-without-asking" \
  "$(grep -rniE '\-\-batch[^.]{0,80}(auto-?apply|apply automatically)|(auto-?apply|apply automatically)[^.]{0,80}--batch' workflows/ rules/ 2>/dev/null | grep -qv 'may not reinterpret' && echo 'a workflow still couples --batch with auto-applying Do Now items, contradicting its definition in contract-phases' || echo pass)"

check "BATCH: pav-propose still refuses to apply under --batch" \
  "$(grep -q 'do NOT prompt and do NOT apply' workflows/atomic-validation-propose.md 2>/dev/null && echo pass || echo 'atomic-validation-propose.md step 4 no longer states that --batch applies nothing')"

# ── Group 39: every atomic-validation resume point is a recorded value ─
# "atomic-validation: in-progress → continue from last completed step" named no marker, and
# nothing recorded whether step 2 had run: pav-propose wrote its section only when proposals
# were non-empty, and pav-close is the first thing to set `complete`. A resume between steps 2
# and 3 was not derivable from state.
check "RESUME: pav-propose writes a last_action marker" \
  "$(grep -q 'last_action: pav-propose done' workflows/atomic-validation-propose.md 2>/dev/null && echo pass || echo 'atomic-validation-propose.md writes no last_action: marker, so a run interrupted after step 2 is indistinguishable from one interrupted before it')"

check "RESUME: pav-propose writes it unconditionally, not only when proposals exist" \
  "$(tr '\n' ' ' < workflows/atomic-validation-propose.md 2>/dev/null | tr -s ' ' | grep -q 'Write this line in every mode' && echo pass || echo 'atomic-validation-propose.md does not require its last_action: marker in every mode and regardless of whether proposals were found — the marker is then as unreliable as the section it replaces')"

check "RESUME: phase-atomic-validation names the marker it resumes on" \
  "$(grep -q 'pav-propose done' workflows/atomic-validation.md 2>/dev/null && echo pass || echo 'atomic-validation.md Step 0 does not name the atomic-validation-propose marker, so its in-progress resume point is still underivable')"

check "RESUME: phase-atomic-validation still names the pav-check marker too" \
  "$(grep -q 'pav-check DONE' workflows/atomic-validation.md 2>/dev/null && echo pass || echo 'atomic-validation.md Step 0 does not name the pav-check DONE marker that resumes at step 2')"

check "RESUME: no resume point is described as 'last completed step' with nothing to read" \
  "$(grep -q 'continue from last completed step' workflows/atomic-validation.md 2>/dev/null && echo 'atomic-validation.md still says continue from last completed step without naming a recorded value' || echo pass)"

# Each marker must have exactly one writer and at least one reader.
for marker_writer in "pav-check DONE:workflows/atomic-validation-check.md" "pav-propose done:workflows/atomic-validation-propose.md"; do
  marker="${marker_writer%%:*}"; writer="${marker_writer##*:}"
  check "RESUME: the marker '$marker' has a writer" \
    "$(grep -q "$marker" "$writer" 2>/dev/null && echo pass || echo "$writer no longer writes the '$marker' marker that atomic-validation Step 0 resumes on")"
done

check "RESUME: pav-close verifies the marker its predecessor writes" \
  "$(grep -q 'pav-propose done' workflows/atomic-validation-close.md 2>/dev/null && echo pass || echo 'atomic-validation-close.md Pre-check does not verify the atomic-validation-propose marker, so it cannot tell that step 2 ran')"

# ── Group 40: seeded .ai/memory/state.md matches the Entry Format ─────
# The seed shipped ## Active Tasks / ## Deferred / ## Blocked. ## Done — which pv-finalize moves
# completed entries into — was missing, and ## Blocked had neither a writer nor a reader. Every
# task section in the seed must have a workflow that writes it, and every section a workflow
# writes must be in the seed. ## Purpose / ## Structure are the file's own scaffolding, not task
# sections, and are excluded by name.
STATE_SEED='templates/.ai/memory/state.md'
while IFS= read -r sec; do
  case "$sec" in "## Purpose"|"## Structure") continue ;; esac
  WRITERS="$(grep -rlF "$sec" workflows/*.md 2>/dev/null | tr '\n' ' ')"
  check "SEED: '$sec' in the seeded state.md has a writer" \
    "$([ -n "$WRITERS" ] && echo pass || echo "$STATE_SEED seeds $sec but no workflow writes it — /compress-state cannot tell an empty section from a stale one")"
done < <(grep '^## ' "$STATE_SEED" 2>/dev/null)

for sec in '## Active Tasks' '## Done' '## Deferred'; do
  check "SEED: the seeded state.md contains '$sec'" \
    "$(grep -qF "$sec" "$STATE_SEED" 2>/dev/null && echo pass || echo "$STATE_SEED is missing $sec, which a workflow writes into it")"
done

check "SEED: onboard-legacy-project seeds the same sections as the template" \
  "$(grep -qF '## Done' workflows/onboard-legacy-project.md 2>/dev/null && grep -qF '## Deferred' workflows/onboard-legacy-project.md 2>/dev/null && echo pass || echo 'onboard-legacy-project.md File 9 writes a different section set than templates/.ai/memory/state.md — an onboarded project and a seeded one disagree')"

check "SEED: no state.md seed carries a writerless ## Blocked section" \
  "$(grep -qF '## Blocked' "$STATE_SEED" 2>/dev/null || grep -qF '## Blocked' workflows/onboard-legacy-project.md 2>/dev/null && echo 'a ## Blocked section is seeded again although no workflow writes or reads it; blocked is a status: value inside ## Active Tasks' || echo pass)"

check "SEED: the Entry Format documents where a blocked task lives" \
  "$(tr '\n' ' ' < rules/contract-project-state.md 2>/dev/null | tr -s ' ' | grep -q 'There is no .## Blocked. section' && echo pass || echo 'contract-state-files Entry Format does not say where a blocked task is recorded, so dropping ## Blocked from the seed is undocumented')"

check "LOG: canonical tables match effective runtime contract" \
  "$(validate_run_log_contract >/dev/null && echo pass || validate_run_log_contract)"

# ── Group 41: the quick-flow gate has no fuzzy condition ──────────────
# quick-flow calls the gate "a checklist, not a judgement call", yet condition 1 read "roughly 3
# files or fewer" in quick-flow and pv-classify-fixes and "≤ ~3 files" in contract-phases — the
# one condition that decides the tier for most tasks and the shared/dedicated split for most
# fixes. Same bound, same words, in all three places.
QUICK_BOUND='3 or fewer files, counting test files'
for f in rules/contract-quick-flow.md rules/contract-phases.md workflows/validation-classify-fixes.md workflows/discovery-analyze.md; do
  check "GATE: $f states the exact file bound" \
    "$(grep -qF "$QUICK_BOUND" "$f" 2>/dev/null && echo pass || echo "$f does not state gate condition 1 as '$QUICK_BOUND' — the three copies of the gate disagree")"
  check "GATE: $f uses no fuzzy qualifier on the file count" \
    "$(grep -qE 'roughly [0-9]+ files|~ ?[0-9]+ files|≤ ?~' "$f" 2>/dev/null && echo "$f still hedges the file count ('roughly' / '~'), which contradicts quick-flow's claim that the gate is a checklist and not a judgement call" || echo pass)"
done

check "GATE: quick-flow still calls the gate a checklist" \
  "$(grep -q 'checklist, not a judgement call' rules/protocol-quick-flow-gate.md 2>/dev/null && echo pass || echo 'quick-flow no longer states that the gate is a checklist — the exact bound in condition 1 loses the rule it serves')"

check "GATE: condition 1 points at the promotion path" \
  "$(tr '\n' ' ' < rules/protocol-quick-flow-gate.md 2>/dev/null | tr -s ' ' | grep -qE 'a fourth file fails the condition.*Mid-flight escalation' && echo pass || echo 'quick-flow condition 1 does not cross-reference ## Mid-flight escalation, so the exact bound reads as a trap rather than as the gate working')"

# ── Group 42: composite integration failures have an approval gate ────
# Step 3 said "for each approved fix" while nothing in the workflow produced an approval — no
# prompt, no recorded decision, no approve/defer split. The gate could not be evaluated from any
# available input. Referencing an approval and producing one must travel together.
CCV='workflows/composite-validation.md'
CCV_FLAT="$(tr '\n' ' ' < "$CCV" 2>/dev/null | tr -s ' ' || true)"
if grep -qi 'approved' "$CCV" 2>/dev/null; then
  check "APPROVE: phase-composite-validation produces the approval it references" \
    "$(grep -q '### Approved' "$CCV" 2>/dev/null && grep -q '### Deferred' "$CCV" 2>/dev/null && echo pass || echo 'composite-validation.md refers to approved fixes but writes no ### Approved / ### Deferred split — the gate cannot be evaluated')"

  check "APPROVE: the approval is a decision, not an assumption" \
    "$(printf '%s' "$CCV_FLAT" | grep -qiE 'wait for the user.s decision' && echo pass || echo 'composite-validation.md never asks for the approve/defer decision it then acts on')"

  check "APPROVE: the decision is recorded before any directory is created" \
    "$(printf '%s' "$CCV_FLAT" | grep -q 'Write the decision to the parent .state.md. before creating any directory' && echo pass || echo 'composite-validation.md does not record the approve/defer decision before creating fix siblings, so a re-run cannot tell what was already decided')"

  check "APPROVE: an autonomous caller has a declared rule instead of a stop" \
    "$(printf '%s' "$CCV_FLAT" | grep -q 'Approve every .critical. and .important. failure' && echo pass || echo 'composite-validation.md adds a user prompt with no autonomous branch — /spec-run reaches it through /atomic-validation-close and would stop undeclared')"

  check "APPROVE: the recorded decision section is compression-protected" \
    "$(awk '/^## Protected Sections Contract/,/^## Multi-Phase Spec Rules/' rules/contract-state-files.md 2>/dev/null | grep -qF '## Integration Issues' && echo pass || echo 'contract-state-files Protected Sections Contract does not protect ## Integration Issues (T-XX) — /compress-state may delete the approve/defer decision before the D8 step reads it')"

  check "APPROVE: the workflow still refuses to auto-advance after creating siblings" \
    "$(grep -q '\*\*Stop. Do not auto-advance.\*\*' "$CCV" 2>/dev/null && echo pass || echo 'composite-validation.md lost its closing Stop — an approval gate that then auto-advances defeats the point')"
fi

# ── Summary ──────────────────────────────────────────────────────────


# ── Group 43: the quick tier can finish Discovery and Execution ───────
# Group 30 proved the quick tier reaches the END of Validation. It could not reach the end of
# the two phases before it: /pd-finalize stopped on a missing ## Solution Design (never written
# on the quick tier) and /pe-finalize stopped on a missing ## Execution Report (/pe-execute
# never runs on the quick tier). Both are the same shape as the pv-finalize dead-end: a Guard
# that hard-requires an artifact its own tier skips. Every phase-final workflow the quick tier
# reaches needs an explicit exception, not an inference.
PDF_FLAT="$(tr '\n' ' ' < workflows/discovery-finalize.md 2>/dev/null | tr -s ' ' || true)"
check "QUICK: pd-finalize does not require ## Solution Design on the quick tier" \
  "$(printf '%s' "$PDF_FLAT" | grep -qE 'Exception — .flow: quick' && echo pass || echo 'discovery-finalize.md Guard stops when ## Solution Design → ### Decision is missing — the quick tier never writes it, so Discovery can never be marked complete')"

check "QUICK: pd-finalize verifies the quick contract instead" \
  "$(grep -q '## Contract (quick)' workflows/discovery-finalize.md 2>/dev/null && echo pass || echo 'discovery-finalize.md skips the ## Solution Design check on the quick tier but verifies nothing in its place — a quick task could reach discovery: complete with no contract at all')"

check "QUICK: pd-finalize skips the per-subtask verification that has no subtasks" \
  "$(printf '%s' "$PDF_FLAT" | grep -qE 'skip steps 1, 2 and 4b' && echo pass || echo 'discovery-finalize.md still runs its plan.md and per-T-XX verification on the quick tier, which has neither a plan.md nor a T-XX directory')"

check "QUICK: pd-finalize does not archive on the quick tier" \
  "$(printf '%s' "$PDF_FLAT" | grep -qE '.flow: quick. — skip this step' && echo pass || echo 'discovery-finalize.md invokes /discovery-archive on the quick tier, although quick-flow lists discovery-archive among the steps that tier skips and there are no Variants or Rejected sections to archive')"

PEF_FLAT="$(tr '\n' ' ' < workflows/execution-finalize.md 2>/dev/null | tr -s ' ' || true)"
check "QUICK: pe-finalize does not require ## Execution Report on the quick tier" \
  "$(printf '%s' "$PEF_FLAT" | grep -qE 'If .flow: quick., there are no T-XX' && echo pass || echo 'execution-finalize.md stops when ## Execution Report is missing — /execution-execute never runs on the quick tier, so execution can never be marked complete')"

check "QUICK: pe-finalize reads the quick GREEN record in its place" \
  "$(grep -q '## TDD (quick)' workflows/execution-finalize.md 2>/dev/null && echo pass || echo 'execution-finalize.md skips the ## Execution Report read on the quick tier but reads no substitute — nothing then verifies the quick task ever reached GREEN')"

# Every phase-final workflow the quick tier reaches must name the tier at all.
for f in workflows/discovery-finalize.md workflows/execution-finalize.md workflows/validation-finalize.md; do
  check "QUICK: $(basename $f) names the quick tier" \
    "$(grep -q 'flow: quick' "$f" 2>/dev/null && echo pass || echo "$f never mentions flow: quick, so a quick task hits a Guard written for artifacts only the full tier produces")"
done

# ── Group 44: Execution finalization preserves the composite stop ─
check "PIPE: the stop pe-finalize declares still exists in pe-finalize" \
  "$(printf '%s' "$PEF_FLAT" | grep -q 'integration-validation: failed' && echo pass || echo 'execution-finalize.md no longer carries the composite integration-validation: failed stop')"


# ── Group 45: composite validation obeys the shared-file discipline ───
# /pav-close step 5 reaches /phase-composite-validation from inside the Validator sub-agent,
# and that workflow writes plan.md, the [composite] block, ## Integration Issues (T-XX), and a
# whole D8 sibling directory. contract-orchestration forbids all of it and claimed its table covered
# "every such case in the pipeline today" — the claim was false and the workflow had no
# orchestrated-mode route. Group 36's loop now covers it; these assert the pair of statements
# that make the route implementable.
CCV_FLAT="$(tr '\n' ' ' < workflows/composite-validation.md 2>/dev/null | tr -s ' ' || true)"
check "SHARED: phase-composite-validation names its orchestrated-mode behaviour" \
  "$(printf '%s' "$CCV_FLAT" | grep -q 'Orchestrated mode (./spec-run.) — do not write the shared files' && echo pass || echo 'composite-validation.md does not say what to do under /spec-run, where the Validator reaches it and where writing plan.md, the composite block, and a D8 sibling is forbidden')"

check "SHARED: the D8 sibling creation is routed as a delta in orchestrated mode" \
  "$(printf '%s' "$CCV_FLAT" | grep -q 'In orchestrated mode this whole step is returned as a delta' && echo pass || echo 'composite-validation.md step 3 creates a directory and plan.md rows with no orchestrated-mode route — a sub-agent would be instructed to do what shared-file discipline forbids')"

check "SHARED: orchestration names phase-composite-validation in the delta-return table" \
  "$(printf '%s' "$DELTA_CLAUSE" | grep -q 'composite-validation' && echo pass || echo 'rules/contract-orchestration.md ## Shared-file discipline does not list /composite-validation, although the Validator reaches it and it writes four shared artifacts — the table claims to cover every such case')"

check "SHARED: the composite block is excluded from the own-progress-block carve-out" \
  "$(tr '\n' ' ' < rules/contract-orchestration-state.md 2>/dev/null | tr -s ' ' | grep -q 'composite.s rollup row is not' && echo pass || echo 'contract-orchestration no longer states that a composite rollup row is not any single sub-agent own row — the carve-out would then appear to license the Validator writing it')"

# ── Group 46: the spec file has controlled completion and reconciliation writes ───────────
# contract-state-files calls the spec immutable and says "Do NOT edit the spec file directly",
# while /pv-finalize step 2.5 prepends completion frontmatter to it. Either the write is a
# named carve-out or the two files contradict each other; a reader cannot obey both.
WFR_FLAT="$(tr '\n' ' ' < rules/contract-task-description.md 2>/dev/null | tr -s ' ' || true)"
SPEC_WRITER="$(grep -q 'Mark spec as complete' workflows/validation-finalize.md 2>/dev/null && echo yes || echo no)"
check "SPEC: the completion-marker write is a named carve-out from immutability" \
  "$([ "$SPEC_WRITER" = no ] && echo pass || (printf '%s' "$WFR_FLAT" | grep -q 'completion marker, not a change to the task statement' && echo pass || echo 'validation-finalize step 2.5 writes to the spec file while contract-state-files calls the spec immutable and forbids editing it directly, with no carve-out naming the completion marker'))"

check "SPEC: active-work amendments preserve the source spec outside controlled exceptions" \
  "$(printf '%s' "$WFR_FLAT" | grep -q 'Do NOT edit the spec file directly. (The completion frontmatter written by ./validation-finalize. step 2.5 is not an amendment' && echo pass || echo 'contract-state-files Amendment procedure no longer scopes its prohibition against the one write validation-finalize performs')"

check "SPEC: content changes still go to state.md, not the spec" \
  "$(printf '%s' "$WFR_FLAT" | grep -q 'Add a .### Description Amendments. section to the task-level .state.md' && echo pass || echo 'contract-state-files no longer routes spec content changes into state.md — the carve-out for the completion marker would then read as general permission to edit specs')"

# ── Group 47: the ADR index Status column has one vocabulary ──────────
# Group 32 fixed the column ORDER. The Status VALUE still had two spellings: the onboarding
# seed wrote "accepted", pv-finalize appends "Accepted". One column, one vocabulary.
ADR_STATUS_BAD="$(grep -rnE '^\|[^|]*\|[^|]*\| *accepted *\|' workflows/ templates/ 2>/dev/null || true)"
check "ADR: no index row uses the lowercase Status value" \
  "$([ -z "$ADR_STATUS_BAD" ] && echo pass || echo "an ADR index row writes Status as lowercase 'accepted' while /validation-finalize appends 'Accepted' — one column cannot carry two vocabularies: $(printf '%s' "$ADR_STATUS_BAD" | head -2 | tr '\n' ' ')")"

check "ADR: pv-finalize still writes the canonical Status value" \
  "$(grep -qE '\| NNNN \| .+ \| Accepted \|' workflows/validation-finalize.md 2>/dev/null && echo pass || echo 'validation-finalize.md no longer appends Accepted as the ADR index Status value that the seeded index and onboarding row are aligned to')"

# ── Group 48: Slice grouping is read from plan.md, not description.md ─
# pd-decompose told the Type 3 path to set a `Slice` field inside each leaf's ## Context. The
# six-section description.md template defines no such field, pd-finalize does not verify one,
# and nothing reads it — the grouping is carried by the plan.md Slice column, which IS
# protected. An instruction to write a field no reader reads is a silent no-op.
check "SLICE: pd-decompose does not write a Slice field into description.md" \
  "$(grep -qE 'Set .Slice. field to the capability name in each leaf.s .## Context' workflows/discovery-decompose.md 2>/dev/null && echo 'discovery-decompose.md writes a Slice field into ## Context, which is not one of the six sections, is not verified by discovery-finalize, and is read by nothing — the grouping lives in the plan.md Slice column' || echo pass)"

check "SLICE: pd-decompose records the capability in the plan.md Slice column" \
  "$(tr '\n' ' ' < workflows/discovery-decompose.md 2>/dev/null | tr -s ' ' | grep -q 'Record the capability name in the .Slice. \*\*column\*\*' && echo pass || echo 'discovery-decompose.md no longer says where the Type 3 capability name is recorded — the Slice column would be left empty while the Protected Sections Contract protects its values')"

check "SLICE: the Slice column is still protected in workflow-reference" \
  "$(grep -qE '^- .Slice. column values' rules/contract-spec-phases.md 2>/dev/null && echo pass || echo 'contract-state-files Protected Sections Contract no longer protects the Slice column values that discovery-decompose writes')"

# ── Group 41: run log — the store, the helper, and the five writers ───
# The log is the only structured evidence about the pipelines themselves. A pipeline that
# claims to log but names no helper call writes nothing, and the gap is invisible until a
# retro comes up empty.

check "LOG: rules/run-log.md exists" \
  "$([ -f rules/contract-run-log.md ] && echo pass || echo 'rules/contract-run-log.md not found')"

check "LOG: rules/run-log.md is always_on" \
  "$(rule_loads_always rules/contract-run-log.md && echo pass || echo 'rules/contract-run-log.md must declare load: always in its front matter')"

check "LOG: scripts/log-step.sh exists and is executable" \
  "$([ -x scripts/log-step.sh ] && echo pass || echo 'scripts/log-step.sh is missing or not executable — every logging instruction in the pipelines is then unrunnable')"

# The never-blocks rule is the one property that makes logging safe to add everywhere.
check "LOG: scripts/log-step.sh never fails its caller" \
  "$(grep -qE 'die\(\).*exit 0' scripts/log-step.sh 2>/dev/null && echo pass || echo 'scripts/log-step.sh die() no longer exits 0 — a logging failure could then abort a pipeline step')"

check "LOG: run-log states that logging never blocks a run" \
  "$(grep -qi 'never blocks' rules/contract-run-log.md 2>/dev/null && echo pass || echo 'rules/contract-run-log.md no longer carries the never-blocks rule, which is the precondition for logging from inside every pipeline')"

check "LOG: run-log forbids model-written log lines" \
  "$(grep -qi 'never hand-write' rules/procedure-run-log.md 2>/dev/null && echo pass || echo 'rules/procedure-run-log.md no longer forbids hand-written log lines — durations would become model guesses and the metrics store worthless')"

check "LOG: run-log names the three helper calls" \
  "$(for c in run-start step run-end; do grep -q "scripts/log-step.sh $c" rules/procedure-run-log.md || exit 1; done && echo pass || echo 'rules/procedure-run-log.md does not document all three of run-start / step / run-end')"

for wf in spec-run discovery execution validation; do
  check "LOG: $wf declares its run logging" \
    "$(grep -q '## Run Logging' "workflows/$wf.md" 2>/dev/null && echo pass || echo "workflows/$wf.md has no ## Run Logging section, although run-log names it as a producer")"
  check "LOG: $wf opens the run through the helper" \
    "$(grep -q 'scripts/log-step.sh run-start' "workflows/$wf.md" 2>/dev/null && echo pass || echo "workflows/$wf.md never calls scripts/log-step.sh run-start — nothing would be logged")"
  check "LOG: $wf names its pipeline correctly in run-start" \
    "$(grep -q -- "--pipeline $wf" "workflows/$wf.md" 2>/dev/null && echo pass || echo "workflows/$wf.md passes a --pipeline value that is not '$wf'; /retro groups by that field")"
done

# The Orchestrator owns shared files; a sub-agent calling the helper breaks that discipline.
check "LOG: spec-run keeps log calls with the Orchestrator" \
  "$(tr '\n' ' ' < workflows/spec-run.md 2>/dev/null | tr -s ' ' | grep -qi 'sub-agent never calls' && echo pass || echo 'spec-run.md does not reserve scripts/log-step.sh for the Orchestrator, contradicting the shared-file discipline in contract-orchestration')"

check "LOG: retro is the only declared reader" \
  "$(grep -qi 'sole reader is .\?/retro' rules/contract-run-log.md 2>/dev/null && echo pass || echo 'rules/contract-run-log.md no longer states that /retro is the only reader — a pipeline reading its own telemetry mid-run would make behaviour depend on history')"

check "LOG: retro workflow exists" \
  "$([ -f workflows/retro.md ] && echo pass || echo 'workflows/retro.md not found, although run-log names it as the consumer')"

# ── Group 42: task-artifact validator is reachable from the phases ────
check "TASKVAL: scripts/validate-task.sh exists and is executable" \
  "$([ -x scripts/validate-task.sh ] && echo pass || echo 'scripts/validate-task.sh is missing or not executable')"

for wf in discovery-finalize execution-finalize; do
  check "TASKVAL: $wf runs the artifact conformance check" \
    "$(grep -q 'scripts/validate-task.sh' "workflows/$wf.md" 2>/dev/null && echo pass || echo "workflows/$wf.md does not run scripts/validate-task.sh, so nothing checks that the artifacts the phase just wrote conform")"
done

check "TASKVAL: the validator accepts the full atomic-tests vocabulary" \
  "$(for v in not-started red pinned green n-a failed; do grep -q "$v" scripts/validate-task.sh || exit 1; done && echo pass || echo 'scripts/validate-task.sh does not accept every atomic-tests value defined in contract-phases — a legal status would be reported as a contract failure')"

# ── Group 43: spec reconciliation has a writer and a caller ───────────
check "SPECSYNC: spec-sync workflow exists" \
  "$([ -f workflows/spec-sync.md ] && echo pass || echo 'workflows/spec-sync.md not found')"

check "SPECSYNC: pv-finalize invokes it" \
  "$(grep -qE 'Run ./spec-sync <task-directory>.' workflows/validation-finalize.md 2>/dev/null && echo pass || echo 'validation-finalize.md carries no /spec-sync invocation line, although spec-sync documents itself as being called from there — a doc promise the workflow does not keep. A mention in prose is not a call.')"

check "SPECSYNC: it refuses to weaken a failed acceptance criterion" \
  "$(grep -qi 'failed criterion is a defect' workflows/spec-sync.md 2>/dev/null && echo pass || echo 'spec-sync.md no longer forbids rewriting a failed Acceptance Criterion — the exact abuse spec immutability existed to prevent')"

check "SPECSYNC: spec immutability during a task is still stated" \
  "$(grep -qi 'immutable' rules/contract-task-description.md 2>/dev/null && echo pass || echo 'contract-state-files no longer states that the spec is immutable, which is the rule spec-sync deliberately does not weaken')"

# ── Group 44: ADR — one schema, two writers, no duplicate records ─────
check "ADRNEW: adr-new workflow exists" \
  "$([ -f workflows/adr-new.md ] && echo pass || echo 'workflows/adr-new.md not found')"

check "ADRNEW: it defers to pv-finalize for the schema" \
  "$(grep -q 'validation-finalize' workflows/adr-new.md 2>/dev/null && echo pass || echo 'adr-new.md does not point at validation-finalize for the ADR template and index schema — a second schema would corrupt the index')"

check "ADRNEW: pd-design records the decision when it is made" \
  "$(grep -q 'adr-new' workflows/discovery-design.md 2>/dev/null && echo pass || echo 'discovery-design.md does not call /adr-new, so an architectural decision is lost whenever the task does not reach validation-finalize')"

check "ADRNEW: pv-finalize promotes a provisional ADR instead of duplicating it" \
  "$(grep -qi 'provisional' workflows/validation-finalize.md 2>/dev/null && echo pass || echo 'validation-finalize.md does not check for a provisional ADR before allocating a new number — a task would end with two ADRs describing one decision')"

# ── Group 45: characterization mode is complete end to end ───────────
# A new atomic-tests value is only safe if every reader knows it. A writer without readers
# leaves a status that later steps treat as unrecognised.
check "CHAR: tdd defines characterization mode" \
  "$(grep -q '## Characterization mode' rules/contract-tdd-characterization.md 2>/dev/null && echo pass || echo 'rules/contract-tdd-characterization.md has no characterization mode section, although atomic-execution-tests offers --characterize')"

check "CHAR: pae-tests accepts --characterize" \
  "$(grep -q -- '--characterize' workflows/atomic-execution-tests.md 2>/dev/null && echo pass || echo 'atomic-execution-tests.md does not accept --characterize')"

check "CHAR: pae-tests verifies the three admission conditions" \
  "$(grep -qi 'admission check' workflows/atomic-execution-tests.md 2>/dev/null && echo pass || echo 'atomic-execution-tests.md does not gate --characterize on the three conditions in tdd — the mode would become a softer path around RED')"

# Anchored on each reader's actual handling, not on the word: a stray mention elsewhere in
# the file used to satisfy a bare substring check while the handling itself was gone.
check "CHAR: workflow-globals lists pinned in the atomic-tests vocabulary" \
  "$(grep -qE 'Status values for .atomic-tests.:.*[|] .pinned. [|]' rules/contract-phases.md 2>/dev/null && echo pass || echo 'contract-phases atomic-tests vocabulary line does not list pinned — the status atomic-execution-tests writes would be undefined')"

check "CHAR: workflow-reference lists pinned in the atomic-tests vocabulary" \
  "$(grep -qE 'Status values for .atomic-tests.:.*[|] .pinned. [|]' rules/contract-state-progress.md 2>/dev/null && echo pass || echo 'contract-state-files atomic-tests vocabulary line does not list pinned')"

check "CHAR: workflow-reference translates pinned to a plan.md status" \
  "$(grep -qE '^[|] .red. / .pinned. / .n-a.' rules/contract-state-progress.md 2>/dev/null && echo pass || echo 'the Status Translation Table has no row covering pinned — atomic-execution-finalize could not map it to a plan.md status')"

check "CHAR: pae-implement gates on pinned" \
  "$(grep -qE '^ +- .pinned. . characterization mode' workflows/atomic-execution-implement.md 2>/dev/null && echo pass || echo 'atomic-execution-implement TDD gate has no pinned branch — a characterized subtask would hit the not-started stop and never be implementable')"

check "CHAR: pae-implement turns the GREEN check into a preservation check" \
  "$(tr '\n' ' ' < workflows/atomic-execution-implement.md 2>/dev/null | tr -s ' ' | grep -qi 'preservation check' && echo pass || echo 'atomic-execution-implement does not redefine the GREEN check for pinned, so nothing verifies the pinned set still passes after the change')"

check "CHAR: pav-check handles a subtask arriving still pinned" \
  "$(tr '\n' ' ' < workflows/atomic-validation-check.md 2>/dev/null | tr -s ' ' | grep -qE '.pinned. reaching validation' && echo pass || echo 'atomic-validation-check has no branch for a subtask still marked pinned at validation — an unfinished characterized change would pass unnoticed')"

check "CHAR: a pinned test that turns red blames the change, not the test" \
  "$(grep -qi 'defect in the change' rules/contract-tdd-characterization.md 2>/dev/null && echo pass || echo 'rules/contract-tdd-characterization.md no longer states that a failing pinned test is a defect in the change — editing the test would become the path of least resistance')"

# ── Group 46: context pack is a cache with a freshness precondition ───
check "CTXPACK: context-pack workflow exists" \
  "$([ -f workflows/context-pack.md ] && echo pass || echo 'workflows/context-pack.md not found')"

check "CTXPACK: workflow-globals permits the substitution only when fresh" \
  "$(grep -qi 'confirmed the pack fresh' rules/contract-workflow-context.md 2>/dev/null && echo pass || echo 'contract-phases allows reading the context pack without requiring a freshness check — a stale pack would let an agent work against a superseded principle')"

check "CTXPACK: the pack carries a manifest" \
  "$(grep -q 'manifest' workflows/context-pack.md 2>/dev/null && echo pass || echo 'context-pack.md writes no manifest, so freshness cannot be verified by any reader')"

check "CTXPACK: conditional loads stay out of the pack" \
  "$(grep -q 'integrations.md' workflows/context-pack.md 2>/dev/null && grep -qi 'Never packed' workflows/context-pack.md 2>/dev/null && echo pass || echo 'context-pack.md does not exclude the conditional loads, which would reintroduce the per-step cost the pack exists to remove')"

# ── Group 47: bugfix stays inside the gates it claims to honour ───────
check "BUGFIX: bugfix workflow exists" \
  "$([ -f workflows/bugfix.md ] && echo pass || echo 'workflows/bugfix.md not found')"

check "BUGFIX: it runs the four quick-flow gate conditions" \
  "$(grep -qi 'quick-flow' workflows/bugfix.md 2>/dev/null && grep -qF 'verdict: quick | full' workflows/bugfix.md 2>/dev/null && echo pass || echo 'bugfix.md does not evaluate and record the quick-flow gate, so a shipped-behaviour change could take the light path')"

check "BUGFIX: it hands over to the full path when the gate says full" \
  "$(tr '\n' ' ' < workflows/bugfix.md 2>/dev/null | tr -s ' ' | grep -qi 'stops\*\* and hands over' && echo pass || echo 'bugfix.md does not stop and hand over when the quick gate returns full')"

check "BUGFIX: reproduction precedes the fix" \
  "$(grep -qi 'No fix is written before the defect is reproduced' workflows/bugfix.md 2>/dev/null && echo pass || echo 'bugfix.md no longer requires reproduction before the fix, which is the step that separates it from an ad-hoc change')"

check "BUGFIX: the reproduction becomes the failing test" \
  "$(tr '\n' ' ' < workflows/bugfix.md 2>/dev/null | tr -s ' ' | grep -qi 'reproduction \*is\* the RED test' && echo pass || echo 'bugfix.md does not turn the reproduction into a RED test, so the fix would be unverified and unguarded against regression')"

# ── Group 49: tool-managed receipts and the state tool vocabulary ────
# The state tool enforces the status vocabularies through its own constants. A value added
# to an anchored line but not to the tool, or the reverse, would make the tool refuse a legal
# status or accept an undefined one, so values and their order are compared, not mentions.
state_tool_vocabulary_matches_rules() {
  python3 -B - <<'PYSTATEVOCABULARY'
import ast
import re
import sys
from pathlib import Path

anchors = (
    ("ATOMIC_STATUS_VALUES", "Status values for atomic-execution / atomic-validation:"),
    ("ATOMIC_TESTS_VALUES", "Status values for `atomic-tests`:"),
    ("ROLLUP_VALUES", "Status values for `rollup`:"),
    ("INTEGRATION_VALIDATION_VALUES", "Status values for `integration-validation`:"),
)
rule_lines = Path("rules/contract-phases.md").read_text(encoding="utf-8").splitlines()
tool = ast.parse(Path("scripts/state-tool.py").read_text(encoding="utf-8"))
problems = []
for name, anchor in anchors:
    lines = [line for line in rule_lines if line.startswith(anchor)]
    assignments = [node for node in tool.body if isinstance(node, ast.Assign)
                   and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name)
                   and node.targets[0].id == name]
    if len(lines) != 1 or len(assignments) != 1:
        problems.append(f"{name}: expected one anchored line and one module-level assignment")
        continue
    expected = tuple(re.findall(r"`([a-z-]+)`", lines[0][len(anchor):]))
    try:
        actual = ast.literal_eval(assignments[0].value)
    except (ValueError, TypeError, SyntaxError):
        actual = None
    if actual != expected:
        problems.append(f"{name} is {actual!r}; its anchored line lists {expected!r}")
# A constant is bound once: by the plain module-level assignment compared above. Any other
# static binding of its name would let the tool run with values the comparison never saw.
names = [name for name, _ in anchors]
sole = {}
for node in tool.body:
    if (isinstance(node, ast.Assign) and len(node.targets) == 1
            and isinstance(node.targets[0], ast.Name) and node.targets[0].id in names):
        sole.setdefault(node.targets[0].id, node.targets[0])
outside = []
for node in ast.walk(tool):
    if isinstance(node, ast.Name):
        if isinstance(node.ctx, (ast.Store, ast.Del)) and sole.get(node.id, node) is not node:
            outside.append((node.id, node.lineno))
        continue
    if isinstance(node, (ast.Global, ast.Nonlocal)):
        bound = node.names
    elif isinstance(node, (ast.Import, ast.ImportFrom)):
        bound = [alias.asname or alias.name.split(".")[0] for alias in node.names]
    elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef,
                           ast.ExceptHandler, ast.MatchAs, ast.MatchStar)):
        bound = [node.name]
    elif isinstance(node, ast.MatchMapping):
        bound = [node.rest]
    elif isinstance(node, ast.arg):
        bound = [node.arg]
    else:
        continue
    outside.extend((name, node.lineno) for name in bound if name in names)
for name, line in sorted(set(outside), key=lambda item: (names.index(item[0]), item[1])):
    problems.append(f"{name}: bound outside its one module-level assignment (line {line})")
for problem in problems:
    print(problem, file=sys.stderr)
sys.exit(1 if problems else 0)
PYSTATEVOCABULARY
}

check "RECEIPTS: workflow-globals defines state_receipts: on one anchored line and keeps blocks without it valid" \
  "$([ "$(grep -cxF 'Tool-managed field state_receipts: <operation_id>#<16-hex digest>, … — at most 20 entries, oldest first; written only by scripts/state-tool.py; never edited or removed by hand or by /compress-state.' rules/contract-phases.md 2>/dev/null)" = 1 ] && grep -qF 'a block without a `state_receipts:` line is valid' rules/contract-phases.md 2>/dev/null && echo pass || echo 'contract-phases.md must define state_receipts: on exactly one anchored line and state that a block without it is valid — otherwise the tool-managed field has no canonical definition')"

check "RECEIPTS: the Protected Sections Contract protects state_receipts: lines" \
  "$(awk '/^## Protected Sections Contract/,/^## Multi-Phase Spec Rules/' rules/contract-state-files.md 2>/dev/null | grep -qE '^- `state_receipts:` lines' && echo pass || echo 'contract-state-files.md Protected Sections Contract does not protect state_receipts: lines — /compress-state could drop the receipts that make a repeated state-tool write idempotent')"

check "RECEIPTS: the state tool vocabulary constants equal the anchored status lines" \
  "$(state_tool_vocabulary_matches_rules && echo pass || echo 'scripts/state-tool.py vocabulary constants must list the values of their anchored lines in rules/contract-phases.md, in the same order')"

# ── Script path portability smoke checks ────────────────────────────
test_shell_paths_public_defaults_pass_syntax() {
  local script
  for script in scripts/sync.sh scripts/log-step.sh scripts/setup-new-project.sh scripts/setup-umbrella.sh scripts/setup-all-repos.sh scripts/link-skills.sh scripts/validate-contracts.sh scripts/validate-task.sh; do
    bash -n "$script" || return 1
    if grep -nE '(/|~/|\$HOME/)Documents/projects/' "$script"; then
      echo "$script contains a machine-specific source path"
      return 1
    fi
  done
}

test_shell_paths_relocated_checkout_preserves_overrides() (
  local fixture source_tree alternate script mode target selected output status preflight bad=0
  fixture="$(mktemp -d "${TMPDIR:-/tmp}/script-paths.XXXXXX")" || return 1
  trap 'rm -rf "$fixture"' EXIT
  export XDG_CONFIG_HOME="$fixture/config" XDG_STATE_HOME="$fixture/state"
  source_tree="$fixture/checkout with spaces"
  alternate="$fixture/alternate source"
  mkdir -p "$fixture/home/.claude/skills/example" "$fixture/work"
  for selected in "$source_tree" "$alternate"; do
    mkdir -p "$selected"/{workflows,rules,principles,scripts,templates/.ai,templates/.ai-umbrella}
    cp scripts/sync.sh scripts/log-step.sh scripts/setup-new-project.sh scripts/setup-umbrella.sh scripts/setup-all-repos.sh scripts/link-skills.sh "$selected/scripts/"
    cp scripts/deploy-skills.py scripts/report-legacy-artifacts.sh scripts/physical-tmpdir.sh scripts/retired-workflows.txt "$selected/scripts/"
    cp -R harness "$selected/harness"
    printf '%s\n' "$selected" > "$selected/templates/.ai/source-marker"
    printf '%s\n' "$selected" > "$selected/templates/.ai-umbrella/source-marker"
    printf '%s\n' 'Umbrella fixture' > "$selected/templates/.ai-umbrella/README.md"
    cp scripts/install.sh scripts/install*.py scripts/install-retired.json "$selected/scripts/"
    # Fail at the real preflight boundary so sync cannot deploy anything.
    printf '%s\n' 'printf "source=%s\n" "$(cd "$(dirname "$0")/.." && pwd)"' 'exit 9' > "$selected/scripts/validate-contracts.sh"
  done

  for mode in default empty environment flag equals; do
    selected="$source_tree"
    local -a source_env=(-u WORKFLOWS_SOURCE -u AGENTIC_LOG_ROOT -u ORCHESTRAIL_HOME -u ORCHESTRAIL_LOG_ROOT)
    local -a sync_args=()
    case "$mode" in
      empty) source_env+=(ORCHESTRAIL_HOME=) ;;
      environment) source_env+=(ORCHESTRAIL_HOME="$alternate"); selected="$alternate" ;;
      flag) source_env+=(ORCHESTRAIL_HOME="$fixture/missing"); sync_args=(--from "$alternate"); selected="$alternate" ;;
      equals) source_env+=(ORCHESTRAIL_HOME="$fixture/missing"); sync_args=("--from=$alternate"); selected="$alternate" ;;
    esac
    status=0
    output="$(cd "$fixture/work" && env "${source_env[@]}" HOME="$fixture/home" bash "$source_tree/scripts/sync.sh" "${sync_args[@]}" 2>&1)" || status=$?
    preflight="$([ "$status" -eq 1 ] && printf '%s\n' "$output" | grep -Fxq "source=$selected" && echo pass)"
    if [ "$preflight" != pass ]; then
      echo "scripts/sync.sh ($mode): expected selected source to reach failing preflight"
      bad=1
    fi
  done
  if [ -d "$fixture/home/.codeium" ] || [ -d "$fixture/home/.codex" ] || [ -f "$fixture/home/.claude/CLAUDE.md" ]; then
    echo 'scripts/sync.sh crossed the deployment boundary'; bad=1
  fi

  for mode in default empty override; do
    selected="$source_tree/logs"
    local -a log_env=(-u AGENTIC_LOG_ROOT -u ORCHESTRAIL_LOG_ROOT)
    case "$mode" in
      empty) log_env+=(ORCHESTRAIL_LOG_ROOT=) ;;
      override) log_env+=(ORCHESTRAIL_LOG_ROOT="$fixture/custom logs"); selected="$fixture/custom logs" ;;
    esac
    output="$(cd "$fixture/work" && env "${log_env[@]}" HOME="$fixture/home" bash "$source_tree/scripts/log-step.sh" path)"
    if [ "$output" != "$selected" ] || [ -e "$selected" ]; then
      echo "scripts/log-step.sh ($mode): wrong root or read-only path command created a store"; bad=1
    fi
  done

  for script in scripts/setup-new-project.sh scripts/setup-umbrella.sh scripts/setup-all-repos.sh; do
    for mode in default empty override relative; do
      selected="$source_tree"
      local -a setup_env=(-u WORKFLOWS_SOURCE -u ORCHESTRAIL_HOME)
      case "$mode" in
        empty) setup_env+=(ORCHESTRAIL_HOME=) ;;
        override) setup_env+=(ORCHESTRAIL_HOME="$alternate"); selected="$alternate" ;;
        relative) setup_env+=(ORCHESTRAIL_HOME='../../alternate source'); selected="$alternate" ;;
      esac
      target="$fixture/$script $mode"
      mkdir -p "$target"
      if [ "$script" = scripts/setup-all-repos.sh ]; then
        mkdir -p "$target/service with spaces/.git"
      fi
      status=0
      (cd "$target" && env "${setup_env[@]}" HOME="$fixture/home" bash "$source_tree/$script" </dev/null) > "$fixture/setup-output" 2>&1 || status=$?
      if [ "$status" -ne 0 ] || [ "$(cat "$target/.ai/source-marker" 2>/dev/null)" != "$selected" ]; then
        echo "$script ($mode): did not initialize from selected source"; bad=1
      fi
      if [ "$script" = scripts/setup-all-repos.sh ] && [ "$(cat "$target/service with spaces/.ai/source-marker" 2>/dev/null)" != "$selected" ]; then
        echo "$script ($mode): child setup did not use selected source"; bad=1
      fi
      if [ "$script" = scripts/setup-umbrella.sh ]; then
        # Execute the actual suggested command from a child, retaining the caller's overrides.
        local child_command
        child_command="$(sed -n 's/^  cd <service-dir> && //p' "$fixture/setup-output")"
        mkdir -p "$target/service with spaces"
        status=0
        (cd "$target/service with spaces" && env "${setup_env[@]}" HOME="$fixture/home" bash -c "${child_command:-exit 1}" </dev/null) > "$fixture/child-output" 2>&1 || status=$?
        if [ "$status" -ne 0 ] || [ "$(cat "$target/service with spaces/.ai/source-marker" 2>/dev/null)" != "$selected" ]; then
          echo "$script ($mode): suggested child command did not use selected source"; bad=1
        fi
      fi
    done
  done

  # An explicitly selected missing tree must fail instead of seeding from another tree.
  for script in scripts/sync.sh scripts/setup-new-project.sh scripts/setup-umbrella.sh scripts/setup-all-repos.sh; do
    target="$fixture/missing source $script"
    mkdir -p "$target"
    status=0
    (cd "$target" && env -u WORKFLOWS_SOURCE ORCHESTRAIL_HOME="$fixture/missing tree" HOME="$fixture/home" bash "$source_tree/$script" </dev/null) > "$fixture/missing-output" 2>&1 || status=$?
    if [ "$status" -eq 0 ] || [ -e "$target/.ai/source-marker" ]; then
      echo "$script: missing source override did not fail without initialization"; bad=1
    fi
    if [ "$script" = scripts/sync.sh ]; then
      if grep -Fq "source=$source_tree" "$fixture/missing-output"; then
        echo 'scripts/sync.sh: missing source override reached fallback preflight'; bad=1
      fi
      if ! grep -Fq "$fixture/missing tree" "$fixture/missing-output" ||
        ! grep -Eiq 'not found|no such|missing|not a .*tree|cannot|invalid' "$fixture/missing-output"; then
        echo 'scripts/sync.sh: missing source override lacks a source-resolution diagnostic'; bad=1
      fi
    fi
  done

  target="$fixture/skill project"
  mkdir -p "$target/.claude/skills"
  (cd "$target" && env HOME="$fixture/home" bash "$source_tree/scripts/link-skills.sh") > "$fixture/link-output" 2>&1 || bad=1
  if [ ! -L "$target/.claude/skills/example" ] || [ ! -d "$target/.claude/skills/example" ]; then
    echo 'scripts/link-skills.sh: relocated invocation did not link the configured home skills'; bad=1
  fi
  [ "$bad" -eq 0 ]
)

check "test_shell_paths_public_defaults_pass_syntax" \
  "$(test_shell_paths_public_defaults_pass_syntax && echo pass || echo 'shell sources contain private paths or invalid Bash')"
check "test_shell_paths_relocated_checkout_preserves_overrides" \
  "$(test_shell_paths_relocated_checkout_preserves_overrides && echo pass || echo 'relocation or override behavior failed')"

# ── Physical temporary directory at the entry points ────────────────
check "test_physical_tmpdir_validator_fixture_is_physical" \
  "$(python3 "$REPO_ROOT/tests/physical-tmpdir.py" validator-fixture && echo pass || echo 'a validator fixture under a linked TMPDIR ending in / must be physical without //')"
check "test_physical_tmpdir_children_see_normalized_path" \
  "$(python3 "$REPO_ROOT/tests/physical-tmpdir.py" children-normalized && echo pass || echo 'children of run-tests.sh and sync.sh must see the physical TMPDIR without trailing or doubled slashes')"
check "test_physical_tmpdir_unset_stage_uses_resolved_tmp" \
  "$(python3 "$REPO_ROOT/tests/physical-tmpdir.py" unset-stage && echo pass || echo 'with TMPDIR unset or empty, children and the staged XDG_CONFIG_HOME must use the resolved /tmp')"
check "test_physical_tmpdir_unusable_directory_is_refused" \
  "$(python3 "$REPO_ROOT/tests/physical-tmpdir.py" unusable && echo pass || echo 'an unusable TMPDIR must be refused with the documented message and exit code before any result')"

# ── Portability of shipped shell code ───────────────────────────────
check "test_portability_scan_reports_each_banned_form" \
  "$(python3 "$REPO_ROOT/tests/portability-guard.py" banned && echo pass || echo 'each banned form at command position must be reported once as <file>:<line>: <form> with exit 1')"
check "test_portability_scan_accepts_quoted_commented_and_marked_lines" \
  "$(python3 "$REPO_ROOT/tests/portability-guard.py" allowed && echo pass || echo 'quoted, commented, suffixed sed -i and allow-marked lines and files outside the scope must not be reported')"
check "test_portability_scan_tracks_quotes_here_documents_and_wrappers" \
  "$(python3 "$REPO_ROOT/tests/portability-guard.py" edges && echo pass || echo 'here documents, multi-line quotes, substitutions, wrappers and CRLF lines must be scanned at command position only')"
check "test_portability_scan_rejects_unusable_root" \
  "$(python3 "$REPO_ROOT/tests/portability-guard.py" usage && echo pass || echo 'a missing or unreadable root must exit 2 with a message on stderr and nothing on stdout')"
check "PORTABILITY: no GNU-only command in shipped shell code" \
  "$(portability_output="$(python3 -I "$REPO_ROOT/scripts/portability-scan.py" --root "$REPO_ROOT" 2>&1)" && echo pass || printf '%s\n%s' 'shipped shell code uses a GNU-only command without an allow marker:' "$portability_output")"

# ── Validator fixtures without GNU-only tools ───────────────────────
check "test_bounded_run_expiry_kills_the_process_group" \
  "$(python3 "$REPO_ROOT/tests/validator-fixture-portability.py" timeout-expiry && echo pass || echo 'an expired bound must exit 124 within 3 s and leave no process of the run alive')"
check "test_bounded_run_returns_the_child_status" \
  "$(python3 "$REPO_ROOT/tests/validator-fixture-portability.py" timeout-status && echo pass || echo 'a bounded run must return the child status, 128+N for a signalled child, and pass the streams through')"
check "test_bounded_run_rejects_malformed_bounds" \
  "$(python3 "$REPO_ROOT/tests/validator-fixture-portability.py" timeout-usage && echo pass || echo 'a malformed bound or a missing command must exit 2 without running anything')"
check "test_identity_scan_reads_bytes_under_a_utf8_locale" \
  "$(python3 "$REPO_ROOT/tests/validator-fixture-portability.py" identity-locale && echo pass || echo 'the identity scan must count tokens after a 0xFF byte under a UTF-8 locale with system tools')"
check "test_validator_fixtures_avoid_gnu_only_forms" \
  "$(python3 "$REPO_ROOT/tests/validator-fixture-portability.py" source-forms && echo pass || echo 'the validator and the hook timing suite must not call GNU timeout or the GNU stat format option')"

# ── Acceptance cleanup without /proc ────────────────────────────────
check "test_acceptance_cleanup_stops_worker_descendants_without_proc" \
  "$(python3 "$REPO_ROOT/tests/acceptance-cleanup.py" worker-descendants && echo pass || echo 'a worker child and grandchild must end before the next group and the region, with or without /proc')"
check "test_acceptance_cleanup_final_sweep_stops_session_children" \
  "$(python3 "$REPO_ROOT/tests/acceptance-cleanup.py" session-child && echo pass || echo 'a setsid worker child must end after the final sweep and markers must match whole tokens or the run directory prefix')"
check "test_acceptance_cleanup_interrupt_sweep_stops_recorded_groups" \
  "$(python3 "$REPO_ROOT/tests/acceptance-cleanup.py" interrupt-sweep && echo pass || echo 'an interrupt must leave no process of any recorded worker group, with or without /proc')"
check "test_acceptance_cleanup_owns_groups_only_with_the_recorded_leader" \
  "$(python3 "$REPO_ROOT/tests/acceptance-cleanup.py" recorded-groups && echo pass || echo 'a recorded group must be owned only while its leader is absent or has the recorded start identity')"
check "test_acceptance_cleanup_warns_once_without_a_process_table" \
  "$(python3 "$REPO_ROOT/tests/acceptance-cleanup.py" unavailable && echo pass || echo 'cleanup without /proc and a working ps must print one warning line and no traceback')"

# ── Result timings without /proc/uptime ─────────────────────────────
check "test_result_timing_check_duration_without_uptime_source" \
  "$(python3 "$REPO_ROOT/tests/result-timing.py" result-duration && echo pass || echo 'a result that follows 1 s of sleep must report time_ms of at least 900 with or without /proc/uptime')"
check "test_result_timing_worker_duration_without_uptime_source" \
  "$(python3 "$REPO_ROOT/tests/result-timing.py" group-duration && echo pass || echo 'a worker group that sleeps 1 s must record a duration of at least 900 ms with or without /proc/uptime')"
check "test_result_timing_fallback_clock_reads_comma_and_short_fractions" \
  "$(python3 "$REPO_ROOT/tests/result-timing.py" clock-values && echo pass || echo 'the fallback clock must read a decimal comma and fractions shorter than microseconds, and refuse malformed values')"
check "test_result_timing_stays_disabled_unless_requested" \
  "$(python3 "$REPO_ROOT/tests/result-timing.py" disabled && echo pass || echo 'no time_ms line may appear unless ORCHESTRAIL_TEST_TIMINGS is 1 and a clock can be read')"

test_runtime_instructions_public_configuration_uses_orchestrail() {
  local file bad=0
  local -a helper_docs=(rules/contract-run-log.md workflows/discovery.md workflows/execution.md
    workflows/validation.md workflows/spec-run.md
    workflows/discovery-finalize.md workflows/execution-finalize.md .ai/principles/coding.md docs/USAGE.md)
  for file in "${helper_docs[@]}" .ai/context/environment.md; do
    if ! grep -Fq 'ORCHESTRAIL_HOME' "$file"; then
      echo "$file: missing public source-root variable"; bad=1
    fi
  done
  for file in rules/contract-run-log.md workflows/retro.md .ai/context/environment.md .ai/principles/coding.md; do
    if ! grep -Fq 'ORCHESTRAIL_LOG_ROOT' "$file"; then
      echo "$file: missing public log-root variable"; bad=1
    fi
  done
  for file in "${helper_docs[@]}" workflows/retro.md .ai/context/environment.md .ai/context/runbook.md; do
    if grep -nE 'WORKFLOWS_SOURCE|AGENTIC_LOG_ROOT|(~|\$HOME)/\.config/agentic[_-]workflows/' "$file"; then
      echo "$file: obsolete runtime configuration remains"; bad=1
    fi
  done
  if ! grep -Fq '~/.config/orchestrail/' .ai/context/environment.md; then
    echo 'Environment instructions omit the public configuration root'; bad=1
  fi
  [ "$bad" -eq 0 ]
}

check "test_runtime_instructions_public_configuration_uses_orchestrail" \
  "$(test_runtime_instructions_public_configuration_uses_orchestrail && echo pass || echo 'public runtime variables and configuration instructions are incomplete')"

# ── Public examples ─────────────────────────────────────────────────

test_public_examples_umbrella_uses_neutral_services() {
  local file required bad=0
  for file in docs/USAGE.md templates/.ai-umbrella/README.md; do
    for required in acme-platform/ service-api service-worker service-frontend infra; do
      if ! grep -Fq -- "$required" "$file"; then
        echo "$file: missing neutral umbrella entry $required"
        bad=1
      fi
    done
  done
  for required in '~/projects/acme-platform' ; do
    if ! grep -Fq -- "$required" docs/USAGE.md; then
      echo 'docs/USAGE.md: missing neutral umbrella setup path'; bad=1
    fi
  done
  if ! grep -Fq -- '/retro --project ~/projects/acme-platform' workflows/retro.md; then
    echo 'workflows/retro.md: missing neutral project filter example'; bad=1
  fi
  [ "$bad" -eq 0 ]
}

test_public_examples_quick_gate_preserves_fictional_outcomes() {
  local rejected accepted required bad=0
  rejected="$(sed -n '/^## Worked example A /,/^## Worked example B /p' rules/contract-quick-flow.md)"
  accepted="$(sed -n '/^## Worked example B /,$p' rules/contract-quick-flow.md)"
  for required in 'fictional' 'export_builder.py' 'export_cache.py' 'export_view.tsx' 'tests/test_export_builder.py' 'Condition 1' '**FAIL**' 'Condition 2' 'Condition 3' 'flow: full'; do
    if ! printf '%s\n' "$rejected" | grep -Fq -- "$required"; then
      echo "Rejected example: missing $required"; bad=1
    fi
  done
  for required in 'fictional' 'queue_diagnostics.py' 'INFO' 'DEBUG' 'one file' 'flow: quick' 'level: none'; do
    if ! printf '%s\n' "$accepted" | grep -Fq -- "$required"; then
      echo "Accepted example: missing $required"; bad=1
    fi
  done
  if printf '%s\n' "$accepted" | grep -Eiq 'invoice|IPN|[1-5][0-9]{2}'; then
    echo 'Accepted example retains private payment-system details'; bad=1
  fi
  [ "$bad" -eq 0 ]
}

test_public_examples_scoped_documents_exclude_private_tokens() {
  local file status bad=0 pattern_file pattern_status=0
  local -a files=(rules/contract-quick-flow.md rules/contract-tdd.md rules/contract-state-files.md workflows/retro.md)
  pattern_file="$(hygiene_patterns_path)" || pattern_status=$?
  [ "$pattern_status" -eq 0 ] || return "$pattern_status"
  while IFS= read -r -d '' file; do
    files+=("$file")
  done < <(find docs templates -type f -name '*.md' -print0)
  if [ ! -r "$pattern_file" ] || ! grep -qEv '^[[:space:]]*(#|$)' "$pattern_file"; then
    echo 'Public example pattern file is missing, unreadable, or empty'; return 1
  fi
  for file in "${files[@]}"; do
    status=0
    grep -Fiq -f <(sed '/^[[:space:]]*#/d; /^[[:space:]]*$/d' "$pattern_file") -- "$file" || status=$?
    case "$status" in
      0) echo "$file: contains a forbidden public-example token"; bad=1 ;;
      1) ;;
      *) echo "$file: forbidden-token scan failed"; bad=1 ;;
    esac
  done
  for file in docs/analysis/2026-09-16-comparative-analysis.ru.md docs/analysis/2026-09-16-comparative-analysis-tldr.ru.md; do
    if ! grep -Fq 'Redaction legend: Project A, Project B, and Project C are anonymized labels; the mapping is intentionally not recorded.' "$file"; then
      echo "$file: missing English project-redaction legend"; bad=1
    fi
  done
  [ "$bad" -eq 0 ]
}

check "test_public_examples_umbrella_uses_neutral_services" \
  "$(test_public_examples_umbrella_uses_neutral_services && echo pass || echo 'neutral umbrella examples are incomplete')"
check "test_public_examples_quick_gate_preserves_fictional_outcomes" \
  "$(test_public_examples_quick_gate_preserves_fictional_outcomes && echo pass || echo 'fictional quick-gate teaching outcomes are incomplete')"
check "test_public_examples_scoped_documents_exclude_private_tokens" \
  "$(test_public_examples_scoped_documents_exclude_private_tokens && echo pass || { status=$?; if [ "$status" -eq 2 ]; then echo 'skip: no local private hygiene pattern file is configured'; else echo 'scoped public documents require redaction'; fi; })"

# ── Public hygiene smoke checks ─────────────────────────────────────

test_public_hygiene_fixture_scans_fail_closed() (
  local fixture validator repo output status name real_git
  fixture="$(mktemp -d "${TMPDIR:-/tmp}/public-hygiene.XXXXXX")" || return 1
  trap 'rm -rf "$fixture"' EXIT
  unset ORCHESTRAIL_HYGIENE_DENYLIST
  validator="$fixture/runner/scripts/validate-contracts.sh"
  mkdir -p "$fixture/runner"
  git archive HEAD | tar -x -C "$fixture/runner" || return 1
  repo="$fixture/repository with spaces"
  real_git="$(command -v git)" || return 1
  # Omit this smoke group in the copied runner to prevent recursive fixture tests.
  sed '/^# ── Public hygiene smoke checks /,/^# ── End public hygiene smoke checks /d' scripts/validate-contracts.sh > "$validator"
  cp scripts/physical-tmpdir.sh "$fixture/runner/scripts/physical-tmpdir.sh" || return 1
  mkdir -p "$repo/.ai/specs/completed" "$repo/logs" "$repo/nested" "$fixture/bin"
  "$real_git" init -q "$repo" || return 1
  printf '%s\n' 'different-marker' > "$repo/scrub-denylist.txt"
  printf '%s\n' 'forbidden-marker' 'literal.[x]' > "$fixture/private-patterns.txt"
  printf '%s\n' 'FORBIDDEN-MARKER' > "$repo/.ai/specs/completed/00-sensitive-data-scrub.md"
  printf '%s\n' 'Ordinary public content; literalax is allowed.' > "$repo/clean file.md"
  "$real_git" -C "$repo" add -- scrub-denylist.txt .ai/specs/completed/00-sensitive-data-scrub.md "clean file.md" || return 1

  fixture_scan() {
    local expected="$1" label="$2"
    shift 2
    status=0
    output="$(ORCHESTRAIL_HYGIENE_DENYLIST="${ORCHESTRAIL_HYGIENE_DENYLIST:-$fixture/private-patterns.txt}" bash "$validator" --hygiene-only --root "$repo" "$@" 2>&1)" || status=$?
    if { [ "$expected" = pass ] && [ "$status" -ne 0 ]; } || { [ "$expected" = fail ] && [ "$status" -eq 0 ]; }; then
      printf '%s: expected %s, exit %s\n' "$label" "$expected" "$status"
      return 1
    fi
  }

  fixture_scan pass 'clean tree and exact source exception' || return 1
  if output="$(env -u ORCHESTRAIL_HYGIENE_DENYLIST XDG_CONFIG_HOME="$fixture/no-config" \
      bash "$validator" --hygiene-only --root "$repo" 2>&1)"; then
    echo 'Standalone hygiene scan passed without a configured pattern file'; return 1
  fi
  if ! grep -Fq 'Hygiene patterns are not configured' <<< "$output"; then
    echo 'Unconfigured scanner did not fail at the configuration guard'; return 1
  fi
  printf '%s\n' 'different-marker' > "$repo/scrub-denylist.txt"
  printf '%s\n' 'forbidden-marker' 'literal.[x]' > "$fixture/private-patterns.txt"
  printf '%s\n' 'prefix-FoRbIdDeN-MaRkEr-suffix' > "$repo/clean file.md"
  ORCHESTRAIL_HYGIENE_DENYLIST="$fixture/private-patterns.txt" fixture_scan fail 'environment pattern list selected' || return 1
  printf '%s\n' 'Public content' > "$repo/clean file.md"
  ORCHESTRAIL_HYGIENE_DENYLIST="$fixture/private-patterns.txt" fixture_scan pass 'environment pattern list with clean content' || return 1
  printf '%s\n' 'different-marker' > "$repo/scrub-denylist.txt"
  for name in 'clean file.md' 'scrub-denylist.txt' $'line\nbreak.md' '.ai/new context.md' 'logs/tracked.log' 'nested/scrub-denylist.txt' 'nested/00-sensitive-data-scrub.md'; do
    printf '%s\n' 'prefix-FoRbIdDeN-MaRkEr-suffix' > "$repo/$name"
    "$real_git" -C "$repo" add -- "$name" || return 1
    fixture_scan fail "case-insensitive substring in $name" || return 1
    printf '%s\n' 'Public content' > "$repo/$name"
    fixture_scan pass "restored $name" || return 1
  done
  printf '%s\n' 'prefixliteral.[x]suffix' > "$repo/clean file.md"
  fixture_scan fail 'literal punctuation substring' || return 1
  printf '%s\n' 'Public content' > "$repo/clean file.md"
  ln -s 'prefix-FoRbIdDeN-MaRkEr-suffix' "$repo/linked file" || return 1
  "$real_git" -C "$repo" add -- "linked file" || return 1
  fixture_scan fail 'symlink target text contamination' || return 1
  rm "$repo/linked file"
  ln -s 'public-target' "$repo/linked file" || return 1
  fixture_scan pass 'clean dangling symlink target text' || return 1
  printf '%s\n' 'Public content' > "$repo/clean file.md"
  fixture_scan fail 'missing configured list' --denylist "$fixture/missing.txt" || return 1
  printf '%s\n' '# Comments only' '' > "$fixture/empty.txt"
  fixture_scan fail 'empty configured list' --denylist "$fixture/empty.txt" || return 1
  printf '%s\n' 'different-marker' > "$fixture/alternate.txt"
  printf '%s\n' 'DIFFERENT-MARKER' > "$repo/clean file.md"
  fixture_scan fail 'configured list selected' --denylist "$fixture/alternate.txt" || return 1
  printf '%s\n' 'Public content' > "$repo/clean file.md"
  fixture_scan pass 'configured list with clean content' --denylist "$fixture/alternate.txt" || return 1
  # Inject a failed readability check only in the scanner subprocess. Mode 000
  # remains readable to root, so filesystem permissions cannot drive these cases.
  cat > "$fixture/unreadable.bash" <<'EOF'
function [ {
  if [[ $# -eq 3 && $1 == -r && $2 == "${HYGIENE_UNREADABLE:-}" ]]; then
    return 1
  fi
  if [[ $# -eq 4 && $1 == '!' && $2 == -r && $3 == "${HYGIENE_UNREADABLE:-}" ]]; then
    return 0
  fi
  builtin [ "$@"
}
EOF
  BASH_ENV="$fixture/unreadable.bash" HYGIENE_UNREADABLE="$fixture/alternate.txt" \
    fixture_scan fail 'unreadable configured list' --denylist "$fixture/alternate.txt" || return 1
  if ! grep -Fq 'Hygiene pattern file is missing or unreadable' <<< "$output"; then
    echo 'Configured-list fixture did not reach the readability guard'; return 1
  fi
  BASH_ENV="$fixture/unreadable.bash" HYGIENE_UNREADABLE="$repo/clean file.md" \
    fixture_scan fail 'unreadable tracked file' || return 1
  if ! grep -Fq 'Hygiene tracked file is missing or unreadable:' <<< "$output"; then
    echo 'Tracked-file fixture did not reach the readability guard'; return 1
  fi
  : > "$repo/clean file.md"
  fixture_scan pass 'empty tracked file' || return 1
  rm "$repo/clean file.md"
  fixture_scan fail 'missing tracked file' || return 1
  printf '%s\n' 'Public content' > "$repo/clean file.md"
  printf '%s\n' '#!/bin/bash' 'exit 2' > "$fixture/bin/git"
  chmod +x "$fixture/bin/git"
  PATH="$fixture/bin:$PATH" fixture_scan fail 'git enumeration failure' || return 1
  rm "$fixture/bin/git"
  printf '%s\n' '#!/bin/bash' 'exit 2' > "$fixture/bin/grep"
  chmod +x "$fixture/bin/grep"
  PATH="$fixture/bin:$PATH" fixture_scan fail 'scanner failure' || return 1
  rm "$fixture/bin/grep"
  mkdir "$fixture/empty repository"
  "$real_git" init -q "$fixture/empty repository" || return 1
  repo="$fixture/empty repository"
  fixture_scan fail 'no tracked files fail closed' --denylist "$fixture/alternate.txt" || return 1
)

test_public_hygiene_repository_preserves_context_and_local_ignores() {
  if git ls-files --error-unmatch -- scrub-denylist.txt >/dev/null 2>&1; then
    echo 'Private hygiene patterns must not be tracked'; return 1
  fi
  if git check-ignore -q -- .ai/public-context.md; then
    echo 'Repository knowledge base must be eligible for tracking'; return 1
  fi
  local file
  for file in logs/runs/local.jsonl .claude/settings.local.json; do
    if ! git check-ignore -q -- "$file"; then
      echo 'Local logs and machine settings must remain ignored'; return 1
    fi
  done
}

check "test_public_hygiene_fixture_scans_fail_closed" \
  "$(test_public_hygiene_fixture_scans_fail_closed && echo pass || echo 'public-hygiene fixture behavior is incomplete')"
check "test_public_hygiene_repository_preserves_context_and_local_ignores" \
  "$(test_public_hygiene_repository_preserves_context_and_local_ignores && echo pass || echo 'repository context, local ignore policy, and private pattern storage are incomplete')"

# ── End public hygiene smoke checks ─────────────────────────────────

# ── Run-log contract smoke checks ───────────────────────────────────
run_log_contract_smoke() {
  python3 - "$REPO_ROOT" "$1" <<'PYCONTRACTTEST'
from pathlib import Path
import json, os, re, shutil, subprocess, sys, tempfile
root, scenario = Path(sys.argv[1]), sys.argv[2]
with tempfile.TemporaryDirectory(prefix='run-log-contract-') as temporary:
    fixture = Path(temporary)
    (fixture/'scripts').mkdir()
    (fixture/'rules').mkdir()
    for name in ('scripts/log-step.sh', 'scripts/validate-contracts.sh', 'scripts/physical-tmpdir.sh', 'rules/contract-run-log.md'):
        shutil.copy2(root/name, fixture/name)
    helper = fixture/'scripts/log-step.sh'
    rule = fixture/'rules/contract-run-log.md'
    original_helper, original_rule = helper.read_text(), rule.read_text()
    def gate(field=None):
        result = subprocess.run(['bash', str(fixture/'scripts/validate-contracts.sh'),
                                 '--run-log-contract-only'], capture_output=True, text=True)
        output = result.stdout + result.stderr
        if field is None:
            assert result.returncode == 0, output
            assert 'run-log contract' in output.lower(), output
        else:
            assert result.returncode != 0, (field, output)
            assert field in output, (field, output)
    gate()
    exported = subprocess.check_output(['bash',str(helper),'contract'], text=True)
    contract = dict(line.split('=',1) for line in exported.splitlines())
    contract.pop('usage.availability', None)
    contract.pop('usage.registry', None)
    rows = {}
    for line in original_rule.splitlines():
        match = re.fullmatch(r'\| `([^`]+)` \| (.+) \|', line)
        if match:
            try: rows[match[1]] = (line, json.loads(match[2]))
            except json.JSONDecodeError: pass
    assert set(rows) == set(contract), (set(rows),set(contract))
    if scenario == 'tables':
        for heading in ('## Field vocabulary','### Legacy normalization','## Validation and writes',
                        '## Read-only lint'):
            assert heading in original_rule, heading
        for phrase in ('9007199254740991','pinned','unknown','invalid_lines','unavailable',
                       '1.0','1e0','raw:','NEEDS WORKING'):
            assert phrase in original_rule, phrase
    elif scenario == 'mutations':
        # Each run changes every key in the same way; the gate must name each changed key.
        def gate_all(expected):
            result = subprocess.run(['bash', str(fixture/'scripts/validate-contracts.sh'),
                                     '--run-log-contract-only'], capture_output=True, text=True)
            output = result.stdout + result.stderr
            reported = set(re.findall(r'^run-log contract ([^:]+): ', output, re.M))
            assert result.returncode != 0 and reported == set(expected), (set(expected)^reported, output)
        def drifted(items, extra='unexpected'):
            return [items[:-1], items+[extra], [extra]+items[1:], items+[items[0]]]
        for form in range(4):
            changed_rows = {}
            for key, (line, value) in rows.items():
                forms = drifted(value) if isinstance(value, list) else ['', value+'unexpected']
                if form < len(forms):
                    changed_rows[key] = (line, f'| `{key}` | {json.dumps(forms[form])} |')
            text = original_rule
            for line, changed in changed_rows.values():
                text = text.replace(line, changed, 1)
            rule.write_text(text); gate_all(changed_rows)
        text = original_rule
        for line, _ in rows.values():
            text = text.replace(line, line+'\n'+line, 1)
        rule.write_text(text); gate_all(rows)
        # Keep one row under each heading: an empty table would report the heading instead.
        first = [next(key for key, (line, _) in rows.items() if original_rule.index(line) > original_rule.index(heading))
                 for heading in ('### Runtime vocabulary', '### Legacy normalization')]
        for removed in (rows.keys()-set(first), set(first)):
            text = original_rule
            for key in removed:
                text = text.replace(rows[key][0]+'\n', '', 1)
            rule.write_text(text); gate_all(removed)
        rule.write_text(original_rule)
        def definition(key):
            pattern = re.compile(r'(^  \['+re.escape(key)+r"\]=)'([^']*)'", re.M)
            assert pattern.search(original_helper), key
            return pattern
        for form in range(4):
            text, changed_keys = original_helper, set()
            for key, (_, value) in rows.items():
                raw = contract[key]
                separator = ' ' if key in ('count.fields', 'hook.required') else '|'
                forms = ([separator.join(items) for items in drifted(raw.split(separator))]
                         if isinstance(value, list) else ['', raw+'unexpected'])
                if form < len(forms):
                    text = definition(key).sub(lambda m: m[1]+"'"+forms[form]+"'", text, count=1)
                    changed_keys.add(key)
            helper.write_text(text); gate_all(changed_keys)
        kept = next(iter(rows))
        for removed in (rows.keys()-{kept}, {kept}):
            text = original_helper
            for key in removed:
                text = definition(key).sub('', text, count=1)
            helper.write_text(text); gate_all(removed)
        helper.write_text(original_helper)
        rule.write_text(original_rule+'\n| `alias.gate.EXTRA` | "fail" |\n'); gate('alias.gate.EXTRA')
        rule.write_text(original_rule)
        helper.write_text(original_helper.replace('declare -Ar RUN_LOG_CONTRACT=(',
                          "declare -Ar RUN_LOG_CONTRACT=(\n  [alias.gate.EXTRA]='fail'",1))
        gate('alias.gate.EXTRA'); helper.write_text(original_helper)
        rule.write_text(original_rule.replace('### Legacy normalization','### Missing normalization',1))
        gate('normalization')
    elif scenario == 'effective':
        # Change the value exported by the actual shared definition; docs follow it.
        key='step.tests'; line,value=rows[key]
        helper.write_text(original_helper.replace("[step.tests]='red|green|n-a|failed|not-run|pinned'",
                            "[step.tests]='red|green|n-a|failed|not-run|pinned|custom-test'",1))
        rule.write_text(original_rule.replace(line,f'| `{key}` | {json.dumps(value+["custom-test"])} |',1))
        gate()
        environment=dict(os.environ, ORCHESTRAIL_LOG_ROOT=str(fixture/'store'), ORCHESTRAIL_HOME=str(root))
        def invoke(*args):
            return subprocess.run(['bash',str(helper),*args],env=environment,capture_output=True,text=True)
        run=invoke('run-start','--pipeline','contract-probe').stdout.strip()
        assert re.fullmatch('[0-9a-f]{8}',run),run
        invoke('step','--run',run,'--step','dry-run','--outcome','ok','--tests','custom-test')
        lint=invoke('lint','--all')
        assert 'invalid-enum' not in lint.stdout,lint.stdout
        assert any(json.loads(line).get('tests')=='custom-test'
                   for file in (fixture/'store/runs').glob('*.jsonl') for line in file.read_text().splitlines())
        helper.write_text(original_helper); rule.write_text(original_rule)
        # Identical but overbroad regexes on both sides still violate the boundary contract.
        key='alias.gate.NEEDS_WORK_PREFIX'; line,value=rows[key]
        broad='^NEEDS WORK.*$'
        helper.write_text(original_helper.replace(value,broad,1))
        rule.write_text(original_rule.replace(line,f'| `{key}` | {json.dumps(broad)} |',1))
        gate(key)
PYCONTRACTTEST
}
test_run_log_contract_documents_effective_runtime_tables() { run_log_contract_smoke tables; }
test_run_log_contract_rejects_bidirectional_vocabulary_drift() { run_log_contract_smoke mutations; }
test_run_log_contract_checks_shared_definitions_and_prefix_boundary() { run_log_contract_smoke effective; }
check "test_run_log_contract_documents_effective_runtime_tables" \
  "$(test_run_log_contract_documents_effective_runtime_tables && echo pass || echo 'run-log contract tables are missing or incomplete')"
check "test_run_log_contract_rejects_bidirectional_vocabulary_drift" \
  "$(test_run_log_contract_rejects_bidirectional_vocabulary_drift && echo pass || echo 'run-log contract drift was not rejected by field')"
check "test_run_log_contract_checks_shared_definitions_and_prefix_boundary" \
  "$(test_run_log_contract_checks_shared_definitions_and_prefix_boundary && echo pass || echo 'effective definitions or prefix boundaries differ')"
# ── End run-log contract smoke checks ───────────────────────────────

# ── Run-log producer smoke checks ───────────────────────────────────
prepare_run_log_fixture() {
  local fixture="$1" helper="$1/helper"
  mkdir -p "$helper/scripts" "$helper/workflows" || return 1
  cp scripts/log-step.sh "$helper/scripts/log-step.sh" || return 1
  cp -R workflows/. "$helper/workflows/" || return 1
}

assert_one_redacted_warning() {
  local warning_file="$1" raw_value="${2:-}"
  [ "$(wc -l < "$warning_file")" -eq 1 ] || return 1
  [ -z "$raw_value" ] || ! grep -Fq -- "$raw_value" "$warning_file"
}

test_run_log_dash_leading_operands_preserve_text_and_reject_known_options() {
  python3 - "$PWD/scripts/log-step.sh" <<'PYOPERANDS'
from pathlib import Path
import hashlib, json, os, re, shutil, subprocess, sys, tempfile
with tempfile.TemporaryDirectory(prefix='operand boundaries ') as temporary:
    fixture = Path(temporary)
    home = fixture / 'helper home'
    (home / 'scripts').mkdir(parents=True)
    (home / 'workflows').mkdir()
    (home / 'workflows/fixture-known.md').write_text('Fixture workflow\n')
    helper = home / 'scripts/log-step.sh'
    shutil.copyfile(sys.argv[1], helper)
    store = fixture / 'log store'
    env = dict(os.environ, ORCHESTRAIL_HOME=str(home), ORCHESTRAIL_LOG_ROOT=str(store))
    def invoke(*args):
        result = subprocess.run(['bash', str(helper), *args], env=env,
                                capture_output=True, timeout=2)
        assert result.returncode == 0, (args, result)
        return result
    def snapshot():
        return (store.exists(), {str(p.relative_to(store)):
                hashlib.sha256(p.read_bytes()).hexdigest() if p.is_file() else None
                for p in store.rglob('*')})
    def reject(args, warning):
        before = snapshot()
        result = invoke(*args)
        assert result.stdout == b'' and result.stderr == warning.encode(), (args, result)
        assert snapshot() == before, ('rejection changed storage', args)
    known = ('--pipeline', '--project', '--task', '--spec', '--flow', '--flags',
             '--run', '--step', '--outcome', '--stops', '--escalations', '--decisions',
             '--questions', '--gate', '--tests', '--fix-tasks', '--promoted',
             '--amendments', '--files', '--subtask', '--blocker', '--note')
    for option in known:
        reject(('run-start', '--pipeline', 'fixture', '--flags', option),
               'log-step: run-start flags missing-operand\n')
    reject(('run-start', '--pipeline', 'fixture', '--private-option', 'private text'),
           'log-step: run-start argument invalid-option\n')
    # The rejections do not depend on the accepted flags text, so the first run takes them;
    # the loop above covers the run-start rejection of every known option.
    for index, flags in enumerate(('--step-by-step', '--allow-pr --dry-run')):
        result = invoke('run-start', '--pipeline', '--custom-pipeline',
                        '--project', '--custom-project', '--task', '--custom-task',
                        '--spec', '--custom-spec', '--flow', '--custom-flow', '--flags', flags)
        run = result.stdout.decode().strip()
        assert re.fullmatch('[0-9a-f]{8}', run) and result.stderr == b'', ('documented flags rejected', flags, result)
        file = next(p for p in (store / 'runs').glob('*.jsonl') if run in p.name)
        file.with_suffix('.md').write_text('Existing digest fixture\n')
        if index == 0:
            reject(('run-start', '--pipeline', 'fixture', '--flags', known[0]),
                   'log-step: run-start flags missing-operand\n')
            for option in known:
                for event, prefix in (
                        ('step', ('--run', run, '--step', 'fixture-known', '--outcome', 'ok', '--note')),
                        ('run-end', ('--run', run, '--outcome', 'completed', '--note'))):
                    reject((event, *prefix, option), f'log-step: {event} note missing-operand\n')
            for event, prefix in (
                    ('run-start', ('--pipeline', 'fixture')),
                    ('step', ('--run', run, '--step', 'fixture-known', '--outcome', 'ok')),
                    ('run-end', ('--run', run, '--outcome', 'completed'))):
                reject((event, *prefix, '--private-option', 'private text'),
                       f'log-step: {event} argument invalid-option\n')
        result = invoke('step', '--run', run, '--step', 'fixture-known', '--outcome', 'ok',
                        '--note', '--custom-note', '--blocker', '--custom-blocker', '--subtask', '--custom-subtask')
        assert result.stdout == b'' and result.stderr == b'', result
        result = invoke('run-end', '--run', run, '--outcome', 'completed', '--note', '--custom-end-note')
        assert result.stdout == b'' and result.stderr == b'', result
        rows = [json.loads(line) for line in file.read_text().splitlines()]
        assert [row['event'] for row in rows] == ['run-start', 'step', 'run-end'], rows
        assert [row['seq'] for row in rows] == [0, 1, 2], rows
        assert all(row['flow'] == '--custom-flow' and row['pipeline'] == '--custom-pipeline' for row in rows)
        assert {key: rows[0][key] for key in ('project', 'task', 'spec', 'flags')} == {
            'project': '--custom-project', 'task': '--custom-task', 'spec': '--custom-spec', 'flags': flags}
        assert {key: rows[1][key] for key in ('note', 'blocker', 'subtask')} == {
            'note': '--custom-note', 'blocker': '--custom-blocker', 'subtask': '--custom-subtask'}
        assert rows[2]['note'] == '--custom-end-note'
        assert not (store / '.active' / run).exists()
PYOPERANDS
}

test_run_log_workflow_directory_permissions_report_verification_availability() {
  python3 - "$PWD/scripts/log-step.sh" <<'PYPERMISSIONS'
from pathlib import Path
import json, os, re, shutil, subprocess, sys, tempfile, traceback
# Use a direct temporary root so a privileged runner can drop all privileges
# without requiring access through the acceptance runner's private ancestors.
with tempfile.TemporaryDirectory(prefix='workflow permissions ', dir='/tmp') as temporary:
    fixture = Path(temporary)
    home = fixture / 'helper home'
    (home / 'scripts').mkdir(parents=True)
    workflows = home / 'workflows'
    workflows.mkdir()
    (workflows / 'fixture-known.md').write_text('Fixture workflow\n')
    helper = home / 'scripts/log-step.sh'
    shutil.copyfile(sys.argv[1], helper)
    if os.geteuid() == 0:
        for path in (fixture, *fixture.rglob('*')):
            os.chown(path, 65534, 65534)
    def exercise():
        store = fixture / 'log store'
        env = dict(os.environ, ORCHESTRAIL_HOME=str(home), ORCHESTRAIL_LOG_ROOT=str(store))
        def invoke(*args):
            result = subprocess.run(['bash', str(helper), *args], env=env,
                                    capture_output=True, timeout=2, cwd=fixture)
            assert result.returncode == 0, (args, result)
            return result
        result = invoke('run-start', '--pipeline', 'fixture', '--flow', 'custom flow')
        run = result.stdout.decode().strip()
        assert re.fullmatch('[0-9a-f]{8}', run) and result.stderr == b'', result
        file = next((store / 'runs').glob('*.jsonl'))
        expected_steps = []
        try:
            for mode, readable, searchable in ((0o700, True, True), (0o400, True, False),
                                                (0o100, False, True), (0o000, False, False)):
                workflows.chmod(mode)
                probe = subprocess.run(['bash', '-c', '[ -r "$1" ]; r=$?; [ -x "$1" ]; x=$?; printf "%s %s" "$r" "$x"',
                                        'permission-probe', str(workflows)], capture_output=True, cwd=fixture)
                assert probe.returncode == 0 and probe.stdout == f'{int(not readable)} {int(not searchable)}'.encode(), (
                    'fixture did not enforce actual read/search permissions', mode, probe)
                for name in ('fixture-known', 'batch-gate', 'subtask', 'dry-run', 'unknown-workflow'):
                    result = invoke('step', '--run', run, '--step', name, '--outcome', 'ok', '--note', 'exact note')
                    warning = (b'log-step: step-name verification unavailable\n' if not (readable and searchable)
                               else b'log-step: step name is not in the current workflow list\n' if name == 'unknown-workflow'
                               else b'')
                    assert result.stdout == b'' and result.stderr == warning, (oct(mode), name, result, warning)
                    expected_steps.append(name)
                    row = json.loads(file.read_text().splitlines()[-1])
                    assert {key: row[key] for key in ('event', 'step', 'outcome', 'note', 'flow', 'seq')} == {
                        'event': 'step', 'step': name, 'outcome': 'ok', 'note': 'exact note',
                        'flow': 'custom flow', 'seq': len(expected_steps)}, row
            workflows.chmod(0o700)
            workflows.rename(home / 'unavailable workflows')
            for name in ('fixture-known', 'dry-run', 'unknown-workflow'):
                result = invoke('step', '--run', run, '--step', name, '--outcome', 'ok', '--note', 'exact note')
                assert result.stdout == b'' and result.stderr == b'log-step: step-name verification unavailable\n', result
                expected_steps.append(name)
            rows = [json.loads(line) for line in file.read_text().splitlines()]
            assert [row['step'] for row in rows[1:]] == expected_steps
            assert [row['seq'] for row in rows] == list(range(len(rows)))
            assert all(row['outcome'] == 'ok' and row['note'] == 'exact note' and row['flow'] == 'custom flow' for row in rows[1:])
        finally:
            if workflows.exists():
                workflows.chmod(0o700)
    if os.geteuid() == 0:
        child = os.fork()
        if child == 0:
            try:
                os.setgroups([])
                os.setgid(65534)
                os.setuid(65534)
                exercise()
            except BaseException:
                traceback.print_exc()
                os._exit(1)
            os._exit(0)
        _, status = os.waitpid(child, 0)
        assert os.waitstatus_to_exitcode(status) == 0, 'unprivileged permission scenario failed'
    else:
        exercise()
PYPERMISSIONS
}

check "LOGPRODUCER: dash-leading operands persist and known helper options remain options" \
  "$(test_run_log_dash_leading_operands_preserve_text_and_reject_known_options && echo pass || echo 'operand boundaries rejected documented text or consumed known options')"
check "LOGPRODUCER: workflow directory read and search permissions control verification" \
  "$(test_run_log_workflow_directory_permissions_report_verification_availability && echo pass || echo 'directory permissions misclassified verification or changed the event')"

test_run_log_start_rejects_invalid_argument_sets() (
  set -e
  local fixture helper failures=0 status label
  fixture="$(mktemp -d "${TMPDIR:-/tmp}/run-log-start.XXXXXX")" || return 1
  trap 'rm -rf "$fixture"' EXIT
  prepare_run_log_fixture "$fixture" || return 1
  helper="$fixture/helper"
  export ORCHESTRAIL_HOME="$helper"
  export ORCHESTRAIL_LOG_ROOT="$fixture/store"
  invoke_log() { bash "$helper/scripts/log-step.sh" "$@"; }
  reject_start() {
    label="$1"; shift
    : > "$fixture/stdout"; : > "$fixture/stderr"
    status=0
    python3 -I "$REPO_ROOT/scripts/run-with-timeout.py" 2 bash "$helper/scripts/log-step.sh" run-start "$@" > "$fixture/stdout" 2> "$fixture/stderr" || status=$?
    if [ "$status" -ne 0 ] || [ -s "$fixture/stdout" ] || ! assert_one_redacted_warning "$fixture/stderr" raw-probe-741; then
      printf 'run-start accepted or exposed invalid %s input\n' "$label"
      failures=$((failures + 1))
    fi
    if [ "$(find "$fixture/store/runs" -type f -name '*.jsonl' 2>/dev/null | wc -l)" -ne 0 ] ||
       [ "$(find "$fixture/store/.active" -type f 2>/dev/null | wc -l)" -ne 0 ]; then
      printf 'run-start changed storage for invalid %s input\n' "$label"
      failures=$((failures + 1))
    fi
  }
  reject_start missing-required
  reject_start unknown-option --pipeline discovery --surprise raw-probe-741
  reject_start duplicate-option --pipeline discovery --pipeline execution
  reject_start missing-operand --pipeline
  reject_start flag-as-operand --pipeline --flow full
  [ "$failures" -eq 0 ]
)

test_run_log_step_rejects_invalid_fields_without_mutation() (
  set -e
  local fixture helper run file active failures=0 status label before_log before_active after_log after_active
  fixture="$(mktemp -d "${TMPDIR:-/tmp}/run-log-step.XXXXXX")" || return 1
  trap 'rm -rf "$fixture"' EXIT
  prepare_run_log_fixture "$fixture" || return 1
  helper="$fixture/helper"
  export ORCHESTRAIL_HOME="$helper"
  export ORCHESTRAIL_LOG_ROOT="$fixture/store"
  invoke_log() { bash "$helper/scripts/log-step.sh" "$@"; }
  run="$(invoke_log run-start --pipeline execution --flow full 2> "$fixture/start.err")" || return 1
  file="$(invoke_log path --run "$run")" || return 1
  active="$fixture/store/.active/$run"
  reject_step() {
    label="$1"; shift
    : > "$fixture/stdout"; : > "$fixture/stderr"
    status=0
    python3 -I "$REPO_ROOT/scripts/run-with-timeout.py" 2 bash "$helper/scripts/log-step.sh" step --run "$run" --step atomic-execution-tests "$@" > "$fixture/stdout" 2> "$fixture/stderr" || status=$?
    if [ "$status" -ne 0 ] || [ -s "$fixture/stdout" ] || ! assert_one_redacted_warning "$fixture/stderr" raw-probe-741; then
      printf 'step did not reject or safely report invalid %s input\n' "$label"
      failures=$((failures + 1))
    fi
    if ! cmp -s "$fixture/log-before" "$file" || ! cmp -s "$fixture/active-before" "$active"; then
      printf 'step changed event or active metadata for invalid %s input\n' "$label"
      failures=$((failures + 1))
      cp "$file" "$fixture/log-before" && cp "$active" "$fixture/active-before" || return 1
    fi
  }
  # Every rejected call must leave these bytes unchanged.
  cp "$file" "$fixture/log-before" || return 1
  cp "$active" "$fixture/active-before" || return 1
  reject_step outcome --outcome raw-probe-741
  reject_step missing-outcome
  reject_step unknown-option --outcome ok --surprise raw-probe-741
  reject_step gate --outcome ok --gate arbitrary
  reject_step internal-alias-key --outcome ok --gate NEEDS_WORK_EXACT
  reject_step empty-enum --outcome ok --tests ''
  reject_step tests-enum --outcome ok --tests unknown
  reject_step promoted-enum --outcome ok --promoted maybe
  for enum_flag in --outcome --gate --tests --promoted; do
    if [ "$enum_flag" = --outcome ]; then
      reject_step "empty-$enum_flag" "$enum_flag" ''
    else
      reject_step "empty-$enum_flag" --outcome ok "$enum_flag" ''
    fi
  done
  reject_step outcome-case --outcome OK
  reject_step gate-case --outcome ok --gate Pass
  reject_step outcome-whitespace --outcome 'ok '
  reject_step flag-as-operand --outcome --tests green
  # One shared function validates every count field: one field takes every malformed form and
  # each other field one form, so that a field it does not reach is still found.
  reject_step malformed-count --outcome ok --stops 01
  reject_step negative-count --outcome ok --stops -1
  reject_step fractional-count --outcome ok --stops 1.5
  reject_step signed-count --outcome ok --stops +1
  reject_step exponent-count --outcome ok --stops 1e3
  reject_step oversized-count --outcome ok --stops 9007199254740992
  reject_step empty-count --outcome ok --stops ''
  reject_step whitespace-count --outcome ok --stops ' 1'
  for count_flag in --escalations --decisions --questions --fix-tasks --amendments --files; do
    reject_step "malformed-$count_flag" --outcome ok "$count_flag" 01
  done
  reject_step duplicate-option --outcome ok --outcome failed
  reject_step missing-operand --outcome ok --note
  before_log="$(sha256sum "$file" | awk '{print $1}')"
  before_active="$(sha256sum "$active" | awk '{print $1}')"
  : > "$fixture/stdout"; : > "$fixture/stderr"
  status=0
  python3 -I "$REPO_ROOT/scripts/run-with-timeout.py" 2 bash "$helper/scripts/log-step.sh" step --run '../../outside' --step atomic-execution-tests --outcome ok > "$fixture/stdout" 2> "$fixture/stderr" || status=$?
  after_log="$(sha256sum "$file" | awk '{print $1}')"
  after_active="$(sha256sum "$active" | awk '{print $1}')"
  if [ "$status" -ne 0 ] || [ -s "$fixture/stdout" ] || ! assert_one_redacted_warning "$fixture/stderr" '../../outside' ||
     [ "$before_log" != "$after_log" ] || [ "$before_active" != "$after_active" ]; then
    echo 'unsafe run identifier was not rejected before metadata access'
    failures=$((failures + 1))
  fi
  : > "$fixture/stdout"; : > "$fixture/stderr"
  for value in ok blocked failed skipped deferred; do
    invoke_log step --run "$run" --step atomic-execution-tests --outcome "$value" > "$fixture/stdout" 2> "$fixture/stderr" || return 1
    [ ! -s "$fixture/stdout" ] && [ ! -s "$fixture/stderr" ] || failures=$((failures + 1))
  done
  for value in pass fail n-a needs-work ready; do
    invoke_log step --run "$run" --step atomic-execution-tests --outcome ok --gate "$value" || return 1
  done
  for value in red green n-a failed not-run pinned; do
    invoke_log step --run "$run" --step atomic-execution-tests --outcome ok --tests "$value" || return 1
  done
  for value in yes no; do
    invoke_log step --run "$run" --step atomic-execution-tests --outcome ok --promoted "$value" || return 1
  done
  local fakebin="$fixture/fakebin" before_log before_active after_log after_active status
  mkdir -p "$fakebin" || return 1
  printf '#!/bin/sh\nexit 1\n' > "$fakebin/jq"
  chmod +x "$fakebin/jq"
  before_log="$(sha256sum "$file" | awk '{print $1}')"
  before_active="$(sha256sum "$active" | awk '{print $1}')"
  status=0
  PATH="$fakebin:$PATH" invoke_log step --run "$run" --step atomic-execution-tests --outcome ok > "$fixture/stdout" 2> "$fixture/stderr" || status=$?
  after_log="$(sha256sum "$file" | awk '{print $1}')"
  after_active="$(sha256sum "$active" | awk '{print $1}')"
  [ "$status" -eq 0 ] && [ ! -s "$fixture/stdout" ] && assert_one_redacted_warning "$fixture/stderr" || failures=$((failures + 1))
  [ "$before_log" = "$after_log" ] && [ "$before_active" = "$after_active" ] || failures=$((failures + 1))
  rm -rf "$fakebin"
  invoke_log step --run "$run" --step atomic-execution-tests --outcome deferred --stops 0 --escalations 9007199254740991 \
    --decisions 0 --questions 0 --fix-tasks 0 --amendments 0 --files 0 || return 1
  python3 - "$file" <<'PYRUNLOG'
import json
import sys
from pathlib import Path
records = [json.loads(line) for line in Path(sys.argv[1]).read_text().splitlines()]
steps = [record for record in records if record.get("event") == "step"]
assert len(steps) == 19, "rejected calls and a failed write must leave only canonical events"
assert [record["seq"] for record in steps] == list(range(1, 20)), "rejections must not advance sequence"
assert [record["outcome"] for record in steps[:5]] == ["ok", "blocked", "failed", "skipped", "deferred"], "step outcomes"
assert [record["gate"] for record in steps[5:10]] == ["pass", "fail", "n-a", "needs-work", "ready"], "gate vocabulary"
assert [record["tests"] for record in steps[10:16]] == ["red", "green", "n-a", "failed", "not-run", "pinned"], "test vocabulary"
assert [record["promoted"] for record in steps[16:18]] == ["yes", "no"], "promotion vocabulary"
assert all(field not in row for row in steps[:5] for field in (
    "gate", "tests", "promoted", "stops", "escalations", "decisions", "questions", "fix_tasks", "amendments", "files"
)), "absent optional fields must stay omitted"
assert steps[18]["stops"] == 0 and type(steps[18]["stops"]) is int, "zero is a JSON integer"
assert steps[18]["escalations"] == 9007199254740991, "maximum safe integer is accepted"
assert all(steps[18][field] == 0 and type(steps[18][field]) is int for field in (
    "decisions", "questions", "fix_tasks", "amendments", "files"
)), "all count fields are numeric"
PYRUNLOG
  status=$?
  [ "$status" -eq 0 ] || failures=$((failures + 1))
  [ "$failures" -eq 0 ]
)

test_run_log_normalizes_only_exact_legacy_values() (
  set -e
  local fixture helper run file raw expected
  fixture="$(mktemp -d "${TMPDIR:-/tmp}/run-log-alias.XXXXXX")" || return 1
  trap 'rm -rf "$fixture"' EXIT
  prepare_run_log_fixture "$fixture" || return 1
  helper="$fixture/helper"
  export ORCHESTRAIL_HOME="$helper"
  export ORCHESTRAIL_LOG_ROOT="$fixture/store"
  invoke_log() { bash "$helper/scripts/log-step.sh" "$@"; }
  run="$(invoke_log run-start --pipeline execution --flow full)" || return 1
  file="$(invoke_log path --run "$run")" || return 1
  invoke_log step --run "$run" --step atomic-execution-tests --outcome completed --gate PASS --note 'caller note' || return 1
  for pair in 'implemented ok' 'restarted failed' 'needs-work failed'; do
    read -r raw expected <<< "$pair"
    invoke_log step --run "$run" --step atomic-execution-tests --outcome "$raw" || return 1
  done
  invoke_log step --run "$run" --step atomic-execution-tests --outcome ok --gate 'NEEDS WORK' || return 1
  invoke_log step --run "$run" --step atomic-execution-tests --outcome ok --gate 'NEEDS WORK: review' || return 1
  invoke_log step --run "$run" --step atomic-execution-tests --outcome ok --gate 'NEEDS WORK - review' || return 1
  invoke_log step --run "$run" --step atomic-execution-tests --outcome ok --gate 'NEEDS WORK review' || return 1
  invoke_log step --run "$run" --step atomic-execution-tests --outcome ok --gate escalated || return 1
  local before_log before_active after_log after_active
  before_log="$(sha256sum "$file" | awk '{print $1}')"
  before_active="$(sha256sum "$fixture/store/.active/$run" | awk '{print $1}')"
  invoke_log step --run "$run" --step atomic-execution-tests --outcome ok --gate 'NEEDS WORKING' > "$fixture/stdout" 2> "$fixture/stderr" || return 1
  after_log="$(sha256sum "$file" | awk '{print $1}')"
  after_active="$(sha256sum "$fixture/store/.active/$run" | awk '{print $1}')"
  [ ! -s "$fixture/stdout" ] && assert_one_redacted_warning "$fixture/stderr" 'NEEDS WORKING' || return 1
  [ "$before_log" = "$after_log" ] && [ "$before_active" = "$after_active" ] || return 1
  python3 - "$file" <<'PYRUNLOG'
import json
import sys
from pathlib import Path
records = [json.loads(line) for line in Path(sys.argv[1]).read_text().splitlines()]
steps = [record for record in records if record.get("event") == "step"]
assert steps[0]["outcome"] == "ok" and steps[0]["gate"] == "pass", "canonical alias values"
assert steps[0]["note"] == "caller note; raw:completed; raw:PASS", "ordered raw provenance"
assert [record["outcome"] for record in steps[1:4]] == ["ok", "failed", "failed"], "outcome aliases"
assert [record["note"] for record in steps[1:4]] == ["raw:implemented", "raw:restarted", "raw:needs-work"], "outcome provenance"
assert [record["gate"] for record in steps[4:9]] == ["needs-work", "needs-work", "needs-work", "needs-work", "fail"], "gate aliases"
assert [record["note"] for record in steps[4:9]] == [
    "raw:NEEDS WORK", "raw:NEEDS WORK: review", "raw:NEEDS WORK - review",
    "raw:NEEDS WORK review", "raw:escalated"
], "gate provenance"
PYRUNLOG
)

test_run_log_flow_defaults_and_step_name_warnings() (
  set -e
  local fixture helper run file status
  fixture="$(mktemp -d "${TMPDIR:-/tmp}/run-log-flow.XXXXXX")" || return 1
  trap 'rm -rf "$fixture"' EXIT
  prepare_run_log_fixture "$fixture" || return 1
  helper="$fixture/helper"
  mkdir -p "$fixture/caller" || return 1
  export ORCHESTRAIL_LOG_ROOT="$fixture/store"
  run="$(ORCHESTRAIL_HOME="$helper" bash "$helper/scripts/log-step.sh" run-start --pipeline execution)" || return 1
  file="$(ORCHESTRAIL_HOME="$helper" bash "$helper/scripts/log-step.sh" path --run "$run")" || return 1
  (cd "$fixture/caller" && env -u ORCHESTRAIL_HOME ORCHESTRAIL_LOG_ROOT="$ORCHESTRAIL_LOG_ROOT" bash "$helper/scripts/log-step.sh" step --run "$run" --step atomic-execution-tests --outcome ok) > "$fixture/stdout" 2> "$fixture/stderr" || return 1
  [ ! -s "$fixture/stdout" ] && [ ! -s "$fixture/stderr" ] || return 1
  ORCHESTRAIL_HOME="$helper" bash "$helper/scripts/log-step.sh" step --run "$run" --step batch-gate --outcome ok > "$fixture/stdout" 2> "$fixture/stderr" || return 1
  [ ! -s "$fixture/stdout" ] && [ ! -s "$fixture/stderr" ] || return 1
  ORCHESTRAIL_HOME="$helper" bash "$helper/scripts/log-step.sh" step --run "$run" --step unknown-probe --outcome ok > "$fixture/stdout" 2> "$fixture/stderr" || return 1
  assert_one_redacted_warning "$fixture/stderr" || return 1
  ORCHESTRAIL_HOME="$fixture/unavailable" bash "$helper/scripts/log-step.sh" step --run "$run" --step dry-run --outcome ok > "$fixture/stdout" 2> "$fixture/stderr" || return 1
  assert_one_redacted_warning "$fixture/stderr" || return 1
  ORCHESTRAIL_HOME="$helper" bash "$helper/scripts/log-step.sh" run-end --run "$run" --outcome completed > "$fixture/stdout" 2> "$fixture/stderr" || return 1
  [ ! -s "$fixture/stdout" ] || return 1
  python3 - "$file" <<'PYRUNLOG'
import json
import sys
from pathlib import Path
records = [json.loads(line) for line in Path(sys.argv[1]).read_text().splitlines()]
assert [record["flow"] for record in records] == ["unknown"] * 6, "flow fallback propagation"
assert [record["step"] for record in records if record.get("event") == "step"] == [
    "atomic-execution-tests", "batch-gate", "unknown-probe", "dry-run"
], "step name preservation"
PYRUNLOG
  run="$(ORCHESTRAIL_HOME="$helper" bash "$helper/scripts/log-step.sh" run-start --pipeline execution)" || return 1
  file="$(ORCHESTRAIL_HOME="$helper" bash "$helper/scripts/log-step.sh" path --run "$run")" || return 1
  ORCHESTRAIL_HOME="$helper" bash "$helper/scripts/log-step.sh" step --run "$run" --step subtask --outcome ok > "$fixture/stdout" 2> "$fixture/stderr" || return 1
  [ ! -s "$fixture/stdout" ] && [ ! -s "$fixture/stderr" ] || return 1
  python3 - "$file" <<'PYRUNLOG' || return 1
import json, sys
from pathlib import Path
assert json.loads(Path(sys.argv[1]).read_text().splitlines()[-1])["step"] == "subtask"
PYRUNLOG
  # Explicitly empty flow uses the same stored fallback across all event kinds.
  run="$(ORCHESTRAIL_HOME="$helper" bash "$helper/scripts/log-step.sh" run-start --pipeline execution --flow '')" || return 1
  file="$(ORCHESTRAIL_HOME="$helper" bash "$helper/scripts/log-step.sh" path --run "$run")" || return 1
  ORCHESTRAIL_HOME="$helper" bash "$helper/scripts/log-step.sh" step --run "$run" --step atomic-execution-tests --outcome ok || return 1
  ORCHESTRAIL_HOME="$helper" bash "$helper/scripts/log-step.sh" run-end --run "$run" --outcome completed || return 1
  python3 - "$file" <<'PYRUNLOG'
import json
import sys
from pathlib import Path
records = [json.loads(line) for line in Path(sys.argv[1]).read_text().splitlines()]
assert [record["flow"] for record in records] == ["unknown"] * 3, "empty flow fallback propagation"
PYRUNLOG
  ORCHESTRAIL_HOME="$helper" bash "$helper/scripts/log-step.sh" step --run '../../outside' --step atomic-execution-tests --outcome ok > "$fixture/stdout" 2> "$fixture/stderr" || return 1
  [ ! -s "$fixture/stdout" ] && assert_one_redacted_warning "$fixture/stderr" '../../outside'
)

test_run_log_start_and_end_persist_before_reporting_success() (
  set -e
  local fixture helper fakebin real_jq run file active status before_log before_active after_log after_active
  fixture="$(mktemp -d "${TMPDIR:-/tmp}/run-log-persist.XXXXXX")" || return 1
  trap 'rm -rf "$fixture"' EXIT
  prepare_run_log_fixture "$fixture" || return 1
  helper="$fixture/helper"
  fakebin="$fixture/fakebin"
  mkdir -p "$fakebin" || return 1
  export ORCHESTRAIL_HOME="$helper"
  invoke_log() { bash "$helper/scripts/log-step.sh" "$@"; }
  printf '#!/bin/sh\nexit 1\n' > "$fakebin/jq"
  chmod +x "$fakebin/jq"
  status=0
  PATH="$fakebin:$PATH" ORCHESTRAIL_LOG_ROOT="$fixture/start-failure" invoke_log run-start --pipeline execution > "$fixture/stdout" 2> "$fixture/stderr" || status=$?
  [ "$status" -eq 0 ] && [ ! -s "$fixture/stdout" ] && assert_one_redacted_warning "$fixture/stderr" || return 1
  export ORCHESTRAIL_LOG_ROOT="$fixture/store"
  run="$(invoke_log run-start --pipeline execution --flow full 2> "$fixture/start.err")" || return 1
  [[ "$run" =~ ^[0-9a-f]{8}$ ]] || return 1
  file="$(invoke_log path --run "$run")" || return 1
  active="$fixture/store/.active/$run"
  [ -s "$file" ] && [ -f "$active" ] || return 1
  reject_end() {
    local label="$1" raw_value="$2" status=0
    shift 2
    before_log="$(sha256sum "$file" | awk '{print $1}')"
    before_active="$(sha256sum "$active" | awk '{print $1}')"
    : > "$fixture/stdout"; : > "$fixture/stderr"
    python3 -I "$REPO_ROOT/scripts/run-with-timeout.py" 2 bash "$helper/scripts/log-step.sh" run-end "$@" > "$fixture/stdout" 2> "$fixture/stderr" || status=$?
    after_log="$(sha256sum "$file" | awk '{print $1}')"
    after_active="$(sha256sum "$active" | awk '{print $1}')"
    if [ "$status" -ne 0 ] || [ -s "$fixture/stdout" ] || ! assert_one_redacted_warning "$fixture/stderr" "$raw_value" ||
       [ "$before_log" != "$after_log" ] || [ "$before_active" != "$after_active" ]; then
      printf 'run-end changed state or exposed values for invalid %s input\n' "$label"
      return 1
    fi
  }
  reject_end missing-outcome '' --run "$run"
  reject_end duplicate-option '' --run "$run" --run "$run" --outcome completed
  reject_end unknown-option raw-probe-741 --run "$run" --outcome completed --surprise raw-probe-741
  reject_end missing-operand '' --run "$run" --outcome
  reject_end unsafe-run-id '../../outside' --run '../../outside' --outcome completed
  reject_end invalid-outcome invalid-close --run "$run" --outcome invalid-close
  [ ! -e "${file%.jsonl}.md" ] || return 1
  printf '#!/bin/sh\nexit 1\n' > "$fakebin/jq"
  chmod +x "$fakebin/jq"
  before_log="$(sha256sum "$file" | awk '{print $1}')"
  before_active="$(sha256sum "$active" | awk '{print $1}')"
  status=0
  PATH="$fakebin:$PATH" invoke_log run-end --run "$run" --outcome completed > "$fixture/stdout" 2> "$fixture/stderr" || status=$?
  [ "$status" -eq 0 ] && [ ! -s "$fixture/stdout" ] && assert_one_redacted_warning "$fixture/stderr" || return 1
  [ "$before_log" = "$(sha256sum "$file" | awk '{print $1}')" ] || return 1
  [ "$before_active" = "$(sha256sum "$active" | awk '{print $1}')" ] || return 1
  rm -f "$fakebin/jq"
  invoke_log run-end --run "$run" --outcome completed > "$fixture/stdout" 2> "$fixture/stderr" || return 1
  [ ! -s "$fixture/stdout" ] && [ ! -s "$fixture/stderr" ] || return 1
  [ ! -e "$active" ] || return 1
  python3 - "$file" <<'PYRUNLOG'
import json
import sys
from pathlib import Path
records = [json.loads(line) for line in Path(sys.argv[1]).read_text().splitlines()]
assert [record["event"] for record in records] == ["run-start", "run-end"], "invalid close must be inert"
assert records[1]["outcome"] == "completed", "valid close outcome"
PYRUNLOG
  # A digest failure follows a persisted close and emits one warning without reopening the run.
  run="$(invoke_log run-start --pipeline execution --flow full)" || return 1
  file="$(invoke_log path --run "$run")" || return 1
  active="$fixture/store/.active/$run"
  real_jq="$(command -v jq)"
  cat > "$fakebin/jq" <<EOF
#!/usr/bin/env bash
if [ "\${1-}" = -Rn ]; then
  exec "$real_jq" "\$@"
fi
exit 1
EOF
  chmod +x "$fakebin/jq"
  status=0
  PATH="$fakebin:$PATH" invoke_log run-end --run "$run" --outcome stopped > "$fixture/stdout" 2> "$fixture/stderr" || status=$?
  [ "$status" -eq 0 ] && [ ! -s "$fixture/stdout" ] && assert_one_redacted_warning "$fixture/stderr" || return 1
  [ ! -e "$active" ] || return 1
  python3 - "$file" <<'PYRUNLOG'
import json
import sys
from pathlib import Path
records = [json.loads(line) for line in Path(sys.argv[1]).read_text().splitlines()]
assert [record["event"] for record in records] == ["run-start", "run-end"], "persisted close survives digest failure"
assert records[1]["outcome"] == "stopped", "persisted close outcome"
PYRUNLOG
  local end_outcome end_file
  for end_outcome in failed abandoned; do
    run="$(invoke_log run-start --pipeline execution --flow full)" || return 1
    end_file="$(invoke_log path --run "$run")" || return 1
    invoke_log run-end --run "$run" --outcome "$end_outcome" || return 1
    python3 - "$end_file" "$end_outcome" <<'PYRUNLOG'
import json
import sys
from pathlib import Path
rows = [json.loads(line) for line in Path(sys.argv[1]).read_text().splitlines()]
assert rows[-1]["event"] == "run-end" and rows[-1]["outcome"] == sys.argv[2], "run-end outcome vocabulary"
PYRUNLOG
  done
)

test_run_log_fallback_and_filesystem_errors_remain_nonblocking() (
  set -e
  local fixture helper fakebin utility run file active before_active status note
  fixture="$(mktemp -d "${TMPDIR:-/tmp}/run-log-fallback.XXXXXX")" || return 1
  trap 'rm -rf "$fixture"' EXIT
  prepare_run_log_fixture "$fixture" || return 1
  helper="$fixture/helper"
  fakebin="$fixture/bin"
  mkdir -p "$fakebin"
  for utility in bash dirname mkdir od tr date cat uname touch grep mv sed head rm wc; do
    ln -s "$(command -v "$utility")" "$fakebin/$utility" || return 1
  done
  export ORCHESTRAIL_HOME="$helper" ORCHESTRAIL_LOG_ROOT="$fixture/store"
  invoke_log() { PATH="$fakebin" bash "$helper/scripts/log-step.sh" "$@"; }
  note=$'quoted "value"; backslash \\; newline\nnext\tline\r\001'
  run="$(invoke_log run-start --pipeline execution 2> "$fixture/stderr")" || return 1
  [[ "$run" =~ ^[0-9a-f]{8}$ ]] && [ ! -s "$fixture/stderr" ] || return 1
  file="$(invoke_log path --run "$run")"
  active="$fixture/store/.active/$run"
  invoke_log step --run "$run" --step atomic-execution-tests --outcome completed --note "$note" --stops 0 --files 9007199254740991 > "$fixture/stdout" 2> "$fixture/stderr" || return 1
  [ ! -s "$fixture/stdout" ] && [ ! -s "$fixture/stderr" ] || return 1
  invoke_log run-end --run "$run" --outcome completed > "$fixture/stdout" 2> "$fixture/stderr" || return 1
  [ ! -s "$fixture/stdout" ] && [ ! -s "$fixture/stderr" ] && [ ! -e "$active" ] || return 1
  python3 - "$file" "$note" <<'PYRUNLOG' || return 1
import json
import sys
from pathlib import Path
rows = [json.loads(line) for line in Path(sys.argv[1]).read_text().splitlines()]
assert [row["event"] for row in rows] == ["run-start", "step", "run-end"]
assert all(row["flow"] == "unknown" for row in rows)
assert rows[1]["note"] == sys.argv[2] + "; raw:completed"
assert rows[1]["stops"] == 0 and type(rows[1]["stops"]) is int
assert rows[1]["files"] == 9007199254740991
PYRUNLOG
  printf 'blocked\n' > "$fixture/blocked-store"
  status=0
  ORCHESTRAIL_LOG_ROOT="$fixture/blocked-store" invoke_log run-start --pipeline execution > "$fixture/stdout" 2> "$fixture/stderr" || status=$?
  [ "$status" -eq 0 ] && [ ! -s "$fixture/stdout" ] && assert_one_redacted_warning "$fixture/stderr" "$fixture" || return 1
  run="$(invoke_log run-start --pipeline execution)" || return 1
  file="$(invoke_log path --run "$run")"
  active="$fixture/store/.active/$run"
  before_active="$(sha256sum "$active" | awk '{print $1}')"
  rm "$file"
  status=0
  invoke_log run-end --run "$run" --outcome completed > "$fixture/stdout" 2> "$fixture/stderr" || status=$?
  [ "$status" -eq 0 ] && [ ! -s "$fixture/stdout" ] && assert_one_redacted_warning "$fixture/stderr" "$fixture" || return 1
  [ "$before_active" = "$(sha256sum "$active" | awk '{print $1}')" ] && [ ! -e "${file%.jsonl}.md" ] || return 1
)

test_run_log_preserves_unrestricted_flow_across_events() (
  local fixture helper fakebin utility mode flow run file status failures=0
  fixture="$(mktemp -d "${TMPDIR:-/tmp}/run-log-flow.XXXXXX")" || return 1
  trap 'rm -rf "$fixture"' EXIT
  prepare_run_log_fixture "$fixture" || return 1
  helper="$fixture/helper"
  fakebin="$fixture/bin"
  mkdir -p "$fakebin" || return 1
  for utility in bash dirname mkdir od tr date cat uname touch grep mv sed head rm wc; do
    ln -s "$(command -v "$utility")" "$fakebin/$utility" || return 1
  done
  export ORCHESTRAIL_HOME="$helper" ORCHESTRAIL_LOG_ROOT="$fixture/store"
  invoke_log() { PATH="$fakebin" bash "$helper/scripts/log-step.sh" "$@"; }
  for mode in jq no-jq; do
    rm -f "$fakebin/jq"
    [ "$mode" != jq ] || ln -s "$(command -v jq)" "$fakebin/jq" || return 1
    # Newlines only, literal backslashes, injected fields with inner and trailing newlines,
    # and literal escapes; each value is compared byte for byte below.
    for flow in $'\n\n' 'literal\nflow\\' $'custom\nseq=91\npipeline=other\n' $'literal%0A%25\\n\n'; do
      status=0
      run="$(invoke_log run-start --pipeline execution --flow "$flow" 2> "$fixture/stderr")" || status=$?
      if [ "$status" -ne 0 ] || [[ ! "$run" =~ ^[0-9a-f]{8}$ ]] || [ -s "$fixture/stderr" ]; then
        printf 'nonempty flow did not start successfully (%s)\n' "$mode"
        failures=$((failures + 1))
        continue
      fi
      file="$(invoke_log path --run "$run")" || return 1
      invoke_log step --run "$run" --step atomic-execution-tests --outcome ok > "$fixture/stdout" 2> "$fixture/stderr" || return 1
      [ ! -s "$fixture/stdout" ] && [ ! -s "$fixture/stderr" ] || return 1
      invoke_log run-end --run "$run" --outcome completed > "$fixture/stdout" 2> "$fixture/stderr" || return 1
      [ ! -s "$fixture/stdout" ] && [ ! -s "$fixture/stderr" ] || return 1
      python3 - "$file" "$flow" <<'PYRUNLOG' || failures=$((failures + 1))
import json
import sys
from pathlib import Path
rows = [json.loads(line) for line in Path(sys.argv[1]).read_text().splitlines()]
assert [row["event"] for row in rows] == ["run-start", "step", "run-end"]
assert [row["seq"] for row in rows] == [0, 1, 2]
assert all(row["pipeline"] == "execution" for row in rows)
assert all(row["flow"] == sys.argv[2] for row in rows), "flow must survive metadata byte for byte"
PYRUNLOG
      [ ! -e "$fixture/store/.active/$run" ] || return 1
    done
  done
  [ "$failures" -eq 0 ]
)

test_run_log_reports_only_one_diagnostic_on_rejection_or_write_failure() (
  local fixture helper fakebin utility mode run file active before_active before_log status failures=0
  fixture="$(mktemp -d "${TMPDIR:-/tmp}/run-log-diagnostics.XXXXXX")" || return 1
  trap 'rm -rf "$fixture"' EXIT
  prepare_run_log_fixture "$fixture" || return 1
  helper="$fixture/helper"
  fakebin="$fixture/bin"
  mkdir -p "$fakebin" || return 1
  for utility in bash dirname mkdir od tr date cat uname touch grep mv sed head rm wc; do
    ln -s "$(command -v "$utility")" "$fakebin/$utility" || return 1
  done
  export ORCHESTRAIL_HOME="$helper"
  invoke_log() { PATH="$fakebin" bash "$helper/scripts/log-step.sh" "$@"; }
  for mode in jq no-jq; do
    export ORCHESTRAIL_LOG_ROOT="$fixture/store-$mode"
    rm -f "$fakebin/jq"
    [ "$mode" != jq ] || ln -s "$(command -v jq)" "$fakebin/jq" || return 1
    status=0
    invoke_log step --run 00000000 --step unknown-diagnostic-probe --outcome ok > "$fixture/stdout" 2> "$fixture/stderr" || status=$?
    if [ "$status" -ne 0 ] || [ -s "$fixture/stdout" ] || ! assert_one_redacted_warning "$fixture/stderr" unknown-diagnostic-probe; then
      printf 'unknown run produced multiple or unsafe diagnostics (%s)\n' "$mode"
      failures=$((failures + 1))
    fi
    [ ! -e "$ORCHESTRAIL_LOG_ROOT" ] || return 1
    run="$(invoke_log run-start --pipeline execution)" || return 1
    file="$(invoke_log path --run "$run")"
    active="$ORCHESTRAIL_LOG_ROOT/.active/$run"
    before_active="$(sha256sum "$active" | awk '{print $1}')"
    before_log="$(sha256sum "$file" | awk '{print $1}')"
    if [ "$mode" = jq ]; then
      rm "$fakebin/jq"
      printf '#!/bin/sh\nexit 1\n' > "$fakebin/jq"
      chmod +x "$fakebin/jq"
      invoke_log step --run "$run" --step unknown-diagnostic-probe --outcome ok > "$fixture/stdout" 2> "$fixture/stderr" || return 1
      if [ -s "$fixture/stdout" ] || ! assert_one_redacted_warning "$fixture/stderr" unknown-diagnostic-probe; then
        echo 'failed serialization was accompanied by an advisory diagnostic'
        failures=$((failures + 1))
      fi
      [ "$before_active" = "$(sha256sum "$active" | awk '{print $1}')" ] &&
        [ "$before_log" = "$(sha256sum "$file" | awk '{print $1}')" ] || return 1
      rm "$fakebin/jq"
      ln -s "$(command -v jq)" "$fakebin/jq" || return 1
    fi
    rm "$fakebin/mv"
    printf '#!/bin/sh\nexit 1\n' > "$fakebin/mv"
    chmod +x "$fakebin/mv"
    invoke_log step --run "$run" --step unknown-diagnostic-probe --outcome ok > "$fixture/stdout" 2> "$fixture/stderr" || return 1
    if [ -s "$fixture/stdout" ] || ! assert_one_redacted_warning "$fixture/stderr" unknown-diagnostic-probe; then
      printf 'failed metadata write was accompanied by an advisory diagnostic (%s)\n' "$mode"
      failures=$((failures + 1))
    fi
    [ "$before_active" = "$(sha256sum "$active" | awk '{print $1}')" ] || return 1
    mv "$helper/workflows" "$fixture/workflows-held" || return 1
    invoke_log step --run "$run" --step unknown-diagnostic-probe --outcome ok > "$fixture/stdout" 2> "$fixture/stderr" || return 1
    if [ -s "$fixture/stdout" ] || ! assert_one_redacted_warning "$fixture/stderr" unknown-diagnostic-probe; then
      printf 'failed metadata write was accompanied by an unavailable-workflows advisory (%s)\n' "$mode"
      failures=$((failures + 1))
    fi
    [ "$before_active" = "$(sha256sum "$active" | awk '{print $1}')" ] || return 1
    mv "$fixture/workflows-held" "$helper/workflows" || return 1
    rm "$fakebin/mv"
    ln -s "$(command -v mv)" "$fakebin/mv" || return 1
    rm "$file"
    invoke_log step --run "$run" --step unknown-diagnostic-probe --outcome ok > "$fixture/stdout" 2> "$fixture/stderr" || return 1
    if [ -s "$fixture/stdout" ] || ! assert_one_redacted_warning "$fixture/stderr" unknown-diagnostic-probe; then
      printf 'unavailable event file was accompanied by an advisory diagnostic (%s)\n' "$mode"
      failures=$((failures + 1))
    fi
    [ "$before_active" = "$(sha256sum "$active" | awk '{print $1}')" ] || return 1
  done
  [ "$failures" -eq 0 ]
)

test_run_log_metadata_preserves_text_boundaries_and_legacy_records() (
  local fixture helper fakebin utility mode field payload pipeline project task spec flags flow run file status epoch failures=0
  fixture="$(mktemp -d "${TMPDIR:-/tmp}/run-log-metadata.XXXXXX")" || return 1
  trap 'rm -rf "$fixture"' EXIT
  prepare_run_log_fixture "$fixture" || return 1
  helper="$fixture/helper"
  fakebin="$fixture/bin"
  mkdir -p "$fakebin" || return 1
  for utility in bash dirname mkdir od tr date cat uname touch grep mv sed head rm wc; do
    ln -s "$(command -v "$utility")" "$fakebin/$utility" || return 1
  done
  export ORCHESTRAIL_HOME="$helper"
  invoke_log() { PATH="$fakebin" bash "$helper/scripts/log-step.sh" "$@"; }
  for mode in jq no-jq; do
    rm -f "$fakebin/jq"
    [ "$mode" != jq ] || ln -s "$(command -v jq)" "$fakebin/jq" || return 1
    # `every-field` gives all five text fields their own payload, so a value that is changed
    # or that reaches another field is found in one run.
    for field in every-field flags-collision log-root legacy legacy-percent format-marker; do
      pipeline=execution project=fixture-project task=fixture-task spec=fixture-spec flags=fixture-flags flow='literal%0Aflow'
      payload=$'custom%0A\\n\nflow_encoding=percent\nseq=91\npipeline=injected\n'
      export ORCHESTRAIL_LOG_ROOT="$fixture/store-$mode-$field"
      case "$field" in
        flags-collision) flags=$'custom\nflow_encoding=percent' ;;
        format-marker) flags=$'# run-log-metadata percent-v1\nflow_encoding=percent\n' ;;
        every-field)
          pipeline="pipeline $payload" project="project $payload" task="task $payload"
          spec="spec $payload" flags="flags $payload" ;;
        log-root) ORCHESTRAIL_LOG_ROOT+=$'\nflow_encoding=percent\n' ;;
        legacy-percent) flow=$'encoded\nflow%0A\\n\n' ;;
      esac
      status=0
      run="$(invoke_log run-start --pipeline "$pipeline" --project "$project" --task "$task" --spec "$spec" --flags "$flags" --flow "$flow" 2> "$fixture/stderr")" || status=$?
      if [ "$status" -ne 0 ] || [[ ! "$run" =~ ^[0-9a-f]{8}$ ]] || [ -s "$fixture/stderr" ]; then
        printf 'metadata text prevented a valid start (%s, %s)\n' "$mode" "$field"
        failures=$((failures + 1))
        continue
      fi
      file="$(invoke_log path --run "$run")" || return 1
      [ -f "$file" ] || return 1
      if [ "$field" = legacy ]; then
        epoch="$(date +%s)"
        printf '%s\n' "file=$file" "pipeline=$pipeline" "project=$project" "task=$task" "spec=$spec" "flags=$flags" "flow=$flow" \
          "started_epoch=$epoch" "last_epoch=$epoch" 'seq=0' > "$ORCHESTRAIL_LOG_ROOT/.active/$run" || return 1
      fi
      if [ "$field" = legacy-percent ]; then
        epoch="$(date +%s)"
        python3 - "$ORCHESTRAIL_LOG_ROOT/.active/$run" "$file" "$flow" "$epoch" <<'PYRUNLOG' || return 1
from pathlib import Path
import sys
metadata, file, flow, epoch = sys.argv[1:]
encoded = flow.replace('%', '%25').replace('\n', '%0A').replace('\r', '%0D')
Path(metadata).write_text(f"file={file}\npipeline=execution\nproject=fixture-project\ntask=fixture-task\nspec=fixture-spec\nflags=fixture-flags\nflow={encoded}\nflow_encoding=percent\nstarted_epoch={epoch}\nlast_epoch={epoch}\nseq=0\n")
PYRUNLOG
      fi
      invoke_log active > "$fixture/stdout" 2> "$fixture/stderr" || return 1
      [ ! -s "$fixture/stderr" ] || return 1
      python3 - "$fixture/stdout" "$run" "$pipeline" "$task" <<'PYRUNLOG' || failures=$((failures + 1))
import sys
from pathlib import Path
assert Path(sys.argv[1]).read_text() == f"{sys.argv[2]}  {sys.argv[3]}  {sys.argv[4]}\n", "active listing must decode metadata text"
PYRUNLOG
      invoke_log step --run "$run" --step atomic-execution-tests --outcome ok > "$fixture/stdout" 2> "$fixture/stderr" || return 1
      [ ! -s "$fixture/stdout" ] && [ ! -s "$fixture/stderr" ] || return 1
      invoke_log run-end --run "$run" --outcome completed > "$fixture/stdout" 2> "$fixture/stderr" || return 1
      [ ! -s "$fixture/stdout" ] && [ ! -s "$fixture/stderr" ] || return 1
      python3 - "$file" "$pipeline" "$project" "$task" "$spec" "$flags" "$flow" <<'PYRUNLOG' || failures=$((failures + 1))
import json
import sys
from pathlib import Path
rows = [json.loads(line) for line in Path(sys.argv[1]).read_text().splitlines()]
assert [row["event"] for row in rows] == ["run-start", "step", "run-end"]
assert [row["seq"] for row in rows] == [0, 1, 2], "metadata text must not inject sequence values"
for key, value in zip(("pipeline", "project", "task"), sys.argv[2:5]):
    assert all(row[key] == value for row in rows), f"{key} must survive metadata byte for byte"
assert rows[0]["spec"] == sys.argv[5] and rows[0]["flags"] == sys.argv[6]
assert all(row["flow"] == sys.argv[7] for row in rows), "metadata text must not change flow decoding"
assert all("flow_encoding" not in row for row in rows), "metadata encoding is not an event field"
PYRUNLOG
      [ ! -e "$ORCHESTRAIL_LOG_ROOT/.active/$run" ] || return 1
    done
  done
  [ "$failures" -eq 0 ]
)

test_run_log_unknown_commands_are_redacted_and_preserve_storage() {
  python3 - "$PWD/scripts/log-step.sh" <<'PYDISPATCH'
from pathlib import Path
import hashlib, os, re, shutil, subprocess, sys, tempfile
with tempfile.TemporaryDirectory(prefix='unknown command ') as temporary:
    fixture = Path(temporary)
    home = fixture / 'helper home'
    (home / 'scripts').mkdir(parents=True)
    (home / 'workflows').mkdir()
    (home / 'workflows/fixture-known.md').write_text('Fixture workflow\n')
    helper = home / 'scripts/log-step.sh'
    shutil.copyfile(sys.argv[1], helper)
    store = fixture / 'log store'
    env = dict(os.environ, ORCHESTRAIL_HOME=str(home), ORCHESTRAIL_LOG_ROOT=str(store))
    def snapshot():
        return (store.exists(), {str(p.relative_to(store)):
                hashlib.sha256(p.read_bytes()).hexdigest() if p.is_file() else None
                for p in store.rglob('*')})
    def invoke(*args):
        result = subprocess.run(['bash', str(helper), *args], env=env,
                                capture_output=True, timeout=2)
        assert result.returncode == 0, ('helper must remain nonblocking', args, result)
        return result
    failures = []
    diagnostic = None
    for populated in (False, True):
        if populated:
            result = invoke('run-start', '--pipeline', 'fixture-pipeline')
            run = result.stdout.decode().strip()
            assert re.fullmatch('[0-9a-f]{8}', run) and result.stderr == b'', result
            event_file = next((store / 'runs').glob('*.jsonl'))
            event_file.with_suffix('.md').write_text('Historical digest fixture\n')
        before = snapshot()
        help_output = invoke('--help').stdout
        assert help_output, 'help must describe the helper'
        for args in ((), ('',), ('-h',), ('--help',), ('help',)):
            result = invoke(*args)
            assert result.stdout == help_output and result.stderr == b'', (args, result)
            assert snapshot() == before, ('help changed storage', args)
        commands = ('private-command', '--private-command', '-private-command',
                    'private-command\nsecond-line', 'private-command\rthird-line',
                    'private-command\tfourth-line', '\x1b[31mprivate-command')
        for command in commands:
            for trailing in ((), ('--run', 'private-operand', '--run', '')):
                result = invoke(command, *trailing)
                safe = (result.stdout == b'' and
                        re.fullmatch(rb'log-step: [a-z -]+\n', result.stderr) is not None and
                        b'private' not in result.stderr and
                        b'second-line' not in result.stderr and
                        b'third-line' not in result.stderr and
                        b'fourth-line' not in result.stderr)
                if not safe:
                    failures.append((populated, command, trailing, result))
                if diagnostic is None:
                    diagnostic = result.stderr
                elif result.stderr != diagnostic:
                    failures.append(('unknown-command diagnostic changed with caller text', command))
                assert snapshot() == before, ('unknown command changed storage', command, trailing)
        if populated:
            for args in (('path',), ('path', '--run', run), ('active',), ('contract',)):
                result = invoke(*args)
                assert result.stdout and result.stderr == b'', (args, result)
                assert snapshot() == before, ('read-only command changed storage', args)
            result = invoke('step', '--run', run, '--step', 'fixture-known', '--outcome', 'ok')
            assert result.stdout == b'' and result.stderr == b'', result
            result = invoke('run-end', '--run', run, '--outcome', 'completed')
            assert result.stdout == b'' and result.stderr == b'', result
            assert not (store / '.active' / run).exists()
    assert not failures, ('unknown-command diagnostics exposed caller text or control characters', failures)
PYDISPATCH
}

test_run_log_path_arguments_terminate_safely_and_preserve_storage() {
  python3 - "$PWD/scripts/log-step.sh" <<'PYPATH'
from pathlib import Path
import hashlib, os, re, shutil, subprocess, sys, tempfile
with tempfile.TemporaryDirectory(prefix='path arguments ') as temporary:
    fixture = Path(temporary)
    home, store = fixture / 'helper home', fixture / 'log store'
    (home / 'scripts').mkdir(parents=True)
    helper = home / 'scripts/log-step.sh'
    shutil.copyfile(sys.argv[1], helper)
    env = dict(os.environ, ORCHESTRAIL_HOME=str(home), ORCHESTRAIL_LOG_ROOT=str(store))
    def snapshot():
        return (store.exists(), {str(p.relative_to(store)):
                hashlib.sha256(p.read_bytes()).hexdigest() if p.is_file() else None
                for p in store.rglob('*')})
    def invoke(*args):
        return subprocess.run(['bash', str(helper), *args], env=env,
                              capture_output=True, timeout=1)
    failures = []
    for populated in (False, True):
        run = '01234567'
        if populated:
            result = invoke('run-start', '--pipeline', 'fixture-pipeline')
            run = result.stdout.decode().strip()
            assert result.returncode == 0 and re.fullmatch('[0-9a-f]{8}', run), result
            assert result.stderr == b'', result
            event_file = next((store / 'runs').glob('*.jsonl'))
            event_file.with_suffix('.md').write_text('Historical digest fixture\n')
            # A lookup of an unsafe identifier would disclose this sentinel path.
            (store / '.active/ABCDEF01').write_text('file=private-metadata-sentinel\n')
        before = snapshot()
        cases = [('--run',), ('--run', '--run'), ('--run', '--private-option'),
                 ('--run', '-private-option'), ('--run', run, '--run'),
                 ('--run', run, '--run', run), ('--run', '',),
                 ('--private-option',), ('private-positional',),
                 ('--run', run, '--private-option', 'private-operand'),
                 ('--run', run, 'private-positional'),
                 ('--private-option', '--run', run)]
        for value in ('ABCDEF01', '1234567', '123456789', '../private',
                      'private/operand', 'private\nsecond-line', 'private\rthird-line',
                      'private\tfourth-line', '\x1b[31mprivate'):
            cases.append(('--run', value))
        for args in cases:
            try:
                result = invoke('path', *args)
            except subprocess.TimeoutExpired:
                failures.append((populated, args, 'path arguments did not terminate'))
            else:
                safe = (result.returncode == 0 and result.stdout == b'' and
                        re.fullmatch(rb'log-step: path [a-z-]+ [a-z-]+\n', result.stderr) is not None and
                        b'private' not in result.stderr)
                if not safe:
                    failures.append((populated, args, result))
            assert snapshot() == before, ('malformed path changed storage', args)
        result = invoke('path')
        assert result.returncode == 0 and result.stdout == (str(store) + '\n').encode(), result
        assert result.stderr == b'' and snapshot() == before, result
        if populated:
            result = invoke('path', '--run', run)
            assert result.returncode == 0 and result.stdout == (str(event_file) + '\n').encode(), result
            assert result.stderr == b'' and snapshot() == before, result
        else:
            assert not store.exists(), 'read-only path created the absent store'
    assert not failures, ('malformed path must terminate with one safe warning', failures)
PYPATH
}

test_run_log_required_arguments_and_rejected_timing_preserve_storage() {
  python3 - "$PWD/scripts/log-step.sh" <<'PYREQUIRED'
from pathlib import Path
import hashlib, json, os, re, shlex, shutil, subprocess, sys, tempfile
with tempfile.TemporaryDirectory(prefix='required arguments ') as temporary:
    fixture = Path(temporary)
    home, store = fixture / 'helper home', fixture / 'log store'
    (home / 'workflows').mkdir(parents=True)
    (home / 'workflows/fixture-known.md').write_text('Fixture workflow\n')
    env = dict(os.environ, ORCHESTRAIL_HOME=str(home), ORCHESTRAIL_LOG_ROOT=str(store))
    helper = sys.argv[1]
    def snapshot():
        return {str(p): hashlib.sha256(p.read_bytes()).hexdigest()
                for p in store.rglob('*') if p.is_file()}
    def invoke(*args):
        result = subprocess.run(['bash', helper, *args], env=env, capture_output=True, text=True)
        assert result.returncode == 0, result
        return result
    run = invoke('run-start', '--pipeline', 'fixture-pipeline').stdout.strip()
    assert re.fullmatch('[0-9a-f]{8}', run)
    file = next((store / 'runs').glob('*.jsonl'))
    digest = file.with_suffix('.md')
    digest.write_text('Historical digest fixture\n')
    active = store / '.active' / run
    metadata = active.read_text()
    assert re.search(r'^last_epoch=[0-9]+$', metadata, re.M)
    active.write_text(re.sub(r'^last_epoch=[0-9]+$', 'last_epoch=1000', metadata, flags=re.M))
    fakebin = fixture / 'clock bin'; fakebin.mkdir()
    date = fakebin / 'date'
    date.write_text('#!/bin/sh\nif [ "$*" = "-u +%s" ]; then printf "1005\\n"; else exec '
                    + shlex.quote(shutil.which('date')) + ' "$@"; fi\n')
    date.chmod(0o755)
    env['PATH'] = str(fakebin) + os.pathsep + env['PATH']
    cases = [
        ('step', '--step', 'fixture-known', '--outcome', 'ok'),
        ('step', '--run', run, '--outcome', 'ok'),
        ('step', '--run', run, '--step', '', '--outcome', 'ok'),
        ('step', '--run', '', '--step', 'fixture-known', '--outcome', 'ok'),
        ('step', '--run', 'ABCDEF01', '--step', 'fixture-known', '--outcome', 'ok'),
        ('step', '--run', '1234567', '--step', 'fixture-known', '--outcome', 'ok'),
        ('step', '--run', run, '--step', 'fixture-known', '--outcome', 'ok', '--gate', '--tests', 'green'),
        ('run-end', '--outcome', 'completed'),
        ('run-end', '--run', run, '--outcome', ''),
        ('run-end', '--run', run, '--outcome', 'ok'),
        ('run-end', '--run', run, '--outcome', '--note', 'private-input'),
    ]
    for args in cases:
        before = snapshot()
        result = invoke(*args)
        assert result.stdout == '' and len(result.stderr.splitlines()) == 1, (args, result)
        assert 'private-input' not in result.stderr
        assert snapshot() == before, ('rejected invocation changed storage', args)
    for args in [('path', '--run', run), ('active',), ('contract',)]:
        before = snapshot()
        result = invoke(*args)
        assert result.stdout and not result.stderr
        assert snapshot() == before, ('query changed storage', args)
    result = invoke('step', '--run', run, '--step', 'fixture-known', '--outcome', 'ok',
                    '--note', '', '--subtask', '', '--blocker', '')
    assert not result.stdout and not result.stderr
    rows = [json.loads(line) for line in file.read_text().splitlines()]
    assert rows[-1]['seq'] == 1 and rows[-1]['duration_s'] == 5, rows
    assert all(field not in rows[-1] for field in ('note', 'subtask', 'blocker'))
    assert digest.read_text() == 'Historical digest fixture\n'
    result = invoke('run-end', '--run', run, '--outcome', 'completed')
    assert not result.stdout and not result.stderr and not active.exists()
PYREQUIRED
}

check "LOGPRODUCER: unknown commands emit one redacted warning without storage changes" \
  "$(test_run_log_unknown_commands_are_redacted_and_preserve_storage && echo pass || echo 'unknown-command dispatch leaked caller text or changed storage')"

check "LOGPRODUCER: malformed path arguments terminate safely without storage changes" \
  "$(test_run_log_path_arguments_terminate_safely_and_preserve_storage && echo pass || echo 'path parsing failed termination, redaction, or read-only behavior')"

check "LOGPRODUCER: mandatory arguments and rejected timing preserve storage" \
  "$(test_run_log_required_arguments_and_rejected_timing_preserve_storage && echo pass || echo 'required arguments, read-only queries, or accepted-event timing failed')"

check "LOGPRODUCER: metadata text preserves record boundaries and legacy reads" \
  "$(test_run_log_metadata_preserves_text_boundaries_and_legacy_records && echo pass || echo 'metadata text changed inherited fields or encoding controls')"
check "LOGPRODUCER: arbitrary nonempty flow survives every event" \
  "$(test_run_log_preserves_unrestricted_flow_across_events && echo pass || echo 'nonempty flow changed or was rejected during metadata persistence')"
check "LOGPRODUCER: rejected and failed steps emit one diagnostic" \
  "$(test_run_log_reports_only_one_diagnostic_on_rejection_or_write_failure && echo pass || echo 'step-name advisories duplicated rejection or filesystem diagnostics')"
check "LOGPRODUCER: fallback preserves strings and filesystem failures warn safely" \
  "$(test_run_log_fallback_and_filesystem_errors_remain_nonblocking && echo pass || echo 'fallback encoding or filesystem error behavior is incomplete')"
check "LOGPRODUCER: run-start rejects invalid complete argument sets" \
  "$(test_run_log_start_rejects_invalid_argument_sets && echo pass || echo 'invalid run-start arguments changed state or returned unsafe output')"
check "LOGPRODUCER: step rejects invalid fields before metadata changes" \
  "$(test_run_log_step_rejects_invalid_fields_without_mutation && echo pass || echo 'invalid step fields changed the event file or active metadata')"
check "LOGPRODUCER: exact legacy aliases normalize with ordered provenance" \
  "$(test_run_log_normalizes_only_exact_legacy_values && echo pass || echo 'legacy aliases or raw provenance are not exact')"
check "LOGPRODUCER: flow defaults and workflow names are handled safely" \
  "$(test_run_log_flow_defaults_and_step_name_warnings && echo pass || echo 'flow defaults or advisory step-name checks are incomplete')"
check "LOGPRODUCER: success output follows persistence and rejected closes remain active" \
  "$(test_run_log_start_and_end_persist_before_reporting_success && echo pass || echo 'run persistence, close recovery, or digest warning behavior is incomplete')"

run_lint_smoke() {
  python3 - "$1" "$PWD/scripts/log-step.sh" <<'PYLINT'
import copy
import hashlib
import shlex
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

scenario, helper = sys.argv[1:]
bash = shutil.which("bash")
base = dict(event="step", ts="2026-01-01T00:00:00Z", run_id="1234abcd",
            seq=1, pipeline="execution", flow="unknown", step="retired-workflow", outcome="ok")
with tempfile.TemporaryDirectory(prefix="run-log-lint-") as scratch:
    root = Path(scratch) / 'store'
    env = dict(os.environ, ORCHESTRAIL_LOG_ROOT=str(root))
    def snapshot():
        hashes = {}
        for path in root.rglob('*'):
            if path.is_symlink():
                hashes[str(path)] = ('symlink', os.readlink(path))
            elif path.is_file():
                try:
                    hashes[str(path)] = hashlib.sha256(path.read_bytes()).hexdigest()
                except PermissionError:
                    hashes[str(path)] = ('unreadable', path.stat().st_mode, path.stat().st_size)
        return hashes
    def invoke(*args, extra=None):
        before_read = snapshot()
        result = subprocess.run([bash, helper, 'lint', *args], env=env | (extra or {}),
                                text=True, capture_output=True, timeout=10)
        assert snapshot() == before_read, "lint changed historical fixture checksums"
        assert result.returncode == 0, result
        try:
            rows = [json.loads(line) for line in result.stdout.splitlines()]
        except ValueError as error:
            raise AssertionError('lint must emit only JSON objects') from error
        assert rows and rows[-1].get('kind') == 'summary', result
        assert sum(r.get('kind') == 'summary' for r in rows) == 1, rows
        assert set(rows[-1]) == {'kind', 'status', 'files', 'lines', 'invalid_lines', 'violations'}, rows
        for row in rows[:-1]:
            assert set(row) == {'kind', 'file', 'line', 'field', 'code'}, row
            assert row['kind'] == 'violation', row
            assert row['code'] in {'invalid-json', 'invalid-object', 'missing-field', 'invalid-type',
                                   'invalid-enum', 'invalid-integer', 'empty-flow'}, row
        return rows, result.stderr
    def summary(rows, files, lines, invalid=0, violations=0, status='ok'):
        assert rows[-1] == dict(kind='summary', status=status, files=files, lines=lines,
                               invalid_lines=invalid, violations=violations), rows
    def write(name, rows, final=True):
        (root / 'runs').mkdir(parents=True, exist_ok=True)
        path = root / 'runs' / name
        path.write_text('\n'.join(json.dumps(r) if not isinstance(r, str) else r for r in rows)
                        + ('\n' if final else ''))
        return path
    if scenario == 'selection':
        rows, _ = invoke(); summary(rows, 0, 0); assert not root.exists()
        a = write('a-1234abcd.jsonl', [base])
        b = write('b-1234abcd.jsonl', [base])
        c = write('c-deadbeef.jsonl', [dict(base, tests='secret-bad-enum')])
        (root / '.active').mkdir(); (root / '.active' / '1234abcd').write_text('opaque metadata')
        (root / 'runs' / 'a-1234abcd.md').write_text('opaque digest')
        before = {str(p): p.read_bytes() for p in root.rglob('*') if p.is_file()}
        for args in [(), ('--all',)]:
            rows, err = invoke(*args); summary(rows, 3, 3, 1, 1); assert not err
            assert rows[0]['file'] == str(c)
        rows, _ = invoke('1234abcd'); summary(rows, 2, 2)
        rows, _ = invoke('00000000'); summary(rows, 0, 0)
        for args in [('bad-secret',), ('--all', '1234abcd'), ('1234abcd', 'deadbeef'), ('--other',)]:
            rows, err = invoke(*args); summary(rows, 0, 0, status='unavailable'); assert err
            assert 'bad-secret' not in err
        assert before == {str(p): p.read_bytes() for p in root.rglob('*') if p.is_file()}
    elif scenario == 'diagnostics':
        a = write('a-1234abcd.jsonl', ['{secret', [], {}, dict(base, flow='', tests='secret', stops=-1),
                                     '', '{} {}', base], final=False)
        b = write('b-deadbeef.jsonl', [dict(base, outcome='completed')])
        rows, err = invoke('--all'); assert not err
        assert [(r['file'], r['line']) for r in rows[:-1]] == sorted((r['file'], r['line']) for r in rows[:-1])
        assert 'secret' not in json.dumps(rows)
        issues = {(r['line'], r['field'], r['code']) for r in rows[:-1] if r['file'] == str(a)}
        for issue in [(1, 'record', 'invalid-json'), (2, 'record', 'invalid-object'),
                      (4, 'flow', 'empty-flow'), (4, 'tests', 'invalid-enum'),
                      (4, 'stops', 'invalid-integer'), (5, 'record', 'invalid-json'), (6, 'record', 'invalid-json')]:
            assert issue in issues, (issue, rows)
        assert any(r['line'] == 3 and r['field'] == 'event' and r['code'] == 'missing-field' for r in rows[:-1])
        summary(rows, 2, 8, 7, len(rows)-1)
        again, _ = invoke('--all'); assert again == rows
        a.write_bytes(json.dumps(base).encode().replace(b'unknown', b'un\x00known') + b'\n')
        rows, err = invoke('1234abcd'); assert not err
        summary(rows, 1, 1, 1, 1)
        assert rows[0]['code'] == 'invalid-json', rows
        malformed = []
        for literal in ['01', '+1', '.1', '1.', 'NaN', 'Infinity', '-Infinity', '1e', '1e+', '--1']:
            malformed.append(json.dumps(base)[:-1] + ', "optional": {"value": ' + literal + '}}')
        a.write_text('\n'.join(malformed) + '\n')
        rows, err = invoke('1234abcd'); assert not err
        summary(rows, 1, len(malformed), len(malformed), len(malformed))
        assert all(r['field'] == 'record' and r['code'] == 'invalid-json' for r in rows[:-1]), rows
    elif scenario == 'fields':
        records, expected = [], []
        def case(record, field, code):
            records.append(record); expected.append((len(records), field, code))
        for event in ['run-start', 'step', 'run-end']:
            valid = dict(base, event=event, outcome='completed' if event == 'run-end' else 'ok')
            records.append(valid)
            for field in ['event', 'ts', 'run_id', 'seq', 'pipeline', 'flow'] + (['step', 'outcome'] if event == 'step' else ['outcome'] if event == 'run-end' else []):
                r = copy.deepcopy(valid); del r[field]; case(r, field, 'missing-field')
                case(dict(valid, **{field: None}), field, 'invalid-type')
        for field, values in {'outcome':['completed','implemented','restarted','needs-work','OK',''],
                              'gate':['PASS','NEEDS WORK','NEEDS WORK: secret','escalated','NEEDS WORKING',''],
                              'tests':['secret',''], 'promoted':['secret','']}.items():
            for value in values: case(dict(base, **{field:value}), field, 'invalid-enum')
            case(dict(base, **{field:False}), field, 'invalid-type')
        for field in ['seq','duration_s','stops','escalations','decisions','questions','fix_tasks','amendments','files']:
            for value in [-1, 0.5, 9007199254740992]: case(dict(base, **{field:value}), field, 'invalid-integer')
            for value in ['0', None, True]: case(dict(base, **{field:value}), field, 'invalid-type')
            records.extend([dict(base, **{field:0}), dict(base, **{field:9007199254740991})])
        case(dict(base, event='secret'), 'event', 'invalid-enum')
        for literal in ['9007199254740991.1', '9007199254740992', '1e1000000', '1e-1000000', '-1e0']:
            records.append(json.dumps(dict(base, stops=0)).replace('"stops": 0', '"stops": ' + literal))
            expected.append((len(records), 'stops', 'invalid-integer'))
        for literal in ['1.0', '1e0', '1E+0', '-0', '9007199254740991.000', '90071992547409910e-1', '0e1000000', '0e-1000000']:
            records.append(json.dumps(dict(base, stops=0)).replace('"stops": 0', '"stops": ' + literal))
        for value in [False, 3, [], {}]: case(dict(base, event=value), 'event', 'invalid-type')
        for field, values in {'outcome':['ok','blocked','failed','skipped','deferred'], 'gate':['pass','fail','n-a','needs-work','ready'],
                              'tests':['red','green','n-a','failed','not-run','pinned'], 'promoted':['yes','no']}.items():
            records.extend(dict(base, **{field:v}) for v in values)
        records.extend(dict(base, event='run-end', outcome=v) for v in ['completed','stopped','failed','abandoned'])
        write('a-1234abcd.jsonl', records)
        rows, err = invoke(); assert not err
        actual = [(r['line'], r['field'], r['code']) for r in rows[:-1]]
        assert sorted(actual) == sorted(expected), (actual, expected)
        summary(rows, 1, len(records), len({e[0] for e in expected}), len(expected))
    elif scenario == 'availability':
        write('a-1234abcd.jsonl', [base])
        bin_dir = Path(scratch) / 'bin'; bin_dir.mkdir()
        for name in ['dirname', 'sort']:
            os.symlink(shutil.which(name), bin_dir / name)
        rows, err = invoke(extra={'PATH':str(bin_dir)}); summary(rows, 0, 0, status='unavailable'); assert err
        jq = bin_dir / 'jq'; jq.write_text('#!/bin/sh\nexit 7\n'); jq.chmod(0o755)
        rows, err = invoke(extra={'PATH':str(bin_dir)}); summary(rows, 0, 0, status='unavailable'); assert err
        jq.unlink()
        unreadable = write('b-1234abcd.jsonl', [base]); unreadable.chmod(0)
        rows, err = invoke(); summary(rows, 1, 1, status='partial'); assert err
        unreadable.chmod(0o600)
        dangling = root / 'runs' / 'c-1234abcd.jsonl'
        dangling.symlink_to(root / 'missing')
        rows, err = invoke(); summary(rows, 2, 2, status='partial'); assert err
        dangling.unlink()
        (root / 'runs').chmod(0)
        rows, err = invoke(); summary(rows, 0, 0, status='unavailable'); assert err
        (root / 'runs').chmod(0o700)
        jq.write_text('#!/bin/sh\ncase \"$*\" in *-Rsc*) exit 7;; esac\nexec ' + shutil.which('jq') + ' \"$@\"\n')
        jq.chmod(0o755)
        rows, err = invoke(extra={'PATH':str(bin_dir)}); summary(rows, 0, 0, status='unavailable'); assert err
        # Fail only on the second physical line of a single selected file.
        write('a-1234abcd.jsonl', [dict(base, tests='BAD'), base, base])
        jq.write_text('#!/bin/sh\ncase "$*" in *"--argjson line 2"*) exit 7;; esac\nexec '
                      + shlex.quote(shutil.which('jq')) + ' "$@"\n')
        rows, err = invoke('1234abcd', extra={'PATH':str(bin_dir)})
        summary(rows, 2, 2, 1, 1, status='partial'); assert err
        assert [(r['line'], r['field'], r['code']) for r in rows[:-1]] == [(1, 'tests', 'invalid-enum')]
PYLINT
}

test_run_log_lint_selects_files_and_preserves_storage() { run_lint_smoke selection; }
test_run_log_lint_emits_ordered_redacted_diagnostics() { run_lint_smoke diagnostics; }
test_run_log_lint_validates_fields_and_shared_vocabulary() { run_lint_smoke fields; }
test_run_log_lint_reports_unavailable_and_partial_checks() { run_lint_smoke availability; }

check "Run-log lint selects files and preserves storage" \
  "$(test_run_log_lint_selects_files_and_preserves_storage && echo pass || echo 'lint selection or immutable storage contract failed')"
check "Run-log lint emits ordered redacted diagnostics" \
  "$(test_run_log_lint_emits_ordered_redacted_diagnostics && echo pass || echo 'lint diagnostics or distinct-line counts failed')"
check "Run-log lint validates fields and shared vocabulary" \
  "$(test_run_log_lint_validates_fields_and_shared_vocabulary && echo pass || echo 'lint field vocabulary or types failed')"
check "Run-log lint reports unavailable and partial checks" \
  "$(test_run_log_lint_reports_unavailable_and_partial_checks && echo pass || echo 'lint availability status or examined counts failed')"

# Correlated event checks use only disposable stores, including injected I/O failures.
run_correlated_event_smoke() {
  python3 - "$REPO_ROOT" "$1" <<'PYCORRELATED'
from __future__ import annotations
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import json, os, re, shlex, shutil, subprocess, sys, tempfile, time, uuid
root, scenario = Path(sys.argv[1]), sys.argv[2]
with tempfile.TemporaryDirectory(prefix='correlated events ') as temporary:
    fixture = Path(temporary)
    store = fixture/'private store'
    environment = dict(os.environ, ORCHESTRAIL_LOG_ROOT=str(store), ORCHESTRAIL_HOME=str(root))
    helper = root/'scripts/log-step.sh'
    def invoke(*args: object, env: dict[str, str] | None = None) -> subprocess.CompletedProcess[str]:
        result = subprocess.run(['bash',str(helper),*map(str,args)], env=env or environment,
                                capture_output=True,text=True)
        assert result.returncode == 0, result
        return result
    def start() -> str:
        result = invoke('run-start','--pipeline','correlation-probe')
        assert re.fullmatch('[0-9a-f]{8}\n',result.stdout), result
        return result.stdout.strip()
    def path(run: str) -> Path:
        return Path(invoke('path','--run',run).stdout.strip())
    def rows(run: str) -> list[dict[str, object]]:
        return [json.loads(line) for line in path(run).read_text().splitlines()]
    def snapshot() -> dict[str, bytes]:
        return {str(p.relative_to(store)):p.read_bytes() for p in store.rglob('*') if p.is_file()}
    session, agent = uuid.uuid4().hex, uuid.uuid4().hex
    now = time.time_ns() // 1_000_000
    def arguments(run: str, checkpoint: str, **changes: object) -> list[str]:
        fields = dict(run=run,step='dry-run',outcome='ok',session_id=session,agent_id=agent,
                      checkpoint_id=checkpoint,span_start_ms=str(now-20000),span_end_ms=str(now-10000),
                      timing_source='hook',boundary='subagent')
        fields.update(changes)
        return ['step',*[part for key,value in fields.items() if value is not None
                         for part in ('--'+key.replace('_','-'),str(value))]]
    def accepted(result: subprocess.CompletedProcess[str], run: str, checkpoint: str, duplicate: bool = False) -> dict[str, object]:
        assert result.stdout.strip(), ('missing accepted receipt',result.stderr)
        receipt = json.loads(result.stdout)
        assert receipt == dict(kind='accepted',run_id=run,session_id=session,agent_id=agent,
                               checkpoint_id=checkpoint,seq=receipt['seq'],duplicate=duplicate), receipt
        assert isinstance(receipt['seq'],int) and receipt['seq'] > 0, receipt
        assert not result.stderr, result.stderr
        return receipt
    def reject(result: subprocess.CompletedProcess[str], before: dict[str, bytes]) -> None:
        assert not result.stdout, result.stdout
        assert len(result.stderr.splitlines()) == 1 and result.stderr.startswith('log-step:'), result.stderr
        assert snapshot() == before, 'rejected delivery changed active state or events'
    run = start()
    checkpoint = uuid.uuid4().hex
    if scenario == 'concurrent':
        other = start()
        deliveries = [(run,uuid.uuid4().hex),(other,uuid.uuid4().hex),(run,uuid.uuid4().hex)]
        # Duplicate each identity concurrently; one new acceptance and one replay per identity.
        with ThreadPoolExecutor(max_workers=6) as pool:
            results = list(pool.map(lambda pair: invoke(*arguments(*pair)),deliveries*2))
        for pair in deliveries:
            receipts = [json.loads(r.stdout) for p,r in zip(deliveries*2,results) if p==pair and r.stdout]
            assert len(receipts)==2, ('missing concurrent receipts',results)
            assert sorted(r['duplicate'] for r in receipts)==[False,True],receipts
            assert len({r['seq'] for r in receipts})==1,receipts
        for selected in (run,other):
            records=rows(selected)
            assert [r['seq'] for r in records]==list(range(len(records))),records
            assert {r['checkpoint_id'] for r in records[1:]}=={c for r,c in deliveries if r==selected}
            assert all(r['run_id']==selected for r in records)
    elif scenario == 'duplicates':
        original = accepted(invoke(*arguments(run,checkpoint)),run,checkpoint)
        before=snapshot()
        replay=accepted(invoke(*arguments(run,checkpoint)),run,checkpoint,True)
        assert replay['seq']==original['seq'] and snapshot()==before
        reject(invoke(*arguments(run,checkpoint,outcome='failed')),before)
        earlier=uuid.uuid4().hex
        accepted(invoke(*arguments(run,earlier,span_start_ms=now-40000,span_end_ms=now-30000)),run,earlier)
        assert [r['checkpoint_id'] for r in rows(run)[1:]]==[checkpoint,earlier]
        assert [r['duration_s'] for r in rows(run)[1:]]==[10,10]
    elif scenario == 'invalid':
        accepted(invoke(*arguments(run,checkpoint)),run,checkpoint)
        before=snapshot()
        bad_cases=[dict(session_id=None),dict(agent_id=''),dict(checkpoint_id='../secret'),
                   dict(session_id='private\nsecret'),dict(span_start_ms='-1'),dict(span_start_ms='01'),
                   dict(span_end_ms=str(now-21000)),dict(span_end_ms='9007199254740992'),
                   dict(span_end_ms=None),dict(span_start_ms='1.5'),dict(timing_source='inferred'),
                   dict(boundary='guess'),dict(parent_checkpoint_id=''),dict(step='unknown'),
                   dict(outcome='secret'),dict(stops='-1')]
        for changes in bad_cases:
            reject(invoke(*arguments(run,uuid.uuid4().hex,**changes)),before)
        later=uuid.uuid4().hex
        receipt=accepted(invoke(*arguments(run,later,span_start_ms=now,span_end_ms=now)),run,later)
        assert receipt['seq']==2 and rows(run)[-1]['duration_s']==0
    elif scenario == 'boundaries':
        first=rows(run)[0]
        assert isinstance(first.get('ts_ms'),int), ('missing executable millisecond run boundary',first)
        assert abs(first['ts_ms']-now)<5000,first
        receipt=accepted(invoke(*arguments(run,checkpoint,span_start_ms=now-125,span_end_ms=now)),run,checkpoint)
        record=rows(run)[-1]
        assert record['span_end_ms']-record['span_start_ms']==125,record
        assert record['duration_s']==0,record
        event_file=path(run)
        invoke('run-end','--run',run,'--outcome','completed')
        last=json.loads(event_file.read_text().splitlines()[-1])
        assert isinstance(last.get('ts_ms'),int) and last['ts_ms']>=first['ts_ms'],last
        assert 'span_start_ms' not in first and 'span_start_ms' not in last
    elif scenario == 'clock_format':
        # Exercise executable Unix clock stamps at a fraction with leading zeros.
        # Some coreutils versions format %3N as 650 for 006500000 nanoseconds.
        # The shim answers the helper's formats for 1700000000.006500000 on any host.
        shim=fixture/'clock commands'; shim.mkdir()
        real_date=shutil.which('date'); assert real_date
        (shim/'date').write_text('#!/bin/bash\ncase "$*" in\n'
                                "  '-u +%s%N') echo 1700000000006500000 ;;\n"
                                "  '-u +%s') echo 1700000000 ;;\n"
                                "  '-u +%Y-%m-%dT%H:%M:%SZ') echo 2023-11-14T22:13:20Z ;;\n"
                                '  *) exec '+shlex.quote(real_date)+' "$@" ;;\nesac\n')
        (shim/'date').chmod(0o755)
        environment=dict(environment,PATH=str(shim)+':'+os.environ['PATH'])
        pinned=start()
        event_file=path(pinned)
        invoke('step','--run',pinned,'--step','dry-run','--outcome','ok')
        invoke('run-end','--run',pinned,'--outcome','completed')
        stamps=[json.loads(line)['ts_ms'] for line in event_file.read_text().splitlines()]
        assert stamps==[1700000000006]*3,stamps
    elif scenario == 'waiting':
        accepted(invoke(*arguments(run,checkpoint)),run,checkpoint)
        assert rows(run)[-1]['span_kind']=='work'
        child=uuid.uuid4().hex
        accepted(invoke(*arguments(run,child,span_kind='waiting',parent_checkpoint_id=checkpoint)),run,child)
        assert rows(run)[-1]['span_kind']=='waiting' and rows(run)[-1]['parent_checkpoint_id']==checkpoint
        before=snapshot()
        reject(invoke(*arguments(run,uuid.uuid4().hex,span_kind='guessed')),before)
        reject(invoke(*arguments(run,child,parent_checkpoint_id=child)),before)
        reject(invoke(*arguments(run,checkpoint,agent_id=uuid.uuid4().hex)),before)
        unknown=uuid.uuid4().hex
        result=invoke(*arguments(run,unknown,step='unknown',boundary='session',agent_id=session))
        receipt=json.loads(result.stdout)
        assert receipt['kind']=='accepted' and receipt['agent_id']==session and not result.stderr,result
        diagnostics=[json.loads(line) for line in invoke('lint','--all').stdout.splitlines()]
        assert diagnostics[-1]['invalid_lines']==0,diagnostics
    elif scenario == 'lint':
        accepted(invoke(*arguments(run,checkpoint)),run,checkpoint)
        legacy=invoke('step','--run',run,'--step','dry-run','--outcome','ok')
        assert not legacy.stdout and not legacy.stderr
        historical=rows(run)
        assert 'checkpoint_id' not in historical[-1]
        before=snapshot()
        result=invoke('lint','--all')
        diagnostics=[json.loads(line) for line in result.stdout.splitlines()]
        assert diagnostics[-1]['invalid_lines']==0,diagnostics
        assert snapshot()==before
        # New optional fields must be linted together; old records remain valid.
        malformed=dict(historical[1],span_end_ms=now-21000)
        with path(run).open('a') as stream: stream.write(json.dumps(malformed)+'\n')
        malformed=dict(historical[1]); del malformed['session_id']
        with path(run).open('a') as stream: stream.write(json.dumps(malformed)+'\n')
        before=snapshot()
        diagnostics=[json.loads(line) for line in invoke('lint','--all').stdout.splitlines()]
        assert diagnostics[-1]['invalid_lines']==2,diagnostics
        assert snapshot()==before
        # jq regex end anchors can match before a final newline; require the
        # entire historical identity to match the producer's ASCII contract.
        malformed=dict(historical[1],session_id=session+'\n')
        with path(run).open('a') as stream: stream.write(json.dumps(malformed)+'\n')
        before=snapshot()
        diagnostics=[json.loads(line) for line in invoke('lint','--all').stdout.splitlines()]
        assert diagnostics[-1]['invalid_lines']==3,diagnostics
        assert snapshot()==before
    elif scenario in ('append_retry','metadata_retry'):
        event_file=path(run)
        original=event_file.read_bytes()
        env=environment
        if scenario=='append_retry':
            event_file.unlink(); event_file.mkdir()
        else:
            shim=fixture/'commands'; shim.mkdir()
            real_mv=shutil.which('mv')
            (shim/'mv').write_text('#!/bin/bash\nfor arg in "$@"; do\n'
                '  [ "$arg" != "$CORRELATION_DENY_DEST" ] || exit 1\ndone\n'
                'exec '+str(real_mv)+' "$@"\n')
            (shim/'mv').chmod(0o755)
            env=dict(environment,PATH=str(shim)+':'+os.environ['PATH'],
                     CORRELATION_DENY_DEST=str(store/'.active'/run))
        before=snapshot()
        reject(invoke(*arguments(run,checkpoint),env=env),before)
        if scenario=='append_retry':
            event_file.rmdir(); event_file.write_bytes(original)
        receipt=accepted(invoke(*arguments(run,checkpoint)),run,checkpoint)
        assert receipt['seq']==1
        accepted(invoke(*arguments(run,checkpoint)),run,checkpoint,True)
        assert len(rows(run))==2,rows(run)
        if scenario=='append_retry':
            # Fail inside emit_json after real bytes reached the event inode.
            partial_run=start(); partial_checkpoint=uuid.uuid4().hex
            partial_file=path(partial_run); original_size=partial_file.stat().st_size
            shim=fixture/'partial commands'; shim.mkdir()
            real_jq=shutil.which('jq'); assert real_jq
            (shim/'jq').write_text('#!/bin/bash\nif [ "${1:-}" = -Rn ] && [[ "$*" = *from_entries* ]]; then\n  input="$(cat)"\n  if printf \'%s\\n\' "$input" | grep -q \'^event=step$\'; then\n    printf \'{"partial":\'\n    wc -c < "$CORRELATION_EVENT_FILE" > "$CORRELATION_PARTIAL_SIZE"\n    exit 1\n  fi\n  printf \'%s\\n\' "$input" | '+shlex.quote(real_jq)+' "$@"\n  exit $?\nfi\nexec '+shlex.quote(real_jq)+' "$@"\n')
            (shim/'jq').chmod(0o755)
            size_probe=fixture/'observed partial size'
            env=dict(environment,PATH=str(shim)+':'+os.environ['PATH'],
                     CORRELATION_EVENT_FILE=str(partial_file),CORRELATION_PARTIAL_SIZE=str(size_probe))
            before=snapshot()
            reject(invoke(*arguments(partial_run,partial_checkpoint),env=env),before)
            assert int(size_probe.read_text())>original_size, 'failure occurred before actual append'
            receipt=accepted(invoke(*arguments(partial_run,partial_checkpoint)),partial_run,partial_checkpoint)
            assert receipt['seq']==1
            accepted(invoke(*arguments(partial_run,partial_checkpoint)),partial_run,partial_checkpoint,True)
            assert len(rows(partial_run))==2,rows(partial_run)
    elif scenario=='contract':
        contract=dict(line.split('=',1) for line in invoke('contract').stdout.splitlines())
        for key in ('hook.required','hook.identity_pattern','hook.timing_source','hook.boundary'):
            assert key in contract, ('missing additive runtime contract',key)
        checkout=fixture/'checkout'
        for name in ('scripts/log-step.sh','scripts/validate-contracts.sh','scripts/physical-tmpdir.sh','rules/contract-run-log.md'):
            target=checkout/name; target.parent.mkdir(parents=True,exist_ok=True); shutil.copy2(root/name,target)
        def gate() -> subprocess.CompletedProcess[str]:
            return subprocess.run(['bash',str(checkout/'scripts/validate-contracts.sh'),
                                   '--run-log-contract-only'],capture_output=True,text=True)
        assert gate().returncode==0
        rule=checkout/'rules/contract-run-log.md'; original=rule.read_text()
        rule.write_text(re.sub(r'^\| `hook.required` .*\n','',original,flags=re.M))
        result=gate(); assert result.returncode!=0 and 'hook.required' in result.stdout,result
        rule.write_text(original)
        copied=checkout/'scripts/log-step.sh'
        copied.write_text(re.sub(r'^  \[hook.required\].*\n','',copied.read_text(),flags=re.M))
        result=gate(); assert result.returncode!=0 and 'hook.required' in result.stdout,result
PYCORRELATED
}
test_run_log_correlated_concurrent_runs_preserve_identity() { run_correlated_event_smoke concurrent; }
test_run_log_correlated_duplicates_and_out_of_order_are_idempotent() { run_correlated_event_smoke duplicates; }
test_run_log_correlated_invalid_fields_preserve_accepted_state() { run_correlated_event_smoke invalid; }
test_run_log_correlated_lint_accepts_legacy_and_rejects_invalid_spans() { run_correlated_event_smoke lint; }
test_run_log_correlated_append_failure_allows_retry() { run_correlated_event_smoke append_retry; }
test_run_log_correlated_metadata_failure_allows_retry() { run_correlated_event_smoke metadata_retry; }
test_run_log_correlated_waiting_and_parent_identity_are_explicit() { run_correlated_event_smoke waiting; }
test_run_log_correlated_clock_boundaries_preserve_milliseconds() { run_correlated_event_smoke boundaries; }
test_run_log_correlated_clock_fraction_preserves_leading_zeros() { run_correlated_event_smoke clock_format; }
test_run_log_correlated_contract_detects_bidirectional_drift() { run_correlated_event_smoke contract; }
check "test_run_log_correlated_concurrent_runs_preserve_identity" \
  "$(test_run_log_correlated_concurrent_runs_preserve_identity && echo pass || echo 'concurrent correlated attribution failed')"
check "test_run_log_correlated_duplicates_and_out_of_order_are_idempotent" \
  "$(test_run_log_correlated_duplicates_and_out_of_order_are_idempotent && echo pass || echo 'correlated retry or out-of-order delivery failed')"
check "test_run_log_correlated_invalid_fields_preserve_accepted_state" \
  "$(test_run_log_correlated_invalid_fields_preserve_accepted_state && echo pass || echo 'invalid correlation changed accepted state')"
check "test_run_log_correlated_lint_accepts_legacy_and_rejects_invalid_spans" \
  "$(test_run_log_correlated_lint_accepts_legacy_and_rejects_invalid_spans && echo pass || echo 'correlated lint compatibility failed')"
check "test_run_log_correlated_append_failure_allows_retry" \
  "$(test_run_log_correlated_append_failure_allows_retry && echo pass || echo 'append failure lost a checkpoint')"
check "test_run_log_correlated_metadata_failure_allows_retry" \
  "$(test_run_log_correlated_metadata_failure_allows_retry && echo pass || echo 'metadata failure lost or duplicated a checkpoint')"
check "test_run_log_correlated_contract_detects_bidirectional_drift" \
  "$(test_run_log_correlated_contract_detects_bidirectional_drift && echo pass || echo 'correlated schema drift was not detected')"

check "test_run_log_correlated_clock_boundaries_preserve_milliseconds" \
  "$(test_run_log_correlated_clock_boundaries_preserve_milliseconds && echo pass || echo 'millisecond run boundaries missing')"
check "test_run_log_correlated_clock_fraction_preserves_leading_zeros" \
  "$(test_run_log_correlated_clock_fraction_preserves_leading_zeros && echo pass || echo 'clock fraction lost leading zeros')"
check "test_run_log_correlated_waiting_and_parent_identity_are_explicit" \
  "$(test_run_log_correlated_waiting_and_parent_identity_are_explicit && echo pass || echo 'waiting and parent identity contract failed')"
# Private producer regressions use disposable active metadata and public commands only.
run_private_producer_smoke() {
  python3 - "$REPO_ROOT" "$1" <<'PYPRIVATE'
from pathlib import Path
import json
import os
import re
import shlex
import shutil
import stat
import subprocess
import sys
import tempfile
import time
root, scenario = Path(sys.argv[1]), sys.argv[2]
with tempfile.TemporaryDirectory(prefix='private producer ') as temporary:
    fixture = Path(temporary)
    store = fixture/'store'
    environment = dict(os.environ, ORCHESTRAIL_HOME=str(root), ORCHESTRAIL_LOG_ROOT=str(store))
    helper = root/'scripts/log-step.sh'
    def invoke(*args: str | int, env: dict[str, str] | None = None,
               mask: int = 0o022) -> subprocess.CompletedProcess[str]:
        result = subprocess.run(['bash',str(helper),*map(str,args)], env=env or environment,
                                capture_output=True,text=True,umask=mask)
        assert result.returncode == 0, result
        return result
    def start(mask: int = 0o022, env: dict[str, str] | None = None) -> str:
        result = invoke('run-start','--pipeline','private-probe',mask=mask,env=env)
        assert re.fullmatch('[0-9a-f]{8}\n',result.stdout) and not result.stderr, result
        return result.stdout.strip()
    def snapshot() -> dict[str, tuple[bytes, int]]:
        return {str(path.relative_to(store)):(path.read_bytes(),stat.S_IMODE(path.stat().st_mode))
                for path in store.rglob('*') if path.is_file()}
    now = time.time_ns()//1_000_000
    def arguments(run: str, checkpoint: str = 'checkpoint', **changes: object) -> list[str]:
        fields = dict(run=run,step='dry-run',outcome='ok',session_id='session',agent_id='agent',
                      checkpoint_id=checkpoint,span_start_ms=now-10,span_end_ms=now,
                      timing_source='hook',boundary='subagent')
        fields.update(changes)
        return ['step',*[part for key,value in fields.items()
                         for part in ('--'+key.replace('_','-'),str(value))]]
    def identity(run: str, checkpoint: str = 'checkpoint', **changes: object) -> dict[str, object]:
        expected = dict(kind='accepted',run_id=run,session_id='session',agent_id='agent',
                        checkpoint_id=checkpoint,duplicate=False)
        expected.update(changes)
        return expected
    def receipt(result: subprocess.CompletedProcess[str], expected: dict[str, object],
                seq: int | None = None) -> dict[str, object]:
        parsed = json.loads(result.stdout)
        assert type(parsed['seq']) is int and 0 < parsed['seq'] <= 9007199254740991, parsed
        expected = dict(expected,seq=parsed['seq'] if seq is None else seq)
        assert parsed == expected, (parsed,expected)
        return parsed
    failures = []
    if scenario == 'cache':
        run = start()
        first = invoke(*arguments(run))
        receipt(first,identity(run),seq=1)
        assert not first.stderr, first
        active = store/'.active'/run
        original = active.read_text()
        key = 'accepted|session|checkpoint='
        line = next(line for line in original.splitlines() if line.startswith(key))
        encoded = line[len(key):]
        cached = json.loads(encoded.replace('%0A','\n').replace('%25','%'))
        def cache_text(seq: str) -> str:
            return '{"arguments":'+json.dumps(cached['arguments'])+',"seq":'+seq+'}'
        cases = [(label,cache_text(token)) for label,token in (
            ('zero','0'),('exponent','1e0'),('negative','-1'),('fraction','1.5'),
            ('rounded-fraction','1.00000000000000000001'),('string','"1"'),
            ('boolean','true'),('null','null'),('array','[1]'),('overflow','9007199254740992'))]
        valid = cache_text('1')
        cases += [('multiple-objects',valid+' '+valid),('object-array','['+valid+']'),
                  ('object-boolean','false'),('object-null','null'),('trailing-junk',valid+' cache-secret'),
                  ('arguments-array','{"arguments":[],"seq":1}'),
                  ('arguments-null','{"arguments":null,"seq":1}'),
                  ('arguments-conflict',json.dumps(dict(cached,arguments=dict(cached['arguments'],outcome='failed')))),
                  ('missing-sequence',json.dumps(dict(arguments=cached['arguments'])))]
        cases += [('nul-after-object',valid+'\x00'),('nul-sequence',cache_text('1\x00')),
                  ('nul-key',valid.replace('"seq"','"se\x00q"')),
                  ('nul-string-value',valid.replace('dry-run','dry-\x00run'))]
        for label,value in cases:
            replacement = key+value.replace('%','%25').replace('\n','%0A')
            active.write_text(original.replace(line,replacement))
            before = snapshot()
            result = invoke(*arguments(run))
            safe_warning = (len(result.stderr.splitlines()) == 1 and
                            re.fullmatch(r'log-step: [A-Za-z0-9 _-]+\n',result.stderr) is not None and
                            not any(secret in result.stderr for secret in ('cache-secret',str(fixture),value)))
            if result.stdout or not safe_warning or snapshot() != before:
                failures.append((label,result.stdout,result.stderr,'unchanged',snapshot()==before))
        for token in ('1','9007199254740991'):
            value = cache_text(token)
            active.write_text(original.replace(line,key+value))
            before = snapshot()
            result = invoke(*arguments(run))
            receipt(result,identity(run,duplicate=True),seq=int(token))
            assert not result.stderr and snapshot() == before, (token,result)
        escaped_key = cache_text('1').replace('"seq"',r'"\u0073eq"')
        active.write_text(original.replace(line,key+escaped_key))
        before = snapshot()
        result = invoke(*arguments(run))
        receipt(result,identity(run,duplicate=True),seq=1)
        assert not result.stderr and snapshot() == before, result
        preserved = arguments(run,'escaped-values',note='literal%00%0A%25 and "\\u0000"\nbackslash\\')
        result = invoke(*preserved)
        receipt(result,identity(run,'escaped-values'),seq=2)
        assert not result.stderr, result
        before = snapshot()
        result = invoke(*preserved)
        receipt(result,identity(run,'escaped-values',duplicate=True),seq=2)
        assert not result.stderr and snapshot() == before, result
        assert not failures, ('invalid private accepted cache established acceptance or mutated storage',failures)
    elif scenario == 'permissions':
        commands = fixture/'commands'
        commands.mkdir()
        mode_log = fixture/'replacement modes'
        real_mv = shutil.which('mv')
        assert real_mv
        mode_read = shlex.quote(sys.executable)+' -I -c '+shlex.quote(
            'import os, sys; print(format(os.stat(sys.argv[1]).st_mode & 0o7777, "o"))')
        (commands/'mv').write_text('#!/bin/bash\n'
            'case "$2" in "$ORCHESTRAIL_LOG_ROOT"/.active/*)\n'
            '  '+mode_read+' "$1" >> "$PRIVATE_MODE_LOG" ;;\nesac\n'
            'exec '+shlex.quote(real_mv)+' "$@"\n')
        (commands/'mv').chmod(0o755)
        env = dict(environment,PATH=str(commands)+':'+os.environ['PATH'],PRIVATE_MODE_LOG=str(mode_log))
        nojq = fixture/'without jq'
        nojq.mkdir()
        for utility in ('bash','dirname','mkdir','od','tr','date','cat','uname','touch','grep',
                        'mv','sed','head','rm','wc','flock','stat'):
            executable = str(commands/'mv') if utility == 'mv' else shutil.which(utility)
            assert executable, utility
            (nojq/utility).symlink_to(executable)
        nojq_env = dict(env,PATH=str(nojq))
        assert not shutil.which('jq',path=nojq_env['PATH'])
        for mask in (0o002,0o000):
            for legacy_env in (env,nojq_env):
                run = start(mask=mask,env=legacy_env)
                active = store/'.active'/run
                event = Path(invoke('path','--run',run).stdout.strip())
                event_mode = stat.S_IMODE(event.stat().st_mode)
                def private(label: str) -> None:
                    mode = stat.S_IMODE(active.stat().st_mode)
                    if mode != 0o600:
                        failures.append((oct(mask),'jq' if legacy_env is env else 'no-jq',label,oct(mode)))
                    assert stat.S_IMODE(event.stat().st_mode) == event_mode, 'event permissions changed'
                private('run-start')
                for index in range(2):
                    result = invoke(*arguments(run,'checkpoint-'+str(index)),env=env,mask=mask)
                    receipt(result,identity(run,'checkpoint-'+str(index)))
                    assert not result.stderr, result
                    private('correlated')
                    accepted_lines = [line for line in active.read_text().splitlines() if line.startswith('accepted|')]
                    result = invoke('step','--run',run,'--step','dry-run','--outcome','ok',env=legacy_env,mask=mask)
                    assert not result.stdout and not result.stderr, result
                    private('ordinary')
                    assert [line for line in active.read_text().splitlines() if line.startswith('accepted|')] == accepted_lines
                records = [json.loads(line) for line in event.read_text().splitlines()]
                assert [row['seq'] for row in records] == [0,1,2,3,4], records
                assert len([row for row in records if 'checkpoint_id' in row]) == 2
                before = snapshot()
                result = invoke(*arguments(run,'checkpoint-0'),env=env,mask=mask)
                receipt(result,identity(run,'checkpoint-0',duplicate=True),seq=1)
                assert not result.stderr and snapshot() == before, result
        replacement_modes = mode_log.read_text().splitlines()
        assert replacement_modes, 'replacement permission probe did not observe writes'
        failures.extend(('temporary replacement',mode) for mode in replacement_modes if mode != '600')
        assert not failures, ('private metadata permissions widened',failures)
    elif scenario == 'advisory':
        run = start()
        for name in ('atomic-execution-tests','dry-run','arbitrary-private-skill','unknown'):
            changes = dict(step=name)
            if name == 'unknown':
                changes.update(boundary='session',agent_id='session')
            result = invoke(*arguments(run,name,**changes))
            receipt(result,identity(run,name,agent_id=changes.get('agent_id','agent')))
            expected = 'log-step: step name is not in the current workflow list\n' if name == 'arbitrary-private-skill' else ''
            if result.stderr != expected:
                failures.append((name,result.stderr,expected))
            before = snapshot()
            replay = invoke(*arguments(run,name,**changes))
            receipt(replay,identity(run,name,duplicate=True,agent_id=changes.get('agent_id','agent')))
            assert not replay.stderr and snapshot() == before, replay
            rejected = invoke(*arguments(run,name,**dict(changes,outcome='failed')))
            assert not rejected.stdout and snapshot() == before, rejected
            assert rejected.stderr == 'log-step: step checkpoint_id conflicting-delivery\n', rejected
        event = Path(invoke('path','--run',run).stdout.strip())
        records = [json.loads(line) for line in event.read_text().splitlines()]
        assert [row['step'] for row in records[1:]] == ['atomic-execution-tests','dry-run','arbitrary-private-skill','unknown'], records
        missing = dict(environment,ORCHESTRAIL_HOME=str(fixture/'missing workflows'))
        result = invoke(*arguments(run,'unavailable',step='atomic-execution-tests'),env=missing)
        receipt(result,identity(run,'unavailable'))
        if result.stderr != 'log-step: step-name verification unavailable\n':
            failures.append(('unavailable workflow definitions',result.stderr))
        before = snapshot()
        replay = invoke(*arguments(run,'unavailable',step='atomic-execution-tests'),env=missing)
        receipt(replay,identity(run,'unavailable',duplicate=True))
        assert not replay.stderr and snapshot() == before, replay
        rejected = invoke(*arguments(run,'rejected',step='arbitrary-private-skill',outcome='invalid'))
        assert not rejected.stdout and snapshot() == before, rejected
        assert rejected.stderr == 'log-step: step outcome invalid-enum\n', rejected
        assert not failures, ('new correlated acceptance skipped its step-name advisory',failures)
    else:
        raise AssertionError(scenario)
PYPRIVATE
}
test_run_log_private_cache_requires_canonical_positive_sequence() { run_private_producer_smoke cache; }
test_run_log_private_metadata_stays_private_across_ordinary_writes() { run_private_producer_smoke permissions; }
test_run_log_correlated_new_acceptance_reports_step_name_advisory() { run_private_producer_smoke advisory; }
check "test_run_log_private_cache_requires_canonical_positive_sequence" \
  "$(test_run_log_private_cache_requires_canonical_positive_sequence && echo pass || echo 'invalid accepted cache established duplicate acceptance')"
check "test_run_log_private_metadata_stays_private_across_ordinary_writes" \
  "$(test_run_log_private_metadata_stays_private_across_ordinary_writes && echo pass || echo 'ordinary metadata replacement widened private permissions')"
check "test_run_log_correlated_new_acceptance_reports_step_name_advisory" \
  "$(test_run_log_correlated_new_acceptance_reports_step_name_advisory && echo pass || echo 'new correlated acceptance skipped a required advisory')"

# ── End run-log producer smoke checks ───────────────────────────────

# ── Retrospective executable corpus contract ──────────────────────────
run_retro_smoke() {
  python3 - "$1" "$PWD" <<'PYRETRO'
import hashlib
import json
import os
from pathlib import Path
import re
import shlex
import shutil
import subprocess
import sys
import tempfile

scenario, root = sys.argv[1:]
root = Path(root)
text = (root / "workflows/retro.md").read_text()
blocks = re.findall(r"```bash\n(.*?)\n```", text, re.S)
loader = next((b for b in blocks if "# Retrospective corpus loader." in b), None)
assert loader is not None, "retro must provide an executable lint-aware corpus loader"
with tempfile.TemporaryDirectory(prefix="retro-contract-") as temporary:
    temp = Path(temporary)
    store = temp / "store"
    runs = store / "runs"
    runs.mkdir(parents=True)
    script = temp / "load.sh"
    script.write_text(loader)
    helper = root / "scripts/log-step.sh"
    base = dict(ts="2026-08-10T00:00:00Z", run_id="1234abcd", seq=0,
                pipeline="spec-run", project="/acme", flow="full")

    def write(name, changes=None, events=None):
        start = dict(base, event="run-start", **(changes or {}))
        rows = events if events is not None else [start]
        path = runs / name
        path.write_text("".join(json.dumps(row) + "\n" for row in rows))
        return path

    def snapshot():
        hashes = {}
        for directory in (runs, store / '.active'):
            for path in directory.rglob('*'):
                if path.is_symlink():
                    hashes[str(path)] = ('symlink', os.readlink(path))
                elif path.is_file():
                    try:
                        hashes[str(path)] = hashlib.sha256(path.read_bytes()).hexdigest()
                    except PermissionError:
                        hashes[str(path)] = ('unreadable', path.stat().st_mode, path.stat().st_size)
        return hashes

    def load(expect_mutation=False, **filters):
        before_read = snapshot()
        env = dict(os.environ, STORE=str(store), HELPER=str(helper),
                   SINCE="", PIPELINE="", PROJECT="", LIMIT="")
        env.update(filters)
        result = subprocess.run(["bash", str(script)], env=env,
                                text=True, capture_output=True)
        after_read = snapshot()
        if expect_mutation:
            assert before_read != after_read, "negative fixture must actually change the corpus"
        else:
            assert before_read == after_read, "retro changed historical fixture checksums"
        assert result.returncode == 0, result.stderr
        return json.loads(result.stdout)

    def metrics(data):
        before_read = snapshot()
        snippet = next(b for b in blocks if "# Retrospective metric inputs." in b)
        artifact = temp / "dataset.json"
        artifact.write_text(json.dumps(data))
        result = subprocess.run(["bash", "-c", snippet], text=True, capture_output=True,
                                env=dict(os.environ, RETRO_DATA=str(artifact)))
        assert result.returncode == 0, result.stderr
        assert snapshot() == before_read, "metrics changed historical fixture checksums"
        return json.loads(result.stdout)

    def step(**fields):
        return dict(base, event="step", seq=1, step="dry-run", outcome="ok", **fields)

    if scenario == "filters":
        write("2026-08-01-11111111.jsonl", {"ts": "2026-08-01T00:00:00Z"})
        write("2026-08-10-22222222.jsonl", {"pipeline": "other"})
        write("2026-08-10-33333333.jsonl", {"project": "/other"})
        selected = write("2026-08-10-44444444.jsonl", events=[dict(base, event="run-start"), step(tests="BAD")])
        newest = write("2026-08-11-55555555.jsonl", events=[dict(base, event="run-start"), step(tests="BAD", gate="BAD")])
        assert load(SINCE="2026-08-02")["total_runs"] == 4
        assert load(PIPELINE="spec-run")["total_runs"] == 4
        assert load(PROJECT="/acme")["total_runs"] == 4
        data = load(SINCE="2026-08-02", PIPELINE="spec-run", PROJECT="/acme", LIMIT="1")
        assert data["files"] == [str(newest)], data
        assert (data["total_runs"], data["examined_lines"], data["invalid_lines"], data["affected_runs"]) == (1, 2, 1, 1)
        assert data["violations"] == [{"field": "gate", "code": "invalid-enum", "count": 1}, {"field": "tests", "code": "invalid-enum", "count": 1}]
        assert data["examples"] == [{"file": str(newest), "line": 2}]
        assert data["status"] == "ok" and data["weak_evidence"] is True
        data = load(SINCE="2026-08-02", PIPELINE="spec-run", PROJECT="/acme", LIMIT="2")
        assert data["files"] == [str(newest), str(selected)]
        assert data["invalid_lines"] == 2 and data["affected_runs"] == 2
        for name, run_id in (("pipeline", "66666666"), ("phase-" + "pipeline", "77777777")):
            archived = write(f"2026-08-10-{run_id}.jsonl", {"pipeline": name, "run_id": run_id})
            historical = load(PIPELINE=name)
            assert historical["status"] == "ok" and historical["files"] == [str(archived)], historical
            assert historical["usable_records"][0]["record"]["pipeline"] == name, historical
    elif scenario == "metrics":
        clean = write("2026-08-10-11111111.jsonl", events=[dict(base, event="run-start"), step(tests="n-a", stops=0), step(tests="green", stops=2), step(), step(tests="BAD", stops=900, duration_s=900), dict(base, event="run-end", seq=5, outcome="completed", duration_s=10)])
        invalid_close = write("2026-08-10-22222222.jsonl", events=[dict(base, event="run-start"), dict(base, event="run-end", outcome="BAD", duration_s=999)])
        missing_close = write("2026-08-10-33333333.jsonl")
        data = load()
        assert data["invalid_lines"] == 2 and data["affected_runs"] == 2
        assert data["abandoned_runs"] == 1 and data["unusable_closes"] == 1
        observations = data["usable_records"]
        steps = [r["record"] for r in observations if r["record"]["event"] == "step"]
        measured = [r for r in steps if "stops" in r]
        assert sum(r["stops"] for r in measured) == 2 and len(measured) == 2
        tests = [r["tests"] for r in steps if "tests" in r]
        assert tests.count("n-a") == 1 and len(tests) == 2
        closes = [r["record"] for r in observations if r["record"]["event"] == "run-end"]
        assert [r["duration_s"] for r in closes] == [10]
        aggregate = metrics(data)
        assert aggregate == {"stops": {"sum": 2, "observations": 2},
                             "tests": {"na": 1, "observations": 2, "na_share": 0.5},
                             "close_durations": [10]}
        assert all(r["line"] != 5 for r in observations if r["file"] == str(clean))
        assert {r["file"] for r in data["incomplete_runs"]} == {str(clean), str(invalid_close)}
    elif scenario == "boundaries":
        data = load()
        assert data["status"] == "ok" and data["total_runs"] == 0
        assert data["examined_lines"] == 0 and data["usable_records"] == []
        broken = runs / "2026-08-10-11111111.jsonl"
        broken.write_text("not-json\n" * 7)
        data = load()
        assert data["invalid_lines"] == 7 and data["examined_lines"] == 7
        assert data["usable_records"] == [] and len(data["examples"]) == 5
        assert metrics(data) == {"stops": {"sum": None, "observations": 0},
                                 "tests": {"na": 0, "observations": 0, "na_share": None},
                                 "close_durations": []}
        assert data["abandoned_runs"] == 1 and data["unusable_closes"] == 0
        assert data["violations"] == [{"field": "record", "code": "invalid-json", "count": 7}]
        assert load(PIPELINE="absent")["total_runs"] == 0
        broken.unlink()
        unusual = write('2026-08-12-newline\n1234abcd.jsonl',
                        events=[dict(base, event='run-start'), step(tests='BAD')])
        data = load()
        assert data['examples'] == [{'file': str(unusual), 'line': 2}]
        encoded_examples = json.dumps(data['examples'])
        assert '\n' not in encoded_examples and r'\n' in encoded_examples
        assert data['invalid_lines'] == 1 and data['affected_runs'] == 1
    elif scenario == "coverage":
        write("2026-08-10-11111111.jsonl", events=[dict(base, event="run-start"), step(stops=1)])
        actual = helper
        helper = temp / "lint.sh"
        for status in ("partial", "unavailable"):
            helper.write_text('''#!/bin/bash
[ "$1" = lint ] && [ "$2" = --all ] || exit 9
printf '%s\\n' '{"kind":"summary","status":"STATUS","files":1,"lines":1,"invalid_lines":0,"violations":0}'
'''.replace("STATUS", status))
            data = load()
            assert data["status"] == status and data["usable_records"] == []
            assert data["examined_lines"] is None and data["affected_runs"] == 1
            assert data["limitations"] and len(data["incomplete_runs"]) == 1
        violation = dict(kind="violation", file=str(runs / "2026-08-10-11111111.jsonl"),
                         line=2, field="outcome", code="invalid-enum")
        summary = dict(kind="summary", status="partial", files=1, lines=2,
                       invalid_lines=1, violations=1)
        payload = json.dumps(violation) + "\n" + json.dumps(summary)
        helper.write_text("#!/bin/bash\nprintf '%s\\n' " + shlex.quote(payload) + "\n")
        data = load()
        assert data["invalid_lines"] == 1 and data["invalid_lines_exact"] is False
        assert data["violations"] == [{"field": "outcome", "code": "invalid-enum", "count": 1}]
        assert data["examples"] == [{"file": violation["file"], "line": 2}]
        assert metrics(data)["stops"] == {"sum": None, "observations": 0}
        helper.write_text('#!/bin/bash\nexit 0\n')
        data = load()
        assert data["status"] == "unavailable" and data["usable_records"] == []
        helper.write_text("#!/bin/bash\nprintf '%s\\n' '{}' >> \"$ORCHESTRAIL_LOG_ROOT/runs/2026-08-10-11111111.jsonl\"\n"
                          + "bash " + shlex.quote(str(actual)) + " lint --all\n")
        data = load(expect_mutation=True)
        assert data["status"] == "partial" and data["usable_records"] == []
        assert data["examined_lines"] is None
        helper = actual
        (runs / "2026-08-11-22222222.jsonl").symlink_to(temp / "missing")
        data = load()
        assert data["status"] == "partial" and data["usable_records"] == []
        assert data["examined_lines"] is None and data["limitations"]
        helper = actual
        (runs / "2026-08-11-22222222.jsonl").unlink()
        runs.chmod(0)
        try:
            data = load()
            assert data['status'] == 'unavailable' and data['usable_records'] == []
            assert data['examined_lines'] is None and data['limitations']
        finally:
            runs.chmod(0o700)
        absent_store = temp / 'absent store'
        saved_store, saved_runs = store, runs
        store, runs = absent_store, absent_store / 'runs'
        data = load()
        assert data['status'] == 'ok' and data['total_runs'] == 0 and not absent_store.exists()
        store, runs = saved_store, saved_runs
        minimal = temp / "minimal-path"
        minimal.mkdir()
        (minimal / "bash").symlink_to(shutil.which("bash"))
        helper = temp / "no-jq-lint.sh"
        helper.write_text('#!/bin/bash\n[ "$1" = lint ] && [ "$2" = --all ] || exit 9\n'
                          'printf checked > "$ORCHESTRAIL_LOG_ROOT/lint-called"\n')
        data = load(PATH=str(minimal))
        assert data["status"] == "unavailable" and data["limitations"]
        assert (store / "lint-called").read_text() == "checked"
        assert "usable_records" not in data or data["usable_records"] == []
    else:
        raise AssertionError("unknown retrospective scenario")
PYRETRO
}

test_retro_filters_intersect_exact_selected_corpus() { run_retro_smoke filters; }
test_retro_invalid_records_never_enter_metric_observations() { run_retro_smoke metrics; }
test_retro_empty_and_invalid_corpora_report_safe_counts() { run_retro_smoke boundaries; }
test_retro_incomplete_lint_never_implies_clean_measurements() { run_retro_smoke coverage; }

check "RETRO: combined filters and limit align lint diagnostics" \
  "$(test_retro_filters_intersect_exact_selected_corpus && echo pass || echo 'retrospective corpus filters or lint intersection failed')"
check "RETRO: invalid observations and unusable closes are excluded" \
  "$(test_retro_invalid_records_never_enter_metric_observations && echo pass || echo 'retrospective usable observations or close classification failed')"
check "RETRO: empty and all-invalid corpora remain measurable honestly" \
  "$(test_retro_empty_and_invalid_corpora_report_safe_counts && echo pass || echo 'retrospective boundary counts or safe examples failed')"
check "RETRO: incomplete lint discloses unverified observations" \
  "$(test_retro_incomplete_lint_never_implies_clean_measurements && echo pass || echo 'retrospective incomplete coverage was treated as clean')"

# ── End retrospective executable corpus contract ─────────────────────

# ── Isolated run-log acceptance harness ──────────────────────────────
test_run_log_acceptance_harness_isolated_and_complete() {
  python3 - "$REPO_ROOT" <<'PYACCEPTANCE'
from pathlib import Path
import hashlib, os, re, shutil, signal, subprocess, sys, tempfile
root = Path(sys.argv[1])
harness = root / 'tests/log-step.sh'
assert harness.is_file() and os.access(harness, os.X_OK), 'missing executable isolated run-log harness'
source = (root / 'scripts/validate-contracts.sh').read_text()
required = set(re.findall(r'^(test_(?:run_log|retro)_[a-z_]+)\(\)', source, re.M))
required.remove('test_run_log_acceptance_harness_isolated_and_complete')
assert len(required) >= 20, required
with tempfile.TemporaryDirectory(prefix='acceptance meta ') as temporary:
    fixture = Path(temporary)
    checkout = fixture / 'checkout with spaces'
    for directory in ('scripts', 'rules', 'workflows', 'tests'):
        (checkout / directory).mkdir(parents=True)
    for name in ('scripts/log-step.sh', 'scripts/validate-contracts.sh', 'scripts/physical-tmpdir.sh', 'scripts/run-with-timeout.py', 'rules/contract-run-log.md', 'tests/log-step.sh'):
        shutil.copy2(root / name, checkout / name)
    for workflow in (root / 'workflows').glob('*.md'):
        shutil.copy2(workflow, checkout / 'workflows' / workflow.name)
    hostile = fixture / 'inherited store'
    hostile.mkdir()
    (hostile / 'sentinel').write_bytes(b'private fixture must stay untouched\n')
    scratch = fixture / 'temporary children'
    scratch.mkdir()
    env = dict(os.environ, ORCHESTRAIL_HOME=str(fixture / 'missing inherited home'),
               ORCHESTRAIL_LOG_ROOT=str(hostile), TMPDIR=str(scratch))
    def snapshot():
        return {str(p.relative_to(hostile)): hashlib.sha256(p.read_bytes()).hexdigest()
                for p in hostile.rglob('*') if p.is_file()}
    before = snapshot()
    command = ['bash', str(checkout / 'tests/log-step.sh')]
    result = subprocess.run(command, env=env, cwd=fixture, capture_output=True, text=True, timeout=180)
    assert result.returncode == 0, result.stdout + result.stderr
    passed = set(re.findall(r'^\[PASS\] (test_[a-z_]+)$', result.stdout, re.M))
    assert required <= passed, ('harness did not execute required checks', sorted(required - passed))
    assert snapshot() == before and not (fixture / 'missing inherited home').exists()
    assert list(scratch.iterdir()) == [], 'successful harness leaked fixtures'
    # A focused check must fail the runner even when its caller tests its status.
    validator = checkout / 'scripts/validate-contracts.sh'
    original = validator.read_text()
    needle = 'test_run_log_contract_documents_effective_runtime_tables() { run_log_contract_smoke tables; }'
    assert needle in original
    validator.write_text(original.replace(needle,
        'test_run_log_contract_documents_effective_runtime_tables() { false; echo masked-failure; }', 1))
    result = subprocess.run(command, env=env, cwd=fixture, capture_output=True, text=True, timeout=180)
    assert result.returncode != 0, 'harness masked a failing assertion'
    assert snapshot() == before and list(scratch.iterdir()) == [], 'failed harness leaked or changed storage'
    # Stop during a real focused check; no sleeps or timing assumptions are needed.
    validator.write_text(original.replace(needle,
        'test_run_log_contract_documents_effective_runtime_tables() { kill -TERM "$PPID"; exit 99; }', 1))
    result = subprocess.run(command, env=env, cwd=fixture, capture_output=True, text=True, timeout=180)
    assert result.returncode != 0, 'interrupted harness reported success'
    assert snapshot() == before and list(scratch.iterdir()) == [], 'interrupted harness leaked fixtures'
    # An absent inherited log root must stay absent as well.
    validator.write_text(original.replace(needle,
        'test_run_log_contract_documents_effective_runtime_tables() { exit 29; }', 1))
    absent = fixture / 'absent inherited store'
    result = subprocess.run(command, env=env | {'ORCHESTRAIL_LOG_ROOT': str(absent)},
                            cwd=fixture, capture_output=True, text=True, timeout=180)
    assert result.returncode != 0 and not absent.exists()
    assert list(scratch.iterdir()) == [], 'absent-root run leaked fixtures'
PYACCEPTANCE
}
check "test_run_log_acceptance_harness_isolated_and_complete" \
  "$(test_run_log_acceptance_harness_isolated_and_complete && echo pass || echo 'isolated executable harness, coverage, failure propagation, or cleanup failed')"

# ── End isolated run-log acceptance harness ─────────────────────────

# ── Contract version smoke checks ───────────────────────────────────
test_contract_version_root_has_exact_release_value() {
  [ -f VERSION ] && cmp -s VERSION <(printf '0.9.0\n')
}

test_contract_version_analysis_stamps_state_and_accepts_legacy() {
  # Markdown is the executable interface for analysis; verify its declared output.
  grep -qE '^spec_path: ' workflows/discovery-analyze.md &&
    grep -A1 -E '^spec_path: ' workflows/discovery-analyze.md | grep -qE '^contract_version: ' &&
    grep -q 'VERSION' workflows/discovery-analyze.md &&
    grep -qiE '(absent|missing|without|unavailable).*VERSION|VERSION.*(absent|missing|without|unavailable)' workflows/discovery-analyze.md &&
    grep -qiE '(legacy|older|readers).*contract_version|contract_version.*(legacy|older|readers)' workflows/discovery-analyze.md
}

test_contract_version_run_start_stamps_current_and_reads_legacy() (
  local fixture run file value
  fixture="$(mktemp -d "${TMPDIR:-/tmp}/contract-log.XXXXXX")" || return 1
  trap 'rm -rf "$fixture"' EXIT
  mkdir -p "$fixture/scripts" || return 1
  cp scripts/log-step.sh "$fixture/scripts/log-step.sh" || return 1
  # Test the helper against its own checkout, independently of the caller's cwd.
  for value in 0.9.0 1.2.3 absent empty malformed; do
    rm -f "$fixture/VERSION"
    case "$value" in
      absent) ;;
      empty) : > "$fixture/VERSION" ;;
      malformed) printf 'invalid\nextra\n' > "$fixture/VERSION" ;;
      *) printf '%s\n' "$value" > "$fixture/VERSION" ;;
    esac
    run="$(ORCHESTRAIL_LOG_ROOT="$fixture/store-$value" bash "$fixture/scripts/log-step.sh" run-start --pipeline discovery)" || return 1
    file="$(ORCHESTRAIL_LOG_ROOT="$fixture/store-$value" bash "$fixture/scripts/log-step.sh" path --run "$run")" || return 1
    python3 - "$file" "$value" <<'PYVERSION'
import json
import sys
from pathlib import Path
record = json.loads(Path(sys.argv[1]).read_text())
expected = sys.argv[2]
assert record['event'] == 'run-start'
if expected in ('0.9.0', '1.2.3'):
    assert record.get('contract_version') == expected, record
else:
    assert 'contract_version' not in record, record
# Historical events omit the optional field and remain ordinary JSON records.
legacy = dict(record)
legacy.pop('contract_version', None)
assert json.loads(json.dumps(legacy))['event'] == 'run-start'
PYVERSION
    [ "$?" -eq 0 ] || return 1
    ORCHESTRAIL_LOG_ROOT="$fixture/store-$value" bash "$fixture/scripts/log-step.sh" run-end --run "$run" --outcome completed || return 1
  done
  grep -qE '^.*contract_version.*' rules/contract-run-log.md &&
    grep -qiE '(legacy|older|optional|missing|absent).*contract_version|contract_version.*(legacy|older|optional|missing|absent)' rules/contract-run-log.md
)

test_contract_version_rule_history_warns_until_version_changes() (
  local fixture root output warning git_var
  root="$(pwd -P)"
  warning='[WARN] Rules changed after VERSION; update the contract version before release.'
  fixture="$(mktemp -d "${TMPDIR:-/tmp}/contract-history.XXXXXX")" || return 1
  trap 'rm -rf "$fixture"' EXIT
  # Keep the real startup and warning code, stopping before ordinary checks.
  # The previous fixture copied the complete tree and ran the validator three
  # times; only warning and exit behavior is relevant to this history check.
  expected_prefix_sha256='3b2b48ea683c60f06c1cf01db6f793d02beada5506ee1c8f77db0ebf1448378e'
  write_contract_warning_prefix() {
    python3 - "$1" "$2" "$expected_prefix_sha256" <<'PYWARNING'
from pathlib import Path
import hashlib
import re
import subprocess
import sys
source = Path(sys.argv[1]).read_text()
anchors = list(re.finditer(r'^warn_stale_contract_version$', source, re.M))
if len(anchors) != 1:
    raise SystemExit('expected one standalone version-warning call')
cut = anchors[0].end()
# No ordinary check appears in the known startup prefix. Reject even mentions
# in comments or quoted strings so unfamiliar syntax cannot silently pass.
if re.search(r'\bcheck\b', source[:cut]):
    raise SystemExit('ordinary check precedes version-warning call')
syntax = subprocess.run(['bash', '-n'], input=source[:cut] + '\n', text=True,
                        stdout=subprocess.PIPE, stderr=subprocess.PIPE)
if syntax.returncode or syntax.stderr:
    raise SystemExit('version-warning call is not at top level')
if hashlib.sha256(source[:cut].encode()).hexdigest() != sys.argv[3]:
    raise SystemExit('unapproved version-warning prefix')
Path(sys.argv[2]).write_text(source[:cut] + '\nexit 0\n')
PYWARNING
  }
  mkdir -p "$fixture/scripts" "$fixture/rules" "$fixture/home" "$fixture/config" || return 1
  write_contract_warning_prefix "$root/scripts/validate-contracts.sh" "$fixture/scripts/validate-contracts.sh" || return 1
  cp "$root/rules/contract-run-log.md" "$fixture/rules/contract-run-log.md" || return 1
  cp "$root/scripts/physical-tmpdir.sh" "$fixture/scripts/physical-tmpdir.sh" || return 1
  # Git environment variables can redirect repository and object operations.
  while IFS= read -r git_var; do
    unset "$git_var"
  done < <(compgen -e | grep '^GIT_')
  export HOME="$fixture/home" XDG_CONFIG_HOME="$fixture/config" GIT_CONFIG_NOSYSTEM=1
  export GIT_CONFIG_GLOBAL=/dev/null GIT_CONFIG_SYSTEM=/dev/null
  export GIT_AUTHOR_NAME='Contract Fixture' GIT_AUTHOR_EMAIL='fixture@example.invalid'
  export GIT_COMMITTER_NAME='Contract Fixture' GIT_COMMITTER_EMAIL='fixture@example.invalid'
  export GIT_CONFIG_COUNT=2 GIT_CONFIG_KEY_0=core.hooksPath GIT_CONFIG_VALUE_0=/dev/null
  export GIT_CONFIG_KEY_1=commit.gpgSign GIT_CONFIG_VALUE_1=false
  cd "$fixture" || return 1
  git init -q || return 1
  git config user.name 'Contract Fixture' || return 1
  git config user.email 'fixture@example.invalid' || return 1
  printf '0.9.0\n' > VERSION
  git add . || return 1
  GIT_AUTHOR_DATE=2026-01-01T00:00:00Z GIT_COMMITTER_DATE=2026-01-01T00:00:00Z git commit -qm 'Initialize contract fixture' || return 1
  if ! output="$(bash scripts/validate-contracts.sh 2>&1)"; then
    printf '%s\n' "$output"
    echo 'Validator failed at the version commit'; return 1
  fi
  if grep -Fq "$warning" <<< "$output"; then
    echo 'Unexpected version warning at the version commit'; return 1
  fi
  printf '\nFixture rule change.\n' >> rules/contract-run-log.md
  git add rules/contract-run-log.md || return 1
  GIT_AUTHOR_DATE=2026-01-02T00:00:00Z GIT_COMMITTER_DATE=2026-01-02T00:00:00Z git commit -qm 'Change a rule contract' || return 1
  if ! output="$(bash scripts/validate-contracts.sh 2>&1)"; then
    printf '%s\n' "$output"
    echo 'Validator failed while reporting a stale rule version'; return 1
  fi
  if ! grep -Fq "$warning" <<< "$output"; then
    echo 'Missing warning for a rule commit newer than unchanged VERSION'; return 1
  fi
  printf '0.9.1\n' > VERSION
  if ! output="$(bash scripts/validate-contracts.sh 2>&1)"; then
    printf '%s\n' "$output"
    echo 'Validator failed after updating VERSION'; return 1
  fi
  if grep -Fq "$warning" <<< "$output"; then
    echo 'Version update in worktree must clear the warning'; return 1
  fi
)

check "test_contract_version_root_has_exact_release_value" \
  "$(test_contract_version_root_has_exact_release_value && echo pass || echo 'VERSION must contain exactly 0.9.0 followed by newline')"
check "test_contract_version_analysis_stamps_state_and_accepts_legacy" \
  "$(test_contract_version_analysis_stamps_state_and_accepts_legacy && echo pass || echo 'analysis must stamp version after spec_path and preserve legacy states')"
check "test_contract_version_run_start_stamps_current_and_reads_legacy" \
  "$(test_contract_version_run_start_stamps_current_and_reads_legacy && echo pass || echo 'run-start version metadata or legacy compatibility is incomplete')"
check "test_contract_version_rule_history_warns_until_version_changes" \
  "$(test_contract_version_rule_history_warns_until_version_changes && echo pass || echo 'rule-history version warning behavior is incomplete')"
# ── End contract version smoke checks ───────────────────────────────

# ── Public package materials smoke checks ───────────────────────────
test_public_package_overview_and_release_policy() {
  local line_count readme task_state='.ai/tasks/completed/task-002-git-source-of-truth/state.md'
  line_count="$(wc -l < README.md)" || return 1
  [ "$line_count" -le 60 ] || return 1
  readme="$(tr '\n\t' '  ' < README.md | sed -E 's/[[:space:]]+/ /g')" || return 1
  grep -qi 'Orchestrail' <<< "$readme" || return 1
  grep -qiE 'AI|agent' <<< "$readme" || return 1
  grep -qiE 'workflow|process' <<< "$readme" || return 1
  grep -qiE '(versions? (below|under|before) 1\.0\.0|pre.?1\.0(\.0)?).{0,80}unstable' <<< "$readme" || return 1
  grep -qiE 'sync\.sh.*~/?\.claude.*~/?\.codex|sync\.sh.*~/?\.codex.*~/?\.claude' <<< "$readme" || return 1
  grep -Fq '](docs/USAGE.md)' <<< "$readme" || return 1
  grep -Fq '](docs/SPEC-RUN-QUICKSTART.md)' <<< "$readme" || return 1
  grep -Fq '](.ai/specs/README.md)' <<< "$readme" || return 1
  [ -f "$task_state" ] || return 1
  [ ! -e LICENSE ] || return 1
  grep -Fq -- '- Apache-2.0 license | deferred |' "$task_state" || return 1
  grep -qi 'exact copyright-holder wording' "$task_state" || return 1
  grep -Fq -- '- v0.9.0 release tag | deferred |' "$task_state"
}

test_public_ignore_rules_keep_local_data_ignored_and_knowledge_trackable() {
  [ -f logs/.gitignore ] || return 1
  grep -qE '^/?logs/runs/?$' .gitignore || return 1
  grep -qE '^/?logs/\.active/?$' .gitignore || return 1
  grep -qE '^/?\.claude/settings\.local\.json$' .gitignore || return 1
  git -c core.excludesFile=/dev/null check-ignore --no-index -q -- logs/runs/package-smoke.log || return 1
  git -c core.excludesFile=/dev/null check-ignore --no-index -q -- logs/.active/package-smoke.jsonl || return 1
  git -c core.excludesFile=/dev/null check-ignore --no-index -q -- .claude/settings.local.json || return 1
  git -c core.excludesFile=/dev/null check-ignore --no-index -q -- .ai/specs/README.md && return 1
  git -c core.excludesFile=/dev/null check-ignore --no-index -q -- docs/USAGE.md && return 1
  git -c core.excludesFile=/dev/null check-ignore --no-index -q -- logs/.gitignore && return 1
  ! grep -qE '^[[:space:]]*/?logs/?[[:space:]]*(#.*)?$' .gitignore
}

test_public_setup_guide_uses_orchestrail_release_instructions() {
  local section public_host public_repo public_join public_suffix public_url
  public_host='AlekseiChirkov'
  public_repo='agentic'
  public_join='-'
  public_suffix='workflows.git'
  public_url="https://github.com/${public_host}/${public_repo}${public_join}${public_suffix}"
  section="$(awk '/^## 4\. Initial Setup/{inside=1} /^## / && inside && !/^## 4\. Initial Setup/{exit} inside{print}' docs/USAGE.md)" || return 1
  grep -Fq "git clone ${public_url} ~/projects/orchestrail" <<< "$section" || return 1
  grep -Fq 'v0.9.0' <<< "$section" || return 1
  grep -qiE 'v0\.9\.0.{0,100}(after|once|following).*release|(after|once|following).*release.{0,100}v0\.9\.0' <<< "$(tr '\n' ' ' <<< "$section")"
}

check "test_public_package_overview_and_release_policy" \
  "$(test_public_package_overview_and_release_policy && echo pass || echo 'README must identify Orchestrail, state its purpose and instability policy, describe sync destinations, link the required guides, stay within 60 lines, and preserve the recorded license and tag deferrals')"
check "test_public_ignore_rules_keep_local_data_ignored_and_knowledge_trackable" \
  "$(test_public_ignore_rules_keep_local_data_ignored_and_knowledge_trackable && echo pass || echo 'ignore rules must exclude local run data and machine settings while keeping .ai/, docs/, and logs/.gitignore eligible for tracking')"
check "test_public_setup_guide_uses_orchestrail_release_instructions" \
  "$(test_public_setup_guide_uses_orchestrail_release_instructions && echo pass || echo 'USAGE section 4 must give the live clone URL, Orchestrail checkout path, and v0.9.0 as the post-release tag')"
# ── End public package materials smoke checks ───────────────────────

# ── Public identity smoke checks ────────────────────────────────────
test_public_identity_matches_exact_ledger_and_preserves_knowledge() (
  local root scratch files ledger_file ledger_heading ledger_title ledger_suffix baseline_commit
  local path_field line_field token_field path lines token count line_number file input
  local row candidate_count=0 row_count=0 expected_count=0 identity_prefix identity_join identity_suffix identity_pattern
  local content token_entry matches status
  local -A token_counts=() tracked_knowledge=()
  root="$(pwd -P)" || return 1
  scratch="$(mktemp -d "${TMPDIR:-/tmp}/identity-scan.XXXXXX")" || return 1
  trap 'rm -rf "$scratch"' EXIT

  # Assemble the scan term so the validator never stores the complete former name.
  identity_prefix='agentic'
  identity_join='[_-]'
  identity_suffix='workflows'
  identity_pattern="${identity_prefix}${identity_join}${identity_suffix}"

  git ls-files --cached --others --exclude-standard -z > "$scratch/all-files" || return 1

  # The one state record carrying the ledger is discovered by its unique heading.
  # Split the heading fragments so this source cannot discover itself as the ledger.
  ledger_title='Exact Identity'
  ledger_suffix='Match Ledger'
  ledger_heading="### ${ledger_title} ${ledger_suffix}"
  # One pass over every repository file lists the ledger candidates and the files the exact
  # scan below must read: a file that holds the pattern once its NUL bytes are dropped, and
  # every symlink or path that cannot be read, which that scan reports.
  python3 -I - "$scratch" "$ledger_heading" "$identity_pattern" <<'PYIDENTITYSELECT' || {
import os
import re
import sys
from pathlib import Path
scratch = Path(sys.argv[1])
heading, pattern = os.fsencode(sys.argv[2]), re.compile(os.fsencode(sys.argv[3]), re.IGNORECASE)
ledgers, selected = [], []
for name in (scratch / 'all-files').read_bytes().split(b'\0')[:-1]:
    try:
        content = None
        if os.path.isfile(name):
            with open(name, 'rb') as stream:
                content = stream.read()
    except OSError:
        content = None
    if content is not None and heading in content:
        ledgers.append(name)
    if content is None or os.path.islink(name) or pattern.search(content.replace(b'\0', b'')):
        selected.append(name)
(scratch / 'ledger-files').write_bytes(b''.join(name + b'\0' for name in ledgers))
(scratch / 'scan-files').write_bytes(b''.join(name + b'\0' for name in selected))
PYIDENTITYSELECT
    echo 'Identity scan could not read the repository files'; return 1;
  }
  while IFS= read -r -d '' candidate; do
    ledger_file="$candidate"
    candidate_count=$((candidate_count + 1))
    printf '  %s\n' "$candidate" >> "$scratch/ledger-candidates" || return 1
  done < "$scratch/ledger-files"
  [ "$candidate_count" -eq 1 ] || {
    echo "Expected exactly one identity match ledger; found $candidate_count"
    [ "$candidate_count" -eq 0 ] || cat "$scratch/ledger-candidates"
    return 1;
  }

  # Scan the selected files and every ledger path. Mask only the markdown table rows
  # beneath the discovered ledger heading; its heading and surrounding prose remain scanned.
  awk -F'|' -v start="$ledger_heading" '
    function valid_row() {
      return NF == 5 && substr($0, 1, 1) == "|" && substr($0, length($0), 1) == "|" &&
        $1 ~ /^[[:space:]]*$/ && $5 ~ /^[[:space:]]*$/ &&
        $2 ~ /^[[:space:]]*`[^`]+`[[:space:]]*$/ &&
        $3 ~ /^[[:space:]]*[0-9]+(,[[:space:]]*[0-9]+)*[[:space:]]*$/ &&
        $4 ~ /^[[:space:]]*`[^`]+`[[:space:]]*×[[:space:]]*[0-9]+([[:space:]]+per line)?([[:space:]]*;[[:space:]]*`[^`]+`[[:space:]]*×[[:space:]]*[0-9]+([[:space:]]+per line)?)*[[:space:]]*$/
    }
    $0 == start { in_ledger = 1; next }
    in_ledger && /^### / { in_ledger = 0 }
    in_ledger && /^\|/ {
      if ($0 == "| Path | Line | Expected token counts |" || $0 == "|---|---:|---|") next
      if (valid_row()) { print; found = 1; next }
      invalid = 1
    }
    END { if (!found || invalid) exit 1 }
  ' "$ledger_file" > "$scratch/ledger-rows" || {
    echo 'Identity ledger has no exact path rows'; return 1;
  }

  : > "$scratch/expected" || return 1
  while IFS= read -r row; do
    IFS='|' read -r _ path_field line_field token_field _ <<< "$row"
    path="$(sed -E 's/^[[:space:]]*`([^`]*)`.*/\1/' <<< "$path_field")" || return 1
    lines="$(tr -d '[:space:]' <<< "$line_field")" || return 1
    case "$path" in
      ''|/*|../*|*/../*) echo 'Identity ledger contains an invalid path'; return 1 ;;
    esac
    [ -n "$lines" ] && [ -n "$token_field" ] || {
      echo 'Identity ledger contains an incomplete row'; return 1;
    }
    printf '%s\0' "$path" >> "$scratch/scan-files" || return 1
    row_count=$((row_count + 1))

    IFS=',' read -r -a line_entries <<< "$lines"
    IFS=';' read -r -a token_entries <<< "$token_field"
    [ "${#line_entries[@]}" -gt 0 ] && [ "${#token_entries[@]}" -gt 0 ] || return 1
    for line_number in "${line_entries[@]}"; do
      [[ "$line_number" =~ ^[0-9]+$ ]] || {
        echo 'Identity ledger contains an invalid line number'; return 1;
      }
      for token_entry in "${token_entries[@]}"; do
        token="$(sed -nE 's/.*`([^`]*)`.*/\1/p' <<< "$token_entry")" || return 1
        count="$(sed -nE 's/.*×[[:space:]]*([0-9]+).*/\1/p' <<< "$token_entry")" || return 1
        [[ -n "$token" && "$count" =~ ^[0-9]+$ && "$count" -gt 0 ]] || {
          echo 'Identity ledger contains an invalid token count'; return 1;
        }
        printf '%s\t%s\t%s\t%s\n' "$path" "$line_number" "$token" "$count" >> "$scratch/expected" || return 1
        expected_count=$((expected_count + 1))
      done
    done
  done < "$scratch/ledger-rows"
  [ "$row_count" -gt 0 ] && [ "$expected_count" -gt 0 ] || return 1

  sort -zu "$scratch/scan-files" -o "$scratch/scan-files" || return 1
  : > "$scratch/actual" || return 1
  while IFS= read -r -d '' file; do
    if [ -L "$root/$file" ]; then
      readlink -- "$root/$file" > "$scratch/link" || {
        printf 'Cannot read scanned symlink: %s\n' "$file"; return 1;
      }
      input="$scratch/link"
    elif [ -f "$root/$file" ] && [ -r "$root/$file" ]; then
      input="$root/$file"
    else
      printf 'Scanned path is missing or unreadable: %s\n' "$file"; return 1
    fi

    if [ "$file" = "$ledger_file" ]; then
      awk -F'|' -v start="$ledger_heading" '
        function valid_row() {
          return NF == 5 && substr($0, 1, 1) == "|" && substr($0, length($0), 1) == "|" &&
            $1 ~ /^[[:space:]]*$/ && $5 ~ /^[[:space:]]*$/ &&
            $2 ~ /^[[:space:]]*`[^`]+`[[:space:]]*$/ &&
            $3 ~ /^[[:space:]]*[0-9]+(,[[:space:]]*[0-9]+)*[[:space:]]*$/ &&
            $4 ~ /^[[:space:]]*`[^`]+`[[:space:]]*×[[:space:]]*[0-9]+([[:space:]]+per line)?([[:space:]]*;[[:space:]]*`[^`]+`[[:space:]]*×[[:space:]]*[0-9]+([[:space:]]+per line)?)*[[:space:]]*$/
        }
        $0 == start { in_ledger = 1; print; next }
        in_ledger && /^### / { in_ledger = 0 }
        in_ledger && valid_row() { print ""; next }
        { print }
      ' "$input" > "$scratch/ledger-source-scan" || return 1
      input="$scratch/ledger-source-scan"
    fi

    # Bash read drops embedded NUL bytes; normalize once to retain that behavior.
    # The C locale makes tr and grep treat every byte as a character on every host.
    LC_ALL=C tr -d '\000' < "$input" > "$scratch/normalized" || {
      printf 'Identity scan failed on %s\n' "$file"; return 1;
    }
    status=0
    { LC_ALL=C grep -aEion -- "$identity_pattern" "$scratch/normalized" || status=$?; } > "$scratch/matches" || {
      printf 'Identity scan failed on %s\n' "$file"; return 1;
    }
    case "$status" in
      0|1) ;;
      *) printf 'Identity scan failed on %s\n' "$file"; return 1 ;;
    esac
    # ENVIRON preserves literal backslashes in paths, unlike awk -v assignments.
    IDENTITY_SCAN_PATH="$file" awk '
      {
        separator = index($0, ":")
        if (!separator) exit 1
        line = substr($0, 1, separator - 1)
        token = substr($0, separator + 1)
        counts[line, token]++
      }
      END {
        for (key in counts) {
          split(key, fields, SUBSEP)
          printf "%s\t%s\t%s\t%d\n", ENVIRON["IDENTITY_SCAN_PATH"], fields[1], fields[2], counts[key]
        }
      }
    ' "$scratch/matches" >> "$scratch/actual" || {
      printf 'Identity scan failed on %s\n' "$file"; return 1;
    }
  done < "$scratch/scan-files"

  LC_ALL=C sort "$scratch/expected" -o "$scratch/expected" || return 1
  LC_ALL=C sort "$scratch/actual" -o "$scratch/actual" || return 1
  if ! diff -u "$scratch/expected" "$scratch/actual" > "$scratch/diff"; then
    echo 'Identity scan differs from the exact path, line, token, and count ledger:'
    sed -n '1,80p' "$scratch/diff"
    return 1
  fi

  # The recorded base commit defines the knowledge inventory before this change.
  baseline_commit="$(awk '/^  base_commit:/ { value = $2; found = 1 } END { if (found) print value }' "$ledger_file")"
  [[ "$baseline_commit" =~ ^[[:xdigit:]]{40}$ ]] || {
    echo 'Identity ledger state has no valid baseline commit'; return 1;
  }
  git cat-file -e "${baseline_commit}^{commit}" 2>/dev/null || {
    echo 'Identity ledger baseline commit is unavailable'; return 1;
  }
  # Exact reviewed task-directory moves. The phase-one review moved in a later
  # commit than the numbering review, independently of its finalization journal.
  local -A task_moves=(
    [task-00-sensitive-data-scrub]=task-001-sensitive-data-scrub
    [task-01-git-source-of-truth]=task-002-git-source-of-truth
    [task-02-run-log-vocabulary-validation]=task-003-run-log-vocabulary-validation
    [task-03-hook-based-logging]=task-004-hook-based-logging
    [task-04-model-catalog-cache]=task-005-model-catalog-cache
    [task-05-cost-and-duration-telemetry]=task-006-cost-and-duration-telemetry
    [task-06-harness-git-rails]=task-007-harness-git-rails
    [task-06-1-test-suite-runtime]=task-008-test-suite-runtime
    [task-07-state-tool]=task-009-state-tool
    [task-08-rules-workflows-audit]=task-010-rules-workflows-audit
    [task-24-task-finalization]=task-025-task-finalization
    [task-25-spec-driven-pr-review-p1]=task-026-spec-driven-pr-review-p1
  )

  knowledge_path_is_safe() {
    local ancestor="$1"
    while :; do
      if [ -L "$ancestor" ]; then
        printf 'Knowledge path contains a symbolic link: %s\n' "$1"
        return 1
      fi
      [[ "$ancestor" == */* ]] || return 0
      ancestor="${ancestor%/*}"
    done
  }

  knowledge_path_is_tracked() {
    [ -f "$1" ] && [ -n "${tracked_knowledge[$1]+set}" ] || {
      printf 'Knowledge file is no longer tracked: %s\n' "$1"
      return 1
    }
  }

  resolve_missing_knowledge_path() {
    local original="$1" candidate task_relative placement task_directory mapped suffix found=0
    local -a alternatives=()
    case "$original" in
      .ai/tasks/todo/*) alternatives+=(".ai/tasks/completed/${original#.ai/tasks/todo/}") ;;
      .ai/specs/completed/*) ;;
      .ai/specs/*) alternatives+=(".ai/specs/completed/${original#.ai/specs/}") ;;
    esac
    case "$original" in
      .ai/tasks/todo/*/*|.ai/tasks/completed/*/*)
        task_relative="${original#.ai/tasks/}"
        placement="${task_relative%%/*}"
        task_relative="${task_relative#*/}"
        task_directory="${task_relative%%/*}"
        mapped="${task_moves[$task_directory]:-}"
        if [ -n "$mapped" ]; then
          suffix="${task_relative#*/}"
          alternatives+=(".ai/tasks/$placement/$mapped/$suffix")
          if [ "$placement" = todo ]; then
            alternatives+=(".ai/tasks/completed/$mapped/$suffix")
          fi
        fi
        ;;
    esac
    for candidate in "${alternatives[@]}"; do
      knowledge_path_is_safe "$candidate" || return 1
      [ -e "$candidate" ] || continue
      knowledge_path_is_tracked "$candidate" || return 1
      found=$((found + 1))
    done
    case "$found" in
      1) return 0 ;;
      0) printf 'Knowledge file was removed: %s\n' "$original" ;;
      *) printf 'Knowledge file has multiple relocation candidates: %s\n' "$original" ;;
    esac
    return 1
  }

  git ls-files -z -- .ai > "$scratch/tracked" || return 1
  while IFS= read -r -d '' file; do
    tracked_knowledge[$file]=1
  done < "$scratch/tracked"
  git ls-tree -r -z --name-only "$baseline_commit" -- .ai > "$scratch/baseline" || return 1
  while IFS= read -r -d '' file; do
    knowledge_path_is_safe "$file" || return 1
    if [ -e "$file" ]; then
      knowledge_path_is_tracked "$file" || return 1
    else
      resolve_missing_knowledge_path "$file" || return 1
    fi
  done < "$scratch/baseline"
)

check "test_public_identity_matches_exact_ledger_and_preserves_knowledge" \
  "$(test_public_identity_matches_exact_ledger_and_preserves_knowledge && echo pass || echo 'identity occurrences must match the exact ledger and baseline knowledge files must remain')"
check "test_validator_runtime_identity" "$(
  if identity_test_output="$(env -u IDENTITY_SOURCE python3 tests/validator-runtime-identity.py 2>&1)"; then
    case "$identity_test_output" in
      *'UTF-8 locale unavailable'*) printf '%s\n' 'UTF-8 locale unavailable; identity comparison skipped' >&2 ;;
    esac
    echo pass
  else
    printf '%s\n' "$identity_test_output" >&2
    echo 'identity scan differential failed'
  fi
)"
# ── End public identity smoke checks ────────────────────────────────

acceptance_literal_group <<'GROUP'
check "test_usage_warning_acceptance" \
  "$(usage_warning_acceptance >/dev/null 2>&1 && echo pass || echo 'usage status and warning fixtures must pass')"
GROUP

acceptance_literal_group <<'GROUP'
check "test_usage_report_acceptance" \
  "$(usage_report_acceptance >/dev/null 2>&1 && echo pass || echo 'usage retrospective report fixtures must pass')"
GROUP

acceptance_literal_group <<'GROUP'
check "test_usage_resolution_acceptance" \
  "$(usage_resolution_acceptance >/dev/null 2>&1 && echo pass || echo 'usage resolution and pricing fixtures must pass')"
GROUP

# Run immutable usage publication fixtures during ordinary validation as well.
test_usage_publication_acceptance() {
  local output
  output="$(python3 "$REPO_ROOT/tests/usage-usage-publication.py" 2>&1 && python3 "$REPO_ROOT/tests/usage-publication-cli.py" 2>&1 && python3 "$REPO_ROOT/tests/usage-publication-provenance.py" 2>&1 && python3 "$REPO_ROOT/tests/usage-authority-permit.py" 2>&1 && python3 "$REPO_ROOT/tests/usage-authority-rsa.py" 2>&1 && python3 "$REPO_ROOT/tests/usage-authority-rsa-permit.py" 2>&1 && python3 "$REPO_ROOT/tests/usage-publication-run-race.py" 2>&1 && python3 "$REPO_ROOT/tests/usage-publication-close-nonblocking.py" 2>&1 && python3 "$REPO_ROOT/tests/usage-publication-late-import.py" 2>&1)" || {
    [ -z "$ACCEPTANCE_GROUP_DIR" ] || keep_acceptance_output "$output"
    printf '%s\n' "$output" | tail -n 35
    return 1
  }
  [ -z "$ACCEPTANCE_GROUP_DIR" ] || keep_acceptance_output "$output"
}
acceptance_literal_group <<'GROUP'
check "test_usage_publication_acceptance" \
  "$(test_usage_publication_acceptance && echo pass || echo 'usage publication fixtures must pass')"
GROUP

# Run producer contract export fixtures during ordinary validation as well.
test_usage_contract_export_acceptance() {
  local output
  output="$(python3 "$REPO_ROOT/tests/usage-contract-export.py" 2>&1)" || {
    [ -z "$ACCEPTANCE_GROUP_DIR" ] || keep_acceptance_output "$output"
    printf '%s\n' "$output" | tail -n 35
    return 1
  }
  [ -z "$ACCEPTANCE_GROUP_DIR" ] || keep_acceptance_output "$output"
}
acceptance_literal_group <<'GROUP'
check "test_usage_contract_export_acceptance" \
  "$(test_usage_contract_export_acceptance && echo pass || echo 'usage contract export fixtures must pass')"
GROUP

# Run current run snapshot fixtures during ordinary validation as well.
test_usage_current_snapshot_acceptance() {
  local output
  output="$(python3 "$REPO_ROOT/tests/usage-current-run-snapshot-schema.py" 2>&1)" || {
    [ -z "$ACCEPTANCE_GROUP_DIR" ] || keep_acceptance_output "$output"
    printf '%s\n' "$output" | tail -n 35
    return 1
  }
  [ -z "$ACCEPTANCE_GROUP_DIR" ] || keep_acceptance_output "$output"
}
acceptance_literal_group <<'GROUP'
check "test_usage_current_snapshot_acceptance" \
  "$(test_usage_current_snapshot_acceptance && echo pass || echo 'current snapshot fixtures must pass')"
GROUP

# Run lifecycle projection fixtures during ordinary validation as well.
test_usage_projection_acceptance() {
  local output
  output="$(python3 "$REPO_ROOT/tests/usage-lifecycle-projection-schema.py" 2>&1 && python3 "$REPO_ROOT/tests/usage-lifecycle-projection-states.py" 2>&1 && python3 "$REPO_ROOT/tests/usage-lifecycle-projection-no-prices.py" 2>&1 && python3 "$REPO_ROOT/tests/usage-lifecycle-projection-token-scalars.py" 2>&1 && python3 "$REPO_ROOT/tests/usage-lifecycle-projection-trust.py" 2>&1 && python3 "$REPO_ROOT/tests/usage-lifecycle-authority.py" 2>&1 && python3 "$REPO_ROOT/tests/usage-lifecycle-projection.py" 2>&1)" || {
    [ -z "$ACCEPTANCE_GROUP_DIR" ] || keep_acceptance_output "$output"
    printf '%s\n' "$output" | tail -n 35
    return 1
  }
  [ -z "$ACCEPTANCE_GROUP_DIR" ] || keep_acceptance_output "$output"
}
acceptance_literal_group <<'GROUP'
check "test_usage_projection_acceptance" \
  "$(test_usage_projection_acceptance && echo pass || echo 'lifecycle projection fixtures must pass')"
GROUP

# Run publication receipt fixtures during ordinary validation as well.
test_usage_receipt_acceptance() {
  local output
  output="$(python3 "$REPO_ROOT/tests/usage-usage-receipt-schema.py" 2>&1)" || {
    [ -z "$ACCEPTANCE_GROUP_DIR" ] || keep_acceptance_output "$output"
    printf '%s\n' "$output" | tail -n 35
    return 1
  }
  [ -z "$ACCEPTANCE_GROUP_DIR" ] || keep_acceptance_output "$output"
}
acceptance_literal_group <<'GROUP'
check "test_usage_receipt_acceptance" \
  "$(test_usage_receipt_acceptance && echo pass || echo 'usage receipt fixtures must pass')"
GROUP

# Run analysis corpus fixtures during ordinary validation as well.
test_usage_analysis_corpus_acceptance() {
  local output
  output="$(python3 "$REPO_ROOT/tests/usage-analysis-corpus-schema.py" 2>&1)" || {
    [ -z "$ACCEPTANCE_GROUP_DIR" ] || keep_acceptance_output "$output"
    printf '%s\n' "$output" | tail -n 35
    return 1
  }
  [ -z "$ACCEPTANCE_GROUP_DIR" ] || keep_acceptance_output "$output"
}
acceptance_literal_group <<'GROUP'
check "test_usage_analysis_corpus_acceptance" \
  "$(test_usage_analysis_corpus_acceptance && echo pass || echo 'usage analysis corpus fixtures must pass')"
GROUP

# Run warning policy fixtures during ordinary validation as well.
test_usage_warning_policy_acceptance() {
  local output
  output="$(python3 "$REPO_ROOT/tests/usage-warning-policy-schema.py" 2>&1)" || {
    [ -z "$ACCEPTANCE_GROUP_DIR" ] || keep_acceptance_output "$output"
    printf '%s\n' "$output" | tail -n 35
    return 1
  }
  [ -z "$ACCEPTANCE_GROUP_DIR" ] || keep_acceptance_output "$output"
}
acceptance_literal_group <<'GROUP'
check "test_usage_warning_policy_acceptance" \
  "$(test_usage_warning_policy_acceptance && echo pass || echo 'usage warning policy fixtures must pass')"
GROUP

# Run pricing scenario fixtures during ordinary validation as well.
test_usage_pricing_scenario_acceptance() {
  local output
  output="$(python3 "$REPO_ROOT/tests/usage-pricing-scenario-schema.py" 2>&1)" || {
    [ -z "$ACCEPTANCE_GROUP_DIR" ] || keep_acceptance_output "$output"
    printf '%s\n' "$output" | tail -n 35
    return 1
  }
  [ -z "$ACCEPTANCE_GROUP_DIR" ] || keep_acceptance_output "$output"
}
acceptance_literal_group <<'GROUP'
check "test_usage_pricing_scenario_acceptance" \
  "$(test_usage_pricing_scenario_acceptance && echo pass || echo 'usage pricing scenario fixtures must pass')"
GROUP

# Run price snapshot fixtures during ordinary validation as well.
test_usage_price_snapshot_acceptance() {
  local output
  output="$(python3 "$REPO_ROOT/tests/usage-price-snapshot-schema.py" 2>&1)" || {
    [ -z "$ACCEPTANCE_GROUP_DIR" ] || keep_acceptance_output "$output"
    printf '%s\n' "$output" | tail -n 35
    return 1
  }
  [ -z "$ACCEPTANCE_GROUP_DIR" ] || keep_acceptance_output "$output"
}
acceptance_literal_group <<'GROUP'
check "test_usage_price_snapshot_acceptance" \
  "$(test_usage_price_snapshot_acceptance && echo pass || echo 'usage price snapshot fixtures must pass')"
GROUP

# Run diagnostic measurement fixtures during ordinary validation as well.
test_usage_diagnostic_registry_acceptance() {
  local output
  output="$(python3 "$REPO_ROOT/tests/usage-diagnostic-registry.py" 2>&1)" || {
    [ -z "$ACCEPTANCE_GROUP_DIR" ] || keep_acceptance_output "$output"
    printf '%s\n' "$output" | tail -n 20
    return 1
  }
  [ -z "$ACCEPTANCE_GROUP_DIR" ] || keep_acceptance_output "$output"
}
acceptance_literal_group <<'GROUP'
check "test_usage_diagnostic_registry_acceptance" \
  "$(test_usage_diagnostic_registry_acceptance && echo pass || echo 'usage diagnostic registry fixtures must pass')"
GROUP

test_usage_diagnostic_acceptance() {
  local output
  output="$(python3 "$REPO_ROOT/tests/usage-diagnostic-schema.py" 2>&1)" || {
    [ -z "$ACCEPTANCE_GROUP_DIR" ] || keep_acceptance_output "$output"
    printf '%s\n' "$output" | tail -n 35
    return 1
  }
  [ -z "$ACCEPTANCE_GROUP_DIR" ] || keep_acceptance_output "$output"
}
acceptance_literal_group <<'GROUP'
check "test_usage_diagnostic_acceptance" \
  "$(test_usage_diagnostic_acceptance && echo pass || echo 'usage diagnostic fixtures must pass')"
GROUP

# Run collection segment fixtures during ordinary validation as well.
test_usage_segment_acceptance() {
  local output
  output="$(python3 "$REPO_ROOT/tests/usage-collection-segment-schema.py" 2>&1)" || {
    [ -z "$ACCEPTANCE_GROUP_DIR" ] || keep_acceptance_output "$output"
    printf '%s\n' "$output" | tail -n 35
    return 1
  }
  [ -z "$ACCEPTANCE_GROUP_DIR" ] || keep_acceptance_output "$output"
}
acceptance_literal_group <<'GROUP'
check "test_usage_segment_acceptance" \
  "$(test_usage_segment_acceptance && echo pass || echo 'usage segment fixtures must pass')"
GROUP

# Run attribution fixtures during ordinary validation as well.
test_usage_attribution_acceptance() {
  local output
  output="$(python3 "$REPO_ROOT/tests/usage-attribution-schema.py" 2>&1)" || {
    [ -z "$ACCEPTANCE_GROUP_DIR" ] || keep_acceptance_output "$output"
    printf '%s\n' "$output" | tail -n 35
    return 1
  }
  [ -z "$ACCEPTANCE_GROUP_DIR" ] || keep_acceptance_output "$output"
}
acceptance_literal_group <<'GROUP'
check "test_usage_attribution_acceptance" \
  "$(test_usage_attribution_acceptance && echo pass || echo 'usage attribution fixtures must pass')"
GROUP

# Run independent inventory fixtures during ordinary validation as well.
test_usage_inventory_acceptance() {
  local output
  output="$(python3 "$REPO_ROOT/tests/usage-inventory-schema.py" 2>&1)" || {
    [ -z "$ACCEPTANCE_GROUP_DIR" ] || keep_acceptance_output "$output"
    printf '%s\n' "$output" | tail -n 35
    return 1
  }
  [ -z "$ACCEPTANCE_GROUP_DIR" ] || keep_acceptance_output "$output"
}
acceptance_literal_group <<'GROUP'
check "test_usage_inventory_acceptance" \
  "$(test_usage_inventory_acceptance && echo pass || echo 'usage inventory fixtures must pass')"
GROUP

# Run bounded source-read fixtures during ordinary validation as well.
test_usage_bounded_source_reads_acceptance() {
  local output
  output="$(python3 "$REPO_ROOT/tests/usage-bounded-source-reads.py" 2>&1)" || {
    [ -z "$ACCEPTANCE_GROUP_DIR" ] || keep_acceptance_output "$output"
    printf '%s\n' "$output" | tail -n 35
    return 1
  }
  [ -z "$ACCEPTANCE_GROUP_DIR" ] || keep_acceptance_output "$output"
}
acceptance_literal_group <<'GROUP'
check "test_usage_bounded_source_reads_acceptance" \
  "$(test_usage_bounded_source_reads_acceptance && echo pass || echo 'bounded source read fixtures must pass')"
GROUP

test_usage_source_normalization_acceptance() {
  local output
  output="$(python3 "$REPO_ROOT/tests/usage-source-normalization.py" 2>&1 && python3 "$REPO_ROOT/tests/usage-normalize-cli.py" 2>&1)" || {
    [ -z "$ACCEPTANCE_GROUP_DIR" ] || keep_acceptance_output "$output"
    printf '%s\n' "$output" | tail -n 35
    return 1
  }
  [ -z "$ACCEPTANCE_GROUP_DIR" ] || keep_acceptance_output "$output"
}
acceptance_literal_group <<'GROUP'
check "test_usage_source_normalization_acceptance" \
  "$(test_usage_source_normalization_acceptance && echo pass || echo 'usage source normalization fixtures must pass')"
GROUP

# Run explicit source-selection fixtures during ordinary validation as well.
test_usage_selection_acceptance() {
  local output
  output="$(python3 "$REPO_ROOT/tests/usage-source-selection.py" 2>&1)" || {
    [ -z "$ACCEPTANCE_GROUP_DIR" ] || keep_acceptance_output "$output"
    printf '%s\n' "$output" | tail -n 35
    return 1
  }
  [ -z "$ACCEPTANCE_GROUP_DIR" ] || keep_acceptance_output "$output"
}
acceptance_literal_group <<'GROUP'
check "test_usage_selection_acceptance" \
  "$(test_usage_selection_acceptance && echo pass || echo 'usage selection fixtures must pass')"
GROUP

# Run source normalization fixtures during ordinary validation as well.
test_usage_source_profiles_acceptance() {
  local output
  output="$(python3 "$REPO_ROOT/tests/usage-source-profiles.py" 2>&1)" || {
    [ -z "$ACCEPTANCE_GROUP_DIR" ] || keep_acceptance_output "$output"
    printf '%s\n' "$output" | tail -n 35
    return 1
  }
  [ -z "$ACCEPTANCE_GROUP_DIR" ] || keep_acceptance_output "$output"
}
acceptance_literal_group <<'GROUP'
check "test_usage_source_profiles_acceptance" \
  "$(test_usage_source_profiles_acceptance && echo pass || echo 'usage source normalization fixtures must pass')"
GROUP

# Run synthetic source-profile fixtures during ordinary validation as well.
test_usage_entity_acceptance() {
  local output
  output="$(python3 "$REPO_ROOT/tests/usage-entity-schemas.py" 2>&1)" || {
    [ -z "$ACCEPTANCE_GROUP_DIR" ] || keep_acceptance_output "$output"
    printf '%s\n' "$output" | tail -n 35
    return 1
  }
  [ -z "$ACCEPTANCE_GROUP_DIR" ] || keep_acceptance_output "$output"
}
acceptance_literal_group <<'GROUP'
check "test_usage_entity_acceptance" \
  "$(test_usage_entity_acceptance && echo pass || echo 'usage entity fixtures must pass')"
GROUP

# Run sanitized envelope fixtures during ordinary validation as well.
test_usage_envelope_acceptance() {
  local output
  output="$(python3 "$REPO_ROOT/tests/usage-observation-bundle-schema.py" 2>&1)" || {
    [ -z "$ACCEPTANCE_GROUP_DIR" ] || keep_acceptance_output "$output"
    printf '%s\n' "$output" | tail -n 35
    return 1
  }
  [ -z "$ACCEPTANCE_GROUP_DIR" ] || keep_acceptance_output "$output"
}
acceptance_literal_group <<'GROUP'
check "test_usage_envelope_acceptance" \
  "$(test_usage_envelope_acceptance && echo pass || echo 'usage envelope fixtures must pass')"
GROUP

# Run typed usage schema fixtures during ordinary validation as well.
test_usage_schema_acceptance() {
  local output
  output="$(python3 "$REPO_ROOT/tests/usage-typed-schema.py" 2>&1)" || {
    [ -z "$ACCEPTANCE_GROUP_DIR" ] || keep_acceptance_output "$output"
    printf '%s\n' "$output" | tail -n 35
    return 1
  }
  [ -z "$ACCEPTANCE_GROUP_DIR" ] || keep_acceptance_output "$output"
}
acceptance_literal_group <<'GROUP'
check "test_usage_schema_acceptance" \
  "$(test_usage_schema_acceptance && echo pass || echo 'typed usage schema fixtures must pass')"
GROUP

# Run the canonical encoding fixtures during ordinary validation as well.
test_usage_canonical_acceptance() {
  local output
  output="$(python3 "$REPO_ROOT/tests/usage-canonical-encoding.py" 2>&1)" || {
    [ -z "$ACCEPTANCE_GROUP_DIR" ] || keep_acceptance_output "$output"
    printf '%s\n' "$output" | tail -n 35
    return 1
  }
  [ -z "$ACCEPTANCE_GROUP_DIR" ] || keep_acceptance_output "$output"
}
acceptance_literal_group <<'GROUP'
check "test_usage_canonical_acceptance" \
  "$(test_usage_canonical_acceptance && echo pass || echo 'canonical usage encoding fixtures must pass')"
GROUP

# Workflow entry points and bootstrap contracts are checked without model calls.
test_model_catalog_acceptance() {
  local output
  output="$(python3 "$REPO_ROOT/tests/model-catalog.py" 2>&1)" || {
    [ -z "$ACCEPTANCE_GROUP_DIR" ] || keep_acceptance_output "$output"
    printf '%s\n' "$output" | tail -n 35
    return 1
  }
  [ -z "$ACCEPTANCE_GROUP_DIR" ] || keep_acceptance_output "$output"
}
acceptance_literal_group <<'GROUP'
check "test_model_catalog_acceptance" \
  "$(test_model_catalog_acceptance && echo pass || echo 'offline local catalog schema, freshness and transactional refresh fixtures must pass')"
GROUP

test_model_selection_acceptance() {
  local output
  output="$(python3 "$REPO_ROOT/tests/model-selection.py" 2>&1)" || {
    [ -z "$ACCEPTANCE_GROUP_DIR" ] || keep_acceptance_output "$output"
    printf '%s\n' "$output" | tail -n 35
    return 1
  }
  [ -z "$ACCEPTANCE_GROUP_DIR" ] || keep_acceptance_output "$output"
}
acceptance_literal_group <<'GROUP'
check "test_model_selection_acceptance" \
  "$(test_model_selection_acceptance && echo pass || echo 'conservative quality, eligibility and qualified economics fixtures must pass')"
GROUP

test_model_plan_acceptance() {
  local output
  output="$(python3 "$REPO_ROOT/tests/model-plan.py" 2>&1)" || {
    [ -z "$ACCEPTANCE_GROUP_DIR" ] || keep_acceptance_output "$output"
    printf '%s\n' "$output" | tail -n 35
    return 1
  }
  [ -z "$ACCEPTANCE_GROUP_DIR" ] || keep_acceptance_output "$output"
}
acceptance_literal_group <<'GROUP'
check "test_model_plan_acceptance" \
  "$(test_model_plan_acceptance && echo pass || echo 'compatible plan columns, atomic updates and visible supported resolution fixtures must pass')"
GROUP

acceptance_literal_group <<'GROUP'
check "test_workflow_instruction_contracts" \
  "$( (python3 "$REPO_ROOT/tests/workflow-instructions.py" 2>&1 >&3 3>&- | tee "$ACCEPTANCE_GROUP_LOG" >&2 3>&-; exit "${PIPESTATUS[0]}") 3>&1 && echo pass || echo 'workflow entry points, bootstrap and mode contracts must be consistent')"
GROUP

test_model_workflow_acceptance() {
  local output
  output="$(python3 "$REPO_ROOT/tests/model-workflow.py" 2>&1)" || {
    [ -z "$ACCEPTANCE_GROUP_DIR" ] || keep_acceptance_output "$output"
    printf '%s\n' "$output" | tail -n 60
    return 1
  }
  [ -z "$ACCEPTANCE_GROUP_DIR" ] || keep_acceptance_output "$output"
}
acceptance_literal_group <<'GROUP'
check "test_model_workflow_acceptance" \
  "$(test_model_workflow_acceptance && echo pass || echo 'cached selector callers, guide examples and contract reachability fixtures must pass')"
GROUP

# ── Native hook adapter acceptance ──────────────────────────────────
test_hook_shell_quality_acceptance() {
  local output
  output="$(bash "$REPO_ROOT/tests/hook-shell-quality.sh" 2>&1)" || {
    [ -z "$ACCEPTANCE_GROUP_DIR" ] || keep_acceptance_output "$output"
    printf '%s\n' "$output" | tail -n 35
    return 1
  }
  [ -z "$ACCEPTANCE_GROUP_DIR" ] || keep_acceptance_output "$output"
}
acceptance_literal_group <<'GROUP'
check "test_hook_shell_quality_acceptance" \
  "$(test_hook_shell_quality_acceptance && echo pass || echo 'focused shell delivery functions must meet size and parameter limits')"
GROUP

test_native_hook_adapter_acceptance() {
  local output
  output="$(bash "$REPO_ROOT/tests/log-step-hook.sh" 2>&1)" || {
    [ -z "$ACCEPTANCE_GROUP_DIR" ] || keep_acceptance_output "$output"
    printf '%s\n' "$output" | tail -n 20
    return 1
  }
  [ -z "$ACCEPTANCE_GROUP_DIR" ] || keep_acceptance_output "$output"
}
acceptance_literal_group <<'GROUP'
check "test_native_hook_adapter_acceptance" \
  "$(test_native_hook_adapter_acceptance && echo pass || echo 'native hook dispatch, evidence and ownership fixtures must pass')"
GROUP

# ── Workflow hook coverage acceptance ──────────────────────────────
test_workflow_hook_coverage_acceptance() {
  local output
  output="$(bash "$REPO_ROOT/tests/hook-workflow-contract.sh" 2>&1)" || {
    [ -z "$ACCEPTANCE_GROUP_DIR" ] || keep_acceptance_output "$output"
    printf '%s\n' "$output" | tail -n 35
    return 1
  }
  [ -z "$ACCEPTANCE_GROUP_DIR" ] || keep_acceptance_output "$output"
}
acceptance_literal_group <<'GROUP'
check "test_workflow_hook_coverage_acceptance" \
  "$(test_workflow_hook_coverage_acceptance && echo pass || echo 'workflow correlation, route ownership and approximate prompt contracts must pass')"
GROUP

# ── Exact retrospective timing acceptance ────────────────────────────
test_hook_timing_acceptance() {
  local output
  output="$(bash "$REPO_ROOT/tests/hook-timing.sh" 2>&1)" || {
    [ -z "$ACCEPTANCE_GROUP_DIR" ] || keep_acceptance_output "$output"
    printf '%s\n' "$output" | tail -n 35
    return 1
  }
  [ -z "$ACCEPTANCE_GROUP_DIR" ] || keep_acceptance_output "$output"
}
acceptance_literal_group <<'GROUP'
check "test_hook_timing_acceptance" \
  "$(test_hook_timing_acceptance && echo pass || echo 'exact timing, lint coverage and isolated lifecycle fixtures must pass')"
GROUP

# ── Git-rails decision core acceptance ──────────────────────────────
test_git_rails_acceptance() {
  local output
  output="$(bash "$REPO_ROOT/tests/git-rails.sh" 2>&1)" || {
    [ -z "$ACCEPTANCE_GROUP_DIR" ] || keep_acceptance_output "$output"
    printf '%s\n' "$output" | tail -n 35
    return 1
  }
  [ -z "$ACCEPTANCE_GROUP_DIR" ] || keep_acceptance_output "$output"
}
acceptance_literal_group <<'GROUP'
check "test_git_rails_acceptance" \
  "$(test_git_rails_acceptance && echo pass || echo 'git-rails event, registry, grammar and resolution fixtures must pass')"
GROUP

# ── Tracked public hygiene ──────────────────────────────────────────
test_user_hook_installation_acceptance() {
  local output
  output="$(bash "$REPO_ROOT/tests/hook-install.sh" 2>&1)" || {
    [ -z "$ACCEPTANCE_GROUP_DIR" ] || keep_acceptance_output "$output"
    printf '%s\n' "$output" | tail -n 20
    return 1
  }
  [ -z "$ACCEPTANCE_GROUP_DIR" ] || keep_acceptance_output "$output"
}
acceptance_literal_group <<'GROUP'
check "test_user_hook_installation_acceptance" \
  "$(test_user_hook_installation_acceptance && echo pass || echo 'owned user hook lifecycle and isolated deployment fixtures must pass')"
GROUP

# ── State tool acceptance ───────────────────────────────────────────
test_state_tool_acceptance() {
  local output
  output="$(python3 "$REPO_ROOT/tests/state-tool.py" 2>&1)" || {
    [ -z "$ACCEPTANCE_GROUP_DIR" ] || keep_acceptance_output "$output"
    printf '%s\n' "$output" | tail -n 35
    return 1
  }
  [ -z "$ACCEPTANCE_GROUP_DIR" ] || keep_acceptance_output "$output"
}
acceptance_literal_group <<'GROUP'
check "test_state_tool_acceptance" \
  "$(test_state_tool_acceptance && echo pass || echo 'state tool reads, guarded writes, receipts, lock and recovery fixtures must pass')"
GROUP

test_codegraph_navigation_acceptance() {
  local output
  output="$(python3 -IB "$REPO_ROOT/tests/codegraph-navigation.py" 2>&1)" || {
    [ -z "$ACCEPTANCE_GROUP_DIR" ] || keep_acceptance_output "$output"
    printf '%s\n' "$output" | tail -n 35
    return 1
  }
  [ -z "$ACCEPTANCE_GROUP_DIR" ] || keep_acceptance_output "$output"
}
acceptance_literal_group <<'GROUP'
check "test_codegraph_navigation_acceptance" \
  "$(test_codegraph_navigation_acceptance && echo pass || echo 'offline CodeGraph navigation fixtures must pass')"
GROUP

# Every acceptance group above may run beside the others: the resource inventory finds no
# shared tracked file, port, lock or home write. A group that fails under contention
# leaves this table rather than gaining a retry.
ACCEPTANCE_PARALLEL_GROUPS=(
  test_usage_warning_acceptance
  test_usage_report_acceptance
  test_usage_resolution_acceptance
  test_usage_publication_acceptance
  test_usage_contract_export_acceptance
  test_usage_current_snapshot_acceptance
  test_usage_projection_acceptance
  test_usage_receipt_acceptance
  test_usage_analysis_corpus_acceptance
  test_usage_warning_policy_acceptance
  test_usage_pricing_scenario_acceptance
  test_usage_price_snapshot_acceptance
  test_usage_diagnostic_registry_acceptance
  test_usage_diagnostic_acceptance
  test_usage_segment_acceptance
  test_usage_attribution_acceptance
  test_usage_inventory_acceptance
  test_usage_bounded_source_reads_acceptance
  test_usage_source_normalization_acceptance
  test_usage_selection_acceptance
  test_usage_source_profiles_acceptance
  test_usage_entity_acceptance
  test_usage_envelope_acceptance
  test_usage_schema_acceptance
  test_usage_canonical_acceptance
  test_model_catalog_acceptance
  test_model_selection_acceptance
  test_model_plan_acceptance
  test_workflow_instruction_contracts
  test_model_workflow_acceptance
  test_hook_shell_quality_acceptance
  test_native_hook_adapter_acceptance
  test_workflow_hook_coverage_acceptance
  test_hook_timing_acceptance
  test_git_rails_acceptance
  test_user_hook_installation_acceptance
  test_state_tool_acceptance
  test_codegraph_navigation_acceptance
)
# The longest groups start first, so that the slowest of them does not begin near the end
# of the region and bound its wall time; results are still printed in registration order.
ACCEPTANCE_FIRST_GROUPS=(
  test_git_rails_acceptance
  test_state_tool_acceptance
)
run_acceptance_groups

hygiene_tracked_tree_result() {
  local pattern_file pattern_status=0
  pattern_file="$(hygiene_patterns_path)" || pattern_status=$?
  if [ "$pattern_status" -eq 2 ]; then
    echo 'skip: no local private hygiene pattern file is configured'
    return 0
  fi
  if [ "$pattern_status" -ne 0 ]; then
    echo 'tracked publication scope has an invalid private pattern configuration'
    return 0
  fi
  run_public_hygiene "$(pwd -P)" "$pattern_file" && echo pass || echo 'tracked publication scope requires redaction'
}
check "test_public_hygiene_tracked_tree_excludes_private_tokens" \
  "$(hygiene_tracked_tree_result)"

# ── Harness git-rails capability records ─────────────────────────────
# The Claude record pins the harness facts the git-rails adapter relies on: event,
# exit/JSON protocol, permission modes that can show an ask to a human, permission
# rule match semantics, failure mode and residual risks. The Codex record declares
# that only textual rules apply there. Every field is read from its own anchored
# line inside the "## git-rails" section, so each check fails independently.
GIT_RAILS_CLAUDE_CAPS=harness/claude/capabilities.md
GIT_RAILS_CODEX_CAPS=harness/codex/capabilities.md
GIT_RAILS_ASK_PAYLOAD='{"hookSpecificOutput":{"hookEventName":"PreToolUse","permissionDecision":"ask","permissionDecisionReason":"<diagnostic>"}}'

git_rails_section() {
  awk '$0 == "## git-rails" { inside = 1; next } inside && /^## / { exit } inside' \
    "$GIT_RAILS_CLAUDE_CAPS" 2>/dev/null
}

# Succeeds when exactly one line of the git-rails section matches the extended regex.
git_rails_field_once() {
  [ "$(git_rails_section | grep -cE -- "$1")" = 1 ]
}

# The recorded runtime must be a release that offers the blocking failure option.
git_rails_runtime_supports_blocking_failure() {
  local version
  git_rails_field_once '^runtime: ' || return 1
  git_rails_field_once '^runtime: Claude Code [0-9]+\.[0-9]+\.[0-9]+$' || return 1
  version="$(git_rails_section | sed -n 's/^runtime: Claude Code //p')"
  [ "$(printf '%s\n%s\n' 2.1.295 "$version" | sort -V | head -n 1)" = 2.1.295 ]
}

git_rails_evidence_cites_official_pages() {
  local page
  for page in hooks permissions permission-modes; do
    git_rails_field_once "^evidence: https://code\\.claude\\.com/docs/en/${page}\$" || return 1
  done
}

git_rails_ask_modes_line_anchored() {
  [ "$(grep -c '^git-rails ask-capable modes:' "$GIT_RAILS_CLAUDE_CAPS" 2>/dev/null)" = 1 ] || return 1
  git_rails_field_once '^git-rails ask-capable modes: [A-Za-z]+(, [A-Za-z]+)*$'
}

# Only documented permission_mode values may be listed. dontAsk denies every prompt and
# bypassPermissions approves without one, so neither can carry an ask to a human.
git_rails_ask_modes_documented() {
  local line mode seen=' '
  local -a modes
  line="$(git_rails_section | sed -n 's/^git-rails ask-capable modes: //p')"
  [ -n "$line" ] || return 1
  IFS=',' read -r -a modes <<< "$line"
  for mode in "${modes[@]}"; do
    mode="${mode# }"
    case "$mode" in
      default|plan|acceptEdits|auto) ;;
      *) return 1 ;;
    esac
    case "$seen" in *" $mode "*) return 1 ;; esac
    seen="$seen$mode "
  done
}

# The adapter's allowlist is a constant in the core so that editing the record never changes
# enforcement on its own; the constant and the anchored record line must name the same modes.
git_rails_core_ask_modes_match_record() {
  local line
  line="$(git_rails_section | sed -n 's/^git-rails ask-capable modes: //p')"
  [ -n "$line" ] || return 1
  python3 -I - "$REPO_ROOT/hooks/git_rails.py" "$line" 2>/dev/null <<'PYASKMODES'
import ast
import sys


def constant(tree: ast.Module) -> object:
    for node in tree.body:
        if isinstance(node, ast.Assign):
            names = [target.id for target in node.targets if isinstance(target, ast.Name)]
        elif isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name):
            names = [node.target.id]
        else:
            continue
        if 'ASK_CAPABLE_MODES' not in names or node.value is None:
            continue
        value = node.value
        if (isinstance(value, ast.Call) and isinstance(value.func, ast.Name)
                and value.func.id == 'frozenset' and len(value.args) == 1):
            value = value.args[0]
        return ast.literal_eval(value)
    return None


with open(sys.argv[1], encoding='utf-8') as source:
    modes = constant(ast.parse(source.read()))
recorded = sys.argv[2].split(', ')
valid = isinstance(modes, (tuple, list, set, frozenset)) and all(isinstance(mode, str) for mode in modes)
sys.exit(0 if valid and len(set(modes)) == len(modes) and sorted(modes) == sorted(recorded) else 1)
PYASKMODES
}

git_rails_prefix_rule_forms_recorded() {
  local line
  git_rails_field_once '^deny-rule prefix: ' || return 1
  line="$(git_rails_section | grep '^deny-rule prefix: ')"
  [[ "$line" == *' *)'* && "$line" == *':*)'* ]]
}

# The logging record stays first and unchanged; the git-rails record is appended after it.
git_rails_logging_record_precedes_section() {
  local heading line
  heading="$(grep -nx '## git-rails' "$GIT_RAILS_CLAUDE_CAPS" 2>/dev/null | head -n 1 | cut -d: -f1)"
  [ -n "$heading" ] || return 1
  [ "$(head -n 1 "$GIT_RAILS_CLAUDE_CAPS")" = '# Claude logging capabilities' ] || return 1
  for line in 'hooks: yes' 'profile: claude-stop-v1' 'verified: 2026-10-25' 'runtime: Claude Code 2.1.309'; do
    [ "$(grep -nxF "$line" "$GIT_RAILS_CLAUDE_CAPS" | head -n 1 | cut -d: -f1)" -lt "$heading" ] 2>/dev/null || return 1
  done
}

git_rails_codex_declaration_follows_logging_record() {
  local declaration
  [ "$(grep -cxF 'git-rails: none (textual rules only)' "$GIT_RAILS_CODEX_CAPS" 2>/dev/null)" = 1 ] || return 1
  declaration="$(grep -nxF 'git-rails: none (textual rules only)' "$GIT_RAILS_CODEX_CAPS" | cut -d: -f1)"
  [ "$(head -n 1 "$GIT_RAILS_CODEX_CAPS")" = '# Codex logging capabilities' ] || return 1
  [ "$(grep -nxF 'hooks: no' "$GIT_RAILS_CODEX_CAPS" | head -n 1 | cut -d: -f1)" -lt "$declaration" ] 2>/dev/null
}

check "GIT-RAILS: Claude capability record has exactly one git-rails section" \
  "$([ "$(grep -cx '## git-rails' "$GIT_RAILS_CLAUDE_CAPS" 2>/dev/null)" = 1 ] && echo pass || echo "$GIT_RAILS_CLAUDE_CAPS must contain exactly one '## git-rails' heading")"

check "GIT-RAILS: section names the capability" \
  "$(git_rails_field_once '^name: git-rails$' && echo pass || echo "git-rails section must contain exactly one 'name: git-rails' line")"

check "GIT-RAILS: section declares state yes" \
  "$(git_rails_field_once '^state: ' && git_rails_field_once '^state: yes$' && echo pass || echo "git-rails section must contain exactly one state line, 'state: yes'")"

check "GIT-RAILS: section pins a runtime that offers the blocking failure option" \
  "$(git_rails_runtime_supports_blocking_failure && echo pass || echo "git-rails section must contain one 'runtime: Claude Code X.Y.Z' line at 2.1.295 or later")"

check "GIT-RAILS: section records its verification date" \
  "$(git_rails_field_once '^verified: ' && git_rails_field_once '^verified: [0-9]{4}-[0-9]{2}-[0-9]{2}$' && echo pass || echo "git-rails section must contain exactly one 'verified: YYYY-MM-DD' line")"

check "GIT-RAILS: section cites the official hooks, permissions and permission-modes pages" \
  "$(git_rails_evidence_cites_official_pages && echo pass || echo "git-rails section must contain one 'evidence: https://code.claude.com/docs/en/<page>' line for hooks, permissions and permission-modes")"

check "GIT-RAILS: section names the PreToolUse event" \
  "$(git_rails_field_once '^event: PreToolUse$' && echo pass || echo "git-rails section must contain exactly one 'event: PreToolUse' line")"

check "GIT-RAILS: section names the Bash tool" \
  "$(git_rails_field_once '^tool: Bash$' && echo pass || echo "git-rails section must contain exactly one 'tool: Bash' line")"

check "GIT-RAILS: deny is exit 2 with the diagnostic on stderr" \
  "$(git_rails_field_once '^deny: exit 2 .*stderr' && echo pass || echo "git-rails section must contain exactly one 'deny: exit 2 … stderr' line")"

check "GIT-RAILS: ask is exit 0 with JSON on stdout and the diagnostic on stderr" \
  "$(git_rails_field_once '^ask: exit 0 .*stdout.*stderr' && echo pass || echo "git-rails section must contain exactly one 'ask: exit 0 … stdout … stderr' line")"

check "GIT-RAILS: ask payload carries permissionDecision and permissionDecisionReason" \
  "$([ "$(git_rails_section | grep -cxF "ask-output: $GIT_RAILS_ASK_PAYLOAD")" = 1 ] && echo pass || echo "git-rails section must contain exactly one 'ask-output: $GIT_RAILS_ASK_PAYLOAD' line")"

check "GIT-RAILS: allow is never emitted" \
  "$(git_rails_field_once '^allow: never emitted' && echo pass || echo "git-rails section must contain exactly one 'allow: never emitted …' line")"

check "GIT-RAILS: ask-capable permission modes are one anchored line" \
  "$(git_rails_ask_modes_line_anchored && echo pass || echo "$GIT_RAILS_CLAUDE_CAPS must contain exactly one 'git-rails ask-capable modes: <mode>, <mode>' line, inside the git-rails section")"

check "GIT-RAILS: ask-capable modes are documented modes that can reach a human" \
  "$(git_rails_ask_modes_documented && echo pass || echo 'ask-capable modes must be distinct documented permission_mode values; dontAsk, bypassPermissions and unknown names are not ask-capable')"

check "GIT-RAILS: core ask-capable modes equal the capability record line" \
  "$(git_rails_core_ask_modes_match_record && echo pass || echo "hooks/git_rails.py ASK_CAPABLE_MODES must name exactly the modes of the 'git-rails ask-capable modes:' line in $GIT_RAILS_CLAUDE_CAPS")"

check "GIT-RAILS: exact Bash permission rule semantics are recorded" \
  "$(git_rails_field_once '^deny-rule exact: Bash\(' && echo pass || echo "git-rails section must contain exactly one 'deny-rule exact: Bash(…)' line")"

check "GIT-RAILS: prefix Bash permission rule semantics cover both wildcard forms" \
  "$(git_rails_prefix_rule_forms_recorded && echo pass || echo "git-rails section must contain exactly one 'deny-rule prefix:' line naming both the ' *)' and ':*)' forms")"

check "GIT-RAILS: compound-command rule matching is recorded" \
  "$(git_rails_field_once '^deny-rule compound: ' && echo pass || echo "git-rails section must contain exactly one 'deny-rule compound:' line")"

check "GIT-RAILS: precedence of permission rules over hook output is recorded" \
  "$(git_rails_field_once '^deny-rule precedence: ' && echo pass || echo "git-rails section must contain exactly one 'deny-rule precedence:' line")"

check "GIT-RAILS: handler failure mode is the blocking option" \
  "$(git_rails_field_once '^failure-mode: onFailure "block"' && echo pass || echo "git-rails section must contain exactly one 'failure-mode: onFailure \"block\" …' line")"

check "GIT-RAILS: handler timeout unit is recorded" \
  "$(git_rails_field_once '^timeout-unit: seconds' && echo pass || echo "git-rails section must contain exactly one 'timeout-unit: seconds …' line")"

check "GIT-RAILS: section lists its limitations" \
  "$(git_rails_field_once '^limitations:$' && echo pass || echo "git-rails section must contain exactly one 'limitations:' line")"

for git_rails_risk in 1 2 3 4 5 6 7 8 9 10; do
  check "GIT-RAILS: residual risk X$git_rails_risk is recorded" \
    "$(git_rails_field_once "^\\| X$git_rails_risk \\| " && echo pass || echo "git-rails section must contain exactly one '| X$git_rails_risk | …' residual-risk row")"
done
unset git_rails_risk

check "GIT-RAILS: logging record stays first and precedes the git-rails section" \
  "$(git_rails_logging_record_precedes_section && echo pass || echo "$GIT_RAILS_CLAUDE_CAPS must keep its logging record first, followed by one '## git-rails' section")"

check "GIT-RAILS: Codex declares textual rules only" \
  "$(git_rails_codex_declaration_follows_logging_record && echo pass || echo "$GIT_RAILS_CODEX_CAPS must keep its logging record and add exactly one 'git-rails: none (textual rules only)' line after it")"

# ── Safety rails enforcement, owner approval and the restack journal ──
# Every Safety rails row records what the git-rails hook does with that operation, using
# one value from the anchored vocabulary line, so a reader can tell an enforced rail from a
# textual one. The owner-approval protocol and the never-evade rule sit in the same section.
# /restack documents the journal the hook verifies and the only command forms it accepts.
# The capability record carries the residual risks found while building the hook. Text
# that consumer projects receive names no spec, subtask, decision record or task path.
SAFETY_RAILS_RULE=rules/contract-git-flow.md
SAFETY_RAILS_VOCABULARY='Enforcement values for the safety rails: `hook: deny` | `hook: ask` | `hook: allow with restack journal` | `hook: allow with composite journal` | `text only`.'
SAFETY_RAILS_HEADER='| Operation | Policy | Enforcement |'
RESTACK_WORKFLOW=workflows/restack.md
RESTACK_REBASE_FORM='git rebase --onto <new-sha> <old-sha> <branch>'
RESTACK_PUSH_FORM='git push --force-with-lease=refs/heads/<b>:<sha> origin <b>'
RESTACK_ABSENT_PUSH_FORM='git push --force-with-lease=refs/heads/<b>: origin <b>'
PIPELINE_IDENTIFIER_RE='spec[ -]?[0-9]|\bT-[0-9]|ADR-[0-9]|\.ai/(specs|adr|tasks|memory)|[0-9]{2}[a-z]?-[a-z0-9-]+\.md'

safety_rails_section() {
  awk '$0 == "## Safety rails" { inside = 1; next } inside && /^## / { exit } inside' \
    "$SAFETY_RAILS_RULE" 2>/dev/null
}

# Table rows of the section, without the header and separator lines.
safety_rails_rows() {
  safety_rails_section | grep '^|' | grep -vxF "$SAFETY_RAILS_HEADER" | grep -vE '^\|[- |]+\|$'
}

safety_rails_vocabulary_values() {
  [ "$(grep -c '^Enforcement values for the safety rails: ' "$SAFETY_RAILS_RULE" 2>/dev/null)" = 1 ] || return 1
  safety_rails_section | grep -xF "$SAFETY_RAILS_VOCABULARY" \
    | sed 's/^Enforcement values for the safety rails: //; s/\.$//' \
    | awk -F' [|] ' '{ for (i = 1; i <= NF; i++) print $i }'
}

# Prints every row that lacks exactly three cells or whose Enforcement cell is not one
# vocabulary value; a cell naming two values is not a vocabulary value.
safety_rails_offending_rows() {
  local values row cell
  values="$(safety_rails_vocabulary_values)"
  while IFS= read -r row; do
    [ -n "$row" ] || continue
    if [ "$(printf '%s\n' "$row" | awk -F'|' '{ print NF }')" != 5 ]; then
      printf '%s\n' "$row"
      continue
    fi
    cell="$(printf '%s\n' "$row" | awk -F'|' '{ print $4 }' | sed 's/^ *//; s/ *$//')"
    printf '%s\n' "$values" | grep -qxF -- "$cell" || printf '%s\n' "$row"
  done <<< "$(safety_rails_rows)"
}

safety_rails_enforcement_complete() {
  [ -n "$(safety_rails_vocabulary_values)" ] || return 1
  [ "$(safety_rails_section | grep -cxF "$SAFETY_RAILS_HEADER")" = 1 ] || return 1
  [ -n "$(safety_rails_rows)" ] || return 1
  [ -z "$(safety_rails_offending_rows)" ]
}

# Echoes pass when the first row naming the operation records the expected Enforcement.
safety_rail_enforced_as() {
  local operation="$1" expected="$2" cell
  cell="$(safety_rails_rows | grep -F -- "$operation" | head -n 1 | awk -F'|' '{ print $4 }' | sed 's/^ *//; s/ *$//')"
  if [ "$cell" = "$expected" ]; then
    echo pass
  else
    echo "contract-git-flow.md safety-rail row for $operation must record Enforcement $expected, found '${cell:-no row or no cell}'"
  fi
}

owner_approval_protocol_flat() {
  safety_rails_section \
    | awk '$0 == "### Owner approval protocol" { inside = 1; next } inside && /^#{2,3} / { exit } inside' \
    | tr '\n' ' ' | tr -s ' '
}

owner_approval_protocol_has() {
  local phrase
  [ "$(grep -cx '### Owner approval protocol' "$SAFETY_RAILS_RULE" 2>/dev/null)" = 1 ] || return 1
  for phrase in "$@"; do
    owner_approval_protocol_flat | grep -qF -- "$phrase" || return 1
  done
}

restack_journal_section() {
  awk '$0 == "## Recovery journal" { inside = 1; next } inside && /^## / { exit } inside' \
    "$RESTACK_WORKFLOW" 2>/dev/null
}

restack_journal_has() {
  local phrase flat
  [ "$(grep -cx '## Recovery journal' "$RESTACK_WORKFLOW" 2>/dev/null)" = 1 ] || return 1
  flat="$(restack_journal_section | tr '\n' ' ' | tr -s ' ')"
  for phrase in "$@"; do
    printf '%s' "$flat" | grep -qF -- "$phrase" || return 1
  done
}

# The section's one JSON example parses and carries every field the hook verifies.
restack_journal_schema_documented() {
  local section
  [ "$(grep -cx '## Recovery journal' "$RESTACK_WORKFLOW" 2>/dev/null)" = 1 ] || return 1
  section="$(restack_journal_section)"
  printf '%s\n' "$section" | grep -qE -- "$PIPELINE_IDENTIFIER_RE" && return 1
  python3 -I - "$section" 2>/dev/null <<'PYRESTACKJOURNAL'
import json
import re
import sys

blocks = re.findall(r'^```json\n(.*?)^```$', sys.argv[1], re.S | re.M)
if len(blocks) != 1:
    sys.exit(1)
try:
    journal = json.loads(blocks[0])
except ValueError:
    sys.exit(1)
top = {'schema_version', 'repository_common_dir', 'task_path', 'target',
       'publication_authorized', 'order', 'branches'}
per_branch = {'original_base_commit', 'original_tip', 'replayed_tip', 'expected_remote_tip'}
valid = (
    isinstance(journal, dict) and top <= journal.keys()
    and journal['schema_version'] == 1
    and isinstance(journal['target'], dict) and {'branch', 'sha'} <= journal['target'].keys()
    and journal['publication_authorized'] is False
    and isinstance(journal['order'], list) and len(journal['order']) > 0
    and all(isinstance(name, str) for name in journal['order'])
    and isinstance(journal['branches'], dict)
    and set(journal['order']) <= journal['branches'].keys()
    and all(isinstance(entry, dict) and per_branch <= entry.keys()
            for entry in journal['branches'].values())
)
sys.exit(0 if valid else 1)
PYRESTACKJOURNAL
}

# The first accepted form is present, and every occurrence of the command stem, up to its
# closing backtick, is one of the accepted forms.
restack_command_forms_exact() {
  local stem="$1"
  shift
  grep -qF -- "$1" "$RESTACK_WORKFLOW" 2>/dev/null || return 1
  ! grep -oE -- "$stem[^\`]*" "$RESTACK_WORKFLOW" | grep -vxF "${@/#/-e}" | grep -q .
}

check "SAFETY: every Safety rails row has exactly one Enforcement value from the vocabulary" \
  "$(safety_rails_enforcement_complete && echo pass || echo "contract-git-flow.md → ## Safety rails needs the header '$SAFETY_RAILS_HEADER' and one vocabulary value per row; offending rows: $(safety_rails_offending_rows | head -n 3 | tr '\n' ' ')")"

check "SAFETY: pushing to a subtask branch is recorded as a textual rail" \
  "$(safety_rail_enforced_as '`git push` to a subtask branch' '`text only`')"
check "SAFETY: pushing to a protected branch is recorded as a hook ask" \
  "$(safety_rail_enforced_as 'any protected branch' '`hook: ask`')"
check "SAFETY: git push --force is recorded as a hook ask" \
  "$(safety_rail_enforced_as '`git push --force`' '`hook: ask`')"
check "SAFETY: the replayed-branch lease push is recorded as allowed with the restack journal" \
  "$(safety_rail_enforced_as "\`$RESTACK_PUSH_FORM\`" '`hook: allow with restack journal`')"
check "SAFETY: branch deletion is recorded as a hook ask" \
  "$(safety_rail_enforced_as 'Branch deletion' '`hook: ask`')"
check "SAFETY: gh pr merge is recorded as a hook ask" \
  "$(safety_rail_enforced_as '`gh pr merge`' '`hook: ask`')"
check "SAFETY: blanket staging is recorded as a hook deny" \
  "$(safety_rail_enforced_as '`git add -A`' '`hook: deny`')"
check "SAFETY: git rebase outside /restack is recorded as a hook ask" \
  "$(safety_rail_enforced_as '`git rebase` outside' '`hook: ask`')"
check "SAFETY: the restack replay is recorded as allowed with the restack journal" \
  "$(safety_rail_enforced_as "\`$RESTACK_REBASE_FORM\`" '`hook: allow with restack journal`')"
check "SAFETY: git reset --hard is recorded as a hook ask" \
  "$(safety_rail_enforced_as '`git reset --hard`' '`hook: ask`')"

check "SAFETY: branch deletion needs owner approval, and no rule file names a spec by number" \
  "$(safety_rails_rows | grep -F 'Branch deletion' | head -n 1 | grep -qiF 'owner approval required unless verified child cleanup or Finalization applies' && ! grep -rqiE '\bspecs? #?[0-9]+' rules/ 2>/dev/null && ! safety_rails_section | grep -qE -- "$PIPELINE_IDENTIFIER_RE" && echo pass || echo "contract-git-flow.md branch-deletion row must read 'owner approval required unless verified child cleanup or Finalization applies', and no rule file or Safety rails text may name a spec, subtask or decision record")"

check "SAFETY: no reader keeps the unconditional branch-deletion ban" \
  "$(grep -rniE 'Branch deletion \| \*\*Forbidden|branch deletion (is|stays) forbidden|child exception pending' rules/ workflows/ templates/ docs/USAGE.md docs/SPEC-RUN-QUICKSTART.md 2>/dev/null | grep -q . && echo "a reader still states the old branch-deletion policy: $(grep -rlniE 'Branch deletion \| \*\*Forbidden|branch deletion (is|stays) forbidden|child exception pending' rules/ workflows/ templates/ docs/USAGE.md docs/SPEC-RUN-QUICKSTART.md 2>/dev/null | tr '\n' ' ')" || echo pass)"

check "SAFETY: an Enforcement of hook: ask grants no right beyond the Policy column" \
  "$(owner_approval_protocol_has 'A `hook: ask` row grants no right' && echo pass || echo "contract-git-flow.md → ### Owner approval protocol must state that a hook: ask row grants no right beyond its Policy")"

check "SAFETY: owner approval starts with an explanation in chat before the command" \
  "$(owner_approval_protocol_has 'explain in chat: the exact command, which rail it crosses, why it is needed, what can be lost, and how to undo it' && echo pass || echo "contract-git-flow.md → ### Owner approval protocol must require the exact command, the rail, the reason, the possible loss and the undo before an ask operation")"

check "SAFETY: owner approval covers one execution and a rejection is final" \
  "$(owner_approval_protocol_has 'Approval covers that one execution only' 'A rejection is final for that operation' 'do not retry or rephrase the command' && echo pass || echo "contract-git-flow.md → ### Owner approval protocol must limit approval to one execution and make a rejection final without retry or rephrasing")"

check "SAFETY: owner approval unavailable stops and hands the command to the owner" \
  "$(owner_approval_protocol_has '`owner-approval-unavailable`' 'give the owner the explanation and the exact command' '`! <command>`' 'or gives other instructions' && echo pass || echo "contract-git-flow.md → ### Owner approval protocol must stop on owner-approval-unavailable and let the owner run the command outside the agent or give other instructions")"

check "SAFETY: a denied command is never wrapped or rephrased to evade the check" \
  "$([ "$(grep -cF 'Never wrap or rephrase a denied command to evade the check.' "$SAFETY_RAILS_RULE" 2>/dev/null)" = 1 ] && safety_rails_section | grep -qF 'Never wrap or rephrase a denied command to evade the check.' && echo pass || echo "contract-git-flow.md → ## Safety rails must state once: 'Never wrap or rephrase a denied command to evade the check.'")"

check "RESTACK: the recovery journal section documents every schema field" \
  "$(restack_journal_schema_documented && echo pass || echo "restack.md → ## Recovery journal must hold one JSON example with schema_version 1, repository_common_dir, task_path, target.branch/sha, publication_authorized false, order and branches.<b>.original_base_commit/original_tip/replayed_tip/expected_remote_tip, and no pipeline identifiers")"

check "RESTACK: publication_authorized is true only with --allow-pr" \
  "$(restack_journal_has '`publication_authorized` is `true` only when `/restack` runs with `--allow-pr`' && echo pass || echo "restack.md → ## Recovery journal must tie publication_authorized to --allow-pr")"

check "RESTACK: expected_remote_tip is a SHA, \"absent\" or null" \
  "$(restack_journal_has '`expected_remote_tip` is a SHA, `"absent"`' 'or `null`' && echo pass || echo "restack.md → ## Recovery journal must define expected_remote_tip as a SHA, \"absent\" or null")"

check "RESTACK: order lists the branches to replay and fixes each replay base" \
  "$(restack_journal_has '`order` lists only the branches to replay, in replay order' 'the first entry is replayed onto `target.sha`' "each later entry onto the previous entry's \`replayed_tip\`" && echo pass || echo "restack.md → ## Recovery journal must define order as the replay list: the first entry onto target.sha, each later one onto the previous entry's replayed_tip")"

check "RESTACK: every replay uses the exact rebase form" \
  "$(restack_command_forms_exact 'git rebase --onto' "$RESTACK_REBASE_FORM" && echo pass || echo "restack.md must name '$RESTACK_REBASE_FORM' and use no other git rebase --onto form")"

check "RESTACK: every publication uses the exact explicit-lease push form" \
  "$(restack_command_forms_exact 'git push --force-with-lease=' "$RESTACK_PUSH_FORM" "$RESTACK_ABSENT_PUSH_FORM" && echo pass || echo "restack.md must name '$RESTACK_PUSH_FORM' and use no lease form other than it and '$RESTACK_ABSENT_PUSH_FORM'")"

while IFS='|' read -r git_rails_risk git_rails_risk_re git_rails_risk_desc; do
  check "GIT-RAILS: residual risk X$git_rails_risk records $git_rails_risk_desc" \
    "$(git_rails_field_once "^\\| X$git_rails_risk \\| .*$git_rails_risk_re" && ! git_rails_section | grep -E "^\\| X$git_rails_risk \\| " | grep -qE -- "$PIPELINE_IDENTIFIER_RE" && echo pass || echo "git-rails section must contain exactly one '| X$git_rails_risk | …' row on $git_rails_risk_desc, without pipeline identifiers")"
done <<'GITRAILSRESIDUALS'
11|hooks/git-rails\.sh.*uninstall.*earlier installers|the checkout-bound entrypoint and the uninstall step
12|prefilter matches only the literal|the literal-word prefilter
13|cannot stat.*reads as absent|an unstattable registry path
14|without `head` or `tr`.*`python3`.*denied|a degraded PATH
15|`man -P`.*`diff\.external`.*commit hooks|state changed within the same command
16|`for-each-repo`.*`stash drop`|unlisted runners and operations
17|Restack.*--continue.*no remote.*journal files|the restack journal limits
18|deny rules.*unregistered.*here-document.*reinstall|the user-level deny rules
20|`gh pr close --delete-branch`.*are not enforced|the gh operations outside the rules
21|production scope.*known to be harmless.*`orchestrail\.\*` configuration|text judged by an allow-list
22|production scope.*found by name.*is not seen|deployments the text does not reveal
23|production scope.*`gh api` writes.*refs ask.*`gh secret set`.*stay unenforced|the gh writes a production scope checks
GITRAILSRESIDUALS
unset git_rails_risk git_rails_risk_re git_rails_risk_desc

# The rules and the hook differ in reach: the rules govern listed operations, but the hook
# also denies forms it cannot verify and every relevant command while its registry or
# runtime is unusable, and it allows any forced push the journal verifies, not only the
# form /restack uses. The text must claim neither less blocking nor narrower acceptance.
safety_rails_flat() {
  safety_rails_section | tr '\n' ' ' | tr -s ' '
}

safety_rails_has() {
  local phrase
  for phrase in "$@"; do
    safety_rails_flat | grep -qF -- "$phrase" || return 1
  done
}

check "SAFETY: no reader claims read-only or unlisted git commands are never blocked" \
  "$(grep -rniE 'read-only git commands are never blocked|absent from this table are not checked by the hook' rules/ workflows/ docs/USAGE.md 2>/dev/null | grep -q . && echo "a reader claims the hook never blocks read-only or unlisted commands: $(grep -rliE 'read-only git commands are never blocked|absent from this table are not checked by the hook' rules/ workflows/ docs/USAGE.md 2>/dev/null | tr '\n' ' ')" || echo pass)"

check "SAFETY: unlisted operations are ungoverned, yet the hook still denies unverifiable forms and an unusable registry or runtime" \
  "$(safety_rails_has 'The rules check no read-only or unlisted operation' 'the hook still denies any git or gh command it cannot verify' 'while the project registry or the hook runtime is unusable' 'harness capability record' && echo pass || echo "contract-git-flow.md → ## Safety rails must say the rules check no read-only or unlisted operation while the hook still denies unverifiable forms and every relevant command while the registry or runtime is unusable, pointing at the harness capability record")"

check "SAFETY: the journal-verified lease row covers every destination the journal verifies" \
  "$(safety_rails_rows | grep -F "\`$RESTACK_PUSH_FORM\`" | head -n 1 | grep -qF 'the restack journal verifies for every destination' && echo pass || echo "contract-git-flow.md lease row allowed with the restack journal must say the journal verifies every destination, not only the form /restack uses")"

check "SAFETY: the lease row that asks names pushes the journal does not verify" \
  "$(safety_rails_rows | grep -F '`+` refspec' | head -n 1 | grep -qF 'the restack journal does not verify' && ! grep -qF 'Any other lease form' "$SAFETY_RAILS_RULE" && echo pass || echo "contract-git-flow.md must record as hook: ask the forced pushes the restack journal does not verify, not 'any other lease form'")"

check "SAFETY: the opaque-forms row applies to governed git and gh invocations" \
  "$(safety_rails_rows | grep -F '`GIT_*` assignments' | head -n 1 | grep -qF 'governed by a row of this table' && echo pass || echo "contract-git-flow.md opaque-forms row must be limited to git or gh commands governed by a row of the table")"

check "RESTACK: the workflow's command forms are its own, not the hook's acceptance set" \
  "$(! grep -qiF 'hook accepts exactly' "$RESTACK_WORKFLOW" 2>/dev/null && restack_journal_has 'This workflow uses exactly these command forms' 'only when exactly one journal verifies it' && echo pass || echo "restack.md → ## Recovery journal must say the workflow uses exactly these forms and the hook allows a replay or forced push only when exactly one journal verifies it, never that the hook accepts exactly these forms")"

check "RESTACK: a set rebase.updateRefs stops the replay instead of a retry in another form" \
  "$(restack_journal_has 'When `rebase.updateRefs` is true' '**stop**' 'never retry the replay in another form' && echo pass || echo "restack.md → ## Recovery journal must stop when rebase.updateRefs is true or the hook asks about a replay, and never retry the replay in another form")"

# The hook asks for an amend of a published commit and for a rebase, but it allows other
# local rewrites of a pushed unprotected branch; only the later forced push asks. A hook: ask
# row must not claim rewriting in general, and the local rewrites must read as textual.
REWRITE_ROW='Other local rewrites of a pushed branch'

local_rewrite_row_documented() {
  local row part
  [ "$(safety_rail_enforced_as "$REWRITE_ROW" '`text only`')" = pass ] || return 1
  row="$(safety_rails_rows | grep -F "$REWRITE_ROW" | head -n 1)"
  for part in '`git reset --soft`' '`git branch -f <b> <rev>`' '`git checkout -B <b> <rev>`' \
              '`git pull --rebase`' 'Only inside `/restack`' 'forced push'; do
    printf '%s' "$row" | grep -qF -- "$part" || return 1
  done
}

check "SAFETY: no hook: ask row claims every rewrite of a pushed commit" \
  "$(safety_rails_rows | grep -F '`hook: ask` |' | grep -qiE 'rewrit[a-z]* a commit already pushed' && echo "contract-git-flow.md records rewriting a pushed commit in general as hook: ask, but the hook asks only for an amend of a published commit and for a rebase" || echo pass)"

check "SAFETY: amending a published commit is recorded as a hook ask" \
  "$(safety_rail_enforced_as '`git commit --amend` of a commit already pushed' '`hook: ask`')"

check "SAFETY: other local rewrites of a pushed branch are recorded as a textual rail" \
  "$(local_rewrite_row_documented && echo pass || echo "contract-git-flow.md needs a '$REWRITE_ROW' row naming git reset --soft, git branch -f <b> <rev>, git checkout -B <b> <rev> and git pull --rebase, Policy only inside /restack with publication gated by the forced push, Enforcement text only")"

check "GIT-RAILS: residual risk X19 records allowed local rewrites of a pushed branch" \
  "$(git_rails_field_once '^\| X19 \| .*`git reset --soft`.*`git pull --rebase`.*forced push' && ! git_rails_section | grep -E '^\| X19 \| ' | grep -qE -- "$PIPELINE_IDENTIFIER_RE" && echo pass || echo "git-rails section must contain exactly one '| X19 | …' row on local rewrites of a pushed unprotected branch that only the later forced push gates")"

# A repository that opts in to a production scope follows another result table. The section
# holds it, names the setting and states what stays strict; the always-loaded rule points there.
production_scope_section() {
  awk '$0 == "## Production scope" { inside = 1; next } inside && /^## / { exit } inside' \
    rules/contract-git-enforcement.md 2>/dev/null
}

production_scope_documented() {
  local phrase flat
  [ "$(grep -cx '## Production scope' rules/contract-git-enforcement.md 2>/dev/null)" = 1 ] || return 1
  production_scope_section | grep -qxF '| Operation | Hook result |' || return 1
  production_scope_section | grep '^|' | tail -n +3 | grep -vqE '\| (allowed|ask|deny) \|$' && return 1
  production_scope_section | grep -qE -- "$PIPELINE_IDENTIFIER_RE" && return 1
  flat="$(production_scope_section | tr '\n' ' ' | tr -s ' ')"
  for phrase in '`git config --local orchestrail.productionBranch <pattern>`' \
                'the whole table applies unchanged' '`orchestrail.productionTarget`' \
                '| Push, merge or rebase a production branch | ask |' \
                '| Force push, delete or amend a shared branch | ask |' \
                '| `git reset --hard`, `git clean`, bulk and tag pushes | ask |' \
                'still needs `--allow-pr` and never merges'; do
    printf '%s' "$flat" | grep -qF -- "$phrase" || return 1
  done
}

check "SAFETY: the production scope documents its setting, its results and what stays strict" \
  "$(production_scope_documented && echo pass || echo 'contract-git-enforcement.md → ## Production scope must name the local setting, give each operation the result allowed, ask or deny, and keep production, shared branches, lost work and --allow-pr strict')"

check "SAFETY: the safety rails load the production scope only for a repository that sets it" \
  "$(safety_rails_has 'when `git config --local orchestrail.productionBranch` is set, its `## Production scope` overrides this table' && echo pass || echo 'contract-git-flow.md → ## Safety rails must say when to load the production scope and that its table overrides the safety rails')"

check "GIT-RAILS: residual risk X13 separates an absent registry from a registry error" \
  "$(git_rails_section | grep -E '^\| X13 \| ' | grep -qF 'an executable non-directory component' && git_rails_section | grep -E '^\| X13 \| ' | grep -qF 'a non-executable non-directory component denies with `registry-error`' && echo pass || echo "git-rails X13 row must say an executable non-directory component reads as absent and a non-executable one denies with registry-error")"

check "RESTACK: the hook asks the owner or denies, never only asks" \
  "$([ "$(restack_journal_section | tr '\n' ' ' | tr -s ' ' | grep -oF 'asks the owner, or denies a form or target it cannot resolve' | wc -l)" -ge 2 ] && ! restack_journal_section | tr '\n' ' ' | tr -s ' ' | grep -qF 'asks the owner otherwise' && echo pass || echo "restack.md → ## Recovery journal must say twice that the hook asks the owner, or denies a form or target it cannot resolve")"

check "RESTACK: a dry-run push is allowed" \
  "$(restack_journal_has 'A dry-run push (`--dry-run` or `-n`) is allowed' && echo pass || echo "restack.md → ## Recovery journal must note that a dry-run push is allowed")"

# The hook's protected set, its reset, alias, gh and fast-forward behaviour must read as the
# hook decides: git reset other than --hard is unchecked on every branch, only git aliases
# are opaque, gh aliases and gh branch or ref writes are unchecked, git pull --ff-only from
# the upstream is allowed, and a push to an unprotected base is textual.
PROTECTED_SET_PREFIX='Protected branches for the safety rails: '

safety_rail_row() {
  safety_rails_rows | grep -F -- "$1" | head -n 1
}

protected_set_defined() {
  local line part
  [ "$(grep -c "^$PROTECTED_SET_PREFIX" "$SAFETY_RAILS_RULE" 2>/dev/null)" = 1 ] || return 1
  line="$(safety_rails_section | grep "^$PROTECTED_SET_PREFIX")"
  for part in "the target remote's default branch" '`main`' '`master`' '`release/*`' \
              '`git config orchestrail.protectedBranch`'; do
    printf '%s' "$line" | grep -qF -- "$part" || return 1
  done
}

protected_rows_point_at_set() {
  local rows
  rows="$(safety_rails_rows | grep -E '\bprotected branch')"
  [ -n "$rows" ] || return 1
  ! printf '%s\n' "$rows" | grep -vqF 'protected set'
}

check "SAFETY: no hook: ask row claims resetting a protected branch" \
  "$(safety_rails_rows | grep -F '`hook: ask` |' | grep -qiF 'resetting a protected branch' && echo "contract-git-flow.md records resetting a protected branch as hook: ask, but git reset other than --hard is allowed on every branch" || echo pass)"

check "SAFETY: git reset other than --hard is recorded as unchecked on every branch" \
  "$(safety_rail_row "$REWRITE_ROW" | grep -qF '`git reset --soft`/`--mixed`/`--keep`/`--merge` on any branch, protected ones included' && echo pass || echo "contract-git-flow.md '$REWRITE_ROW' row must name git reset --soft/--mixed/--keep/--merge on any branch, protected ones included")"

check "GIT-RAILS: residual risk X19 records reset on any branch, protected ones included" \
  "$(git_rails_section | grep -E '^\| X19 \| ' | grep -qF '`--merge` on any branch, protected ones included' && ! git_rails_section | grep -qF 'Local rewrites of a pushed unprotected branch' && echo pass || echo "git-rails X19 row must name git reset --soft/--mixed/--keep/--merge on any branch, protected ones included")"

check "SAFETY: the opaque-forms row names git aliases only" \
  "$(row="$(safety_rail_row '`GIT_*` assignments')"; printf '%s' "$row" | grep -qF ', git aliases,' && ! printf '%s' "${row//git aliases/}" | grep -qiF 'alias' && echo pass || echo "contract-git-flow.md opaque-forms row must name git aliases, not aliases in general: gh aliases are not checked")"

check "SAFETY: the branch-deletion row is limited to git and points gh deletions at the capability record" \
  "$(safety_rail_row 'Branch deletion' | grep -qF '`git branch -d`' && safety_rail_row 'Branch deletion' | grep -qF 'harness capability record' && echo pass || echo "contract-git-flow.md branch-deletion row must name the git forms the hook asks about and point gh deletions at the harness capability record")"

check "GIT-RAILS: residual risk X20 records unchecked gh aliases, branch deletion and ref writes" \
  "$(git_rails_field_once '^\| X20 \| .*alias.*`gh pr close --delete-branch`.*`gh api`.*git/refs' && ! git_rails_section | grep -E '^\| X20 \| ' | grep -qE -- "$PIPELINE_IDENTIFIER_RE" && echo pass || echo "git-rails section must contain exactly one '| X20 | …' row on gh aliases, gh pr close --delete-branch and gh api writes to git refs, without pipeline identifiers")"

check "SAFETY: git-flow defines the protected branch set on one anchored line" \
  "$(protected_set_defined && echo pass || echo "contract-git-flow.md → ## Safety rails must define, on one line starting '$PROTECTED_SET_PREFIX', the target remote's default branch, main, master, release/* and the git config orchestrail.protectedBranch patterns")"

check "SAFETY: an unknown default branch of the target remote denies every rule that needs the protected set" \
  "$(safety_rails_has 'a rule that needs the protected set denies with `default-branch-unknown`' && echo pass || echo "contract-git-flow.md → ## Safety rails must say a rule that needs the protected set denies with default-branch-unknown when the target remote's default branch is unknown")"

check "SAFETY: every row that names a protected branch points at the protected set" \
  "$(protected_rows_point_at_set && echo pass || echo "every contract-git-flow.md safety-rail row naming a protected branch must point at the protected set: $(safety_rails_rows | grep -E '\bprotected branch' | grep -vF 'protected set' | cut -c1-60 | tr '\n' ';')")"

check "SAFETY: the merge-into-protected row excepts git pull --ff-only from the upstream" \
  "$(safety_rail_row '`git merge` or `git pull` into a' | grep -qF 'except `git pull --ff-only` from the configured upstream' && echo pass || echo "contract-git-flow.md merge row must except git pull --ff-only from the configured upstream, which the hook allows")"

check "SAFETY: a push to an unprotected base is recorded as a textual rail" \
  "$(row="$(safety_rail_row 'to an unprotected `<base>`')"; printf '%s' "$row" | grep -qF '**Forbidden, always**' && [ "$(safety_rail_enforced_as 'to an unprotected `<base>`' '`text only`')" = pass ] && ! safety_rail_row 'any protected branch' | grep -qF '`<base>`' && echo pass || echo "contract-git-flow.md must record a push to an unprotected <base> as Forbidden, always with text only, and keep <base> off the protected push row")"

check "RESTACK: one unusable journal file makes every journal check ask" \
  "$(restack_journal_has '64 hex digits' 'makes every replay and lease push ask' && echo pass || echo "restack.md → ## Recovery journal must say that one unusable journal file makes every replay and lease push ask")"

check "SAFETY: the force-push row notes that dry-run forced pushes are allowed" \
  "$(safety_rail_row '`git push --force`' | grep -qF 'a dry run (`--dry-run` or `-n`) of any forced push is allowed' && echo pass || echo "contract-git-flow.md force-push row must note that a dry run of any forced push is allowed")"

check "SAFETY: the protected-push row notes that a non-forced dry run is allowed" \
  "$(safety_rail_row 'any protected branch (protected set above)' | grep -qF 'a non-forced dry run (`--dry-run` or `-n`) is allowed' && echo pass || echo "contract-git-flow.md protected-push row must note that a non-forced dry run (--dry-run or -n) is allowed")"

check "USAGE: the git-rails paragraph checks Bash git and gh commands" \
  "$(flat="$(tr '\n' ' ' < docs/USAGE.md | tr -s ' ')"; printf '%s' "$flat" | grep -qF 'handler, which checks Bash git and gh commands' && ! printf '%s' "$flat" | grep -qF 'checks Bash git commands' && echo pass || echo "docs/USAGE.md must say the git-rails handler checks Bash git and gh commands")"

check "SAFETY: the Enforcement intro says a hook ask denies where no person can be prompted" \
  "$(safety_rails_has 'or denies it with `owner-approval-unavailable` where no person can be prompted' && echo pass || echo "contract-git-flow.md → ## Safety rails intro must say hook: ask denies with owner-approval-unavailable where no person can be prompted")"

test_nested_validator_source_guard() {
  local test_file
  python3 -B "$REPO_ROOT/tests/fixtures/validator-runtime/source_guard.py" --root "$REPO_ROOT" >/dev/null || return 1
  for test_file in tests/validator-runtime-guard.py tests/validator-runtime-guard-regressions.py tests/validator-runtime-guard-production.py tests/validator-runtime-guard-dynamic.py tests/validator-runtime-external-source-guard.py; do
    python3 -B "$REPO_ROOT/$test_file" || return 1
  done
}
check "test_nested_validator_source_guard" \
  "$(test_nested_validator_source_guard && echo pass || echo 'nested validator source inspection must pass')"

test_validator_runtime_warning() {
  local test_file
  for test_file in tests/validator-runtime-warning.py tests/validator-runtime-warning-isolation.py tests/validator-runtime-warning-guard.py tests/validator-runtime-warning-operators.py tests/validator-runtime-warning-strict.py tests/validator-runtime-warning-fingerprint.py; do
    python3 "$REPO_ROOT/$test_file" || return 1
  done
}
check "test_validator_runtime_warning" \
  "$(test_validator_runtime_warning && echo pass || echo 'warning fixture contracts must pass')"


test_validator_runtime_characterization() {
  local output
  output="$(python3 "$REPO_ROOT/tests/validator-runtime-characterization.py" 2>&1)" || {
    printf '%s\n' "$output"
    return 1
  }
}
check "test_validator_runtime_characterization" \
  "$(test_validator_runtime_characterization && echo pass || echo 'validator runtime characterization must pass')"

test_validator_runtime_oracle() {
  local output
  output="$(python3 "$REPO_ROOT/tests/validator-runtime-oracle.py" 2>&1)" || {
    printf '%s\n' "$output"
    return 1
  }
}
check "test_validator_runtime_oracle" \
  "$(test_validator_runtime_oracle && echo pass || echo 'validator runtime oracle must pass')"

echo ""
echo "=== Contract Validation ==="
echo "  Passed: $PASS"
echo "  Failed: $FAIL"
echo "  Skipped: $SKIP"
echo ""

if [ $FAIL -gt 0 ]; then
  echo "Fix failures before running scripts/sync.sh"
  exit 1
else
  echo "All required contracts valid."
  exit 0
fi
