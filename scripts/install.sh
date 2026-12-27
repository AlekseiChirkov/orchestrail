#!/usr/bin/env bash
# Preview, install or remove managed harness files. Never prompt or install dependencies.
# Usage: bash scripts/install.sh [--from DIR] [--harness NAME]... [--adopt] [--dry-run] [--force] [--uninstall]
# Exit 0 success, 1 conflict, 2 invalid request, 3 unavailable, 4 incomplete.
set -uo pipefail
usage_error() { echo "install: usage: -: $1" >&2; exit 2; }
root="${ORCHESTRAIL_HOME:-$(dirname -- "${BASH_SOURCE[0]}")/..}"
operation=install
selected=false
install_only=false
args=()
while [ "$#" -gt 0 ]; do
  case "$1" in
    -h|--help)
      echo 'Usage: scripts/install.sh [--from DIR] [--dry-run] [--force] [--uninstall | [--adopt] [--harness NAME]...]'
      exit 0 ;;
    --from)
      [ "$selected" = false ] && [ -n "${2:-}" ] || usage_error 'expected one --from DIR'
      root="$2"; selected=true; shift 2 ;;
    --uninstall) operation=uninstall; shift ;;
    --harness)
      [ -n "${2:-}" ] || usage_error 'missing harness'
      install_only=true; args+=("$1" "$2"); shift 2 ;;
    --adopt) install_only=true; args+=("$1"); shift ;;
    --dry-run|--force) args+=("$1"); shift ;;
    *) usage_error "unknown argument $1" ;;
  esac
done
[ "$operation" = install ] || [ "$install_only" = false ] || usage_error 'invalid uninstall arguments'
root="$(cd -- "$root" 2>/dev/null && pwd -P)" || usage_error 'missing source directory'
if ! python3 -I -c 'import sys; sys.exit(sys.version_info < (3,11))' >/dev/null 2>&1; then
  echo 'install: runtime-unavailable: -: Python 3.11 or newer required' >&2
  exit 3
fi
[ -r "$root/scripts/install.py" ] || { echo "install: source-invalid: $root/scripts/install.py: missing engine" >&2; exit 2; }
exec python3 -I "$root/scripts/install.py" "$operation" --source "$root" ${args[@]+"${args[@]}"}
