#!/usr/bin/env bash
# Validate and deploy declared harnesses; --stage exports into an isolated directory.
set -euo pipefail

SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
# Preflight, staging and deployment share one physical temporary directory.
TMPDIR="$("$BASH" "$SCRIPT_DIR/physical-tmpdir.sh")" || exit 1
export TMPDIR
ROOT="${ORCHESTRAIL_HOME:-$SCRIPT_DIR/..}"
STAGE_ROOT=""
FORCE=false
ADOPT=false
REUSE_VALIDATION=false
while [ $# -gt 0 ]; do
  case "$1" in
    --from)
      ROOT="${2:-}"
      [ -n "$ROOT" ] || { echo "ERROR: --from needs a directory"; exit 1; }
      shift 2 ;;
    --from=*)
      ROOT="${1#--from=}"; shift ;;
    --stage|--stage=*)
      [ -z "$STAGE_ROOT" ] || { echo "ERROR: duplicate --stage" >&2; exit 1; }
      if [ "$1" = --stage ]; then
        STAGE_ROOT="${2:-}"
        [ -n "$STAGE_ROOT" ] || { echo "ERROR: --stage needs a directory" >&2; exit 1; }
        shift 2
      else
        STAGE_ROOT="${1#--stage=}"
        [ -n "$STAGE_ROOT" ] || { echo "ERROR: --stage needs a directory" >&2; exit 1; }
        shift
      fi ;;
    --adopt) ADOPT=true; shift ;;
    --force)
      FORCE=true; shift ;;
    --reuse-validation)
      REUSE_VALIDATION=true; shift ;;
    -h|--help)
      echo "Usage: scripts/sync.sh [--from <source-tree>] [--force] [--adopt] [--reuse-validation] [--stage <output-directory>]"
      echo "  --from <dir>  deploy from <dir> instead of the repository root (or ORCHESTRAIL_HOME)"
      echo "  --reuse-validation  skip the contract validator when it passed for the same inputs within 24 hours"
      exit 0 ;;
    *) echo "ERROR: unknown argument: $1" >&2; exit 1 ;;
  esac
done

SELECTED_ROOT="$ROOT"
ROOT="$(cd -- "$SELECTED_ROOT" 2>/dev/null && pwd -P)" || {
  echo "ERROR: source directory not found: $SELECTED_ROOT" >&2
  exit 1
}

for d in workflows rules principles templates scripts harness; do
  [ -d "$ROOT/$d" ] || { echo "ERROR: $ROOT is not an Orchestrail checkout (missing $d/)"; exit 1; }
done

require_python() {
  if ! python3 -I -c 'import sys; sys.exit(sys.version_info < (3, 11))' >/dev/null 2>&1; then
    echo "ERROR: Python 3.11 or newer is required for deployment" >&2
    exit 1
  fi
}

ENGINE="$ROOT/scripts/deploy-skills.py"
require_python
if [ "$ADOPT" = true ] && [ -n "$STAGE_ROOT" ]; then
  echo "ERROR: --adopt cannot be used with --stage" >&2; exit 1
fi
if [ -n "$STAGE_ROOT" ]; then
  STAGE_ROOT="$(python3 -I "$ENGINE" stage-target --from "$ROOT" --stage "$STAGE_ROOT")" || exit 1
fi

if [ -z "$STAGE_ROOT" ] && [ "$FORCE" = false ]; then
  # Defer before the long checks; the deploy step repeats this under its lock.
  early_status=0
  python3 -I "$ENGINE" check-consumers --from "$ROOT" || early_status=$?
  [ "$early_status" -ne 3 ] || { echo "install: active-task: -: deployment deferred" >&2; exit 1; }
fi

echo "=== Contract validation ==="
RECORD="$ROOT/scripts/validation-record.py"
save_fingerprint=""
fingerprint="$(python3 -I "$RECORD" fingerprint --from "$ROOT" 2>/dev/null)" || fingerprint=""
if [ "$REUSE_VALIDATION" = true ] && [ -n "$fingerprint" ] && \
    passed="$(python3 -I "$RECORD" check --fingerprint "$fingerprint" 2>/dev/null)"; then
  echo "Reusing the validation passed $passed for the same source and tools."
else
  bash "$ROOT/scripts/validate-contracts.sh" || {
    if [ -z "$STAGE_ROOT" ]; then
      withdrawal=0
      python3 -EBs "$ROOT/scripts/delivery-session.py" --deployment-gate -- python3 -I "$RECORD" drop || withdrawal=$?
      [ "$withdrawal" -ne 4 ] || exit 4
    fi
    echo "ERROR: Contract validation failed. Fix errors before syncing."
    exit 1
  }
  if [ -z "$STAGE_ROOT" ] && [ -n "$fingerprint" ]; then
    save_fingerprint="$fingerprint"
  fi
fi
for acceptance in check-phase-finalize.py check-finalization-safety.py check-finalization-workflow.py; do
  [ -f "$ROOT/scripts/$acceptance" ] || { echo "ERROR: required acceptance check missing: $acceptance" >&2; exit 1; }
  python3 "$ROOT/scripts/$acceptance" || { echo "ERROR: acceptance check failed: $acceptance" >&2; exit 1; }
done

python3 -I "$ROOT/scripts/gen-docs.py" --check --root "$ROOT" || {
  generation_status=$?
  if [ "$generation_status" -eq 1 ]; then
    echo "ERROR: generated files are not current. Run: python3 scripts/gen-docs.py --write" >&2
  else
    echo "ERROR: generated-file check failed (exit $generation_status); see the diagnostics above" >&2
  fi
  exit 1
}

bash "$ROOT/scripts/measure-context.sh" check --root "$ROOT" || {
  context_status=$?
  echo "ERROR: context tiering check failed (exit $context_status); see the diagnostics above" >&2
  exit 1
}

python3 -I "$ENGINE" check-source --from "$ROOT" || exit 1
runner=("$BASH" -s -- "$ROOT" "$STAGE_ROOT" "$FORCE" "$save_fingerprint" "$ADOPT")
if [ -z "$STAGE_ROOT" ]; then
  runner=(python3 -EBs "$ROOT/scripts/delivery-session.py" --deployment-gate -- "${runner[@]}")
fi
exec "${runner[@]}" <<'DEPLOY'
set -euo pipefail
ROOT="$1"
STAGE_ROOT="$2"
FORCE="$3"
save_fingerprint="$4"
ADOPT="$5"
shift 5
if [ -n "$save_fingerprint" ]; then
  python3 -I "$ROOT/scripts/validation-record.py" save --from "$ROOT" --fingerprint "$save_fingerprint" || true
fi
ENGINE="$ROOT/scripts/deploy-skills.py"
if [ -n "$STAGE_ROOT" ]; then
  python3 -I "$ENGINE" stage-target --from "$ROOT" --stage "$STAGE_ROOT" >/dev/null || exit 1
  python3 -I "$ROOT/scripts/install.py" stage-export --source "$ROOT" --stage "$STAGE_ROOT" || exit 1
  export HOME="$STAGE_ROOT"
else
  REPORTER="$ROOT/scripts/report-legacy-artifacts.sh"
  bash "$REPORTER" global || exit 1
  python3 -I "$ENGINE" list-projects | while IFS= read -r -d '' project; do
    bash "$REPORTER" project "$project" || exit 1
  done || exit 1
  for declaration in "$ROOT"/harness/*/deploy.env; do
    [ -f "$declaration" ] || continue
    directory="${declaration%/*}"
    set -- "$@" --harness "${directory##*/}"
  done
  if [ "$FORCE" = true ]; then set -- "$@" --force; fi
  if [ "$ADOPT" = true ]; then set -- "$@" --adopt; fi
  bash "$ROOT/scripts/install.sh" --from "$ROOT" "$@" || {
    status=$?
    echo "ERROR: installation stopped (exit $status); see the diagnostics above" >&2
    exit "$status"
  }
  set --
  if [ "$FORCE" = true ]; then set -- --force; fi
  python3 -I "$ENGINE" project-pass --from "$ROOT" "$@" || exit 1
fi

if [ -n "$STAGE_ROOT" ]; then
  echo "=== Staged harness outputs in $STAGE_ROOT ==="
else
  if ! catalog_report="$(python3 -IB "$ROOT/scripts/model-catalog.py" --initialize)"; then
    printf 'Warning: offline catalog initialization unavailable. %s\n' "$catalog_report" >&2
  fi
  echo "=== Sync complete ==="
fi
python3 -I "$ENGINE" targets --from "$ROOT" || exit 1
DEPLOY
