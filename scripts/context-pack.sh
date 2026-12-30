#!/usr/bin/env bash
# Build or verify deterministic context packs through the standard-library engine.
# Usage: bash scripts/context-pack.sh check|build|packet|verify|basis|boundary|reads [arguments].
# Exit: 0 success, 1 non-fresh/refused, 2 input, 3 I/O/runtime, 4 disabled.
set -uo pipefail

if ! command -v python3 >/dev/null 2>&1 ||
   ! python3 -I -c 'import sys; sys.exit(0 if sys.version_info >= (3, 11) else 1)' >/dev/null 2>&1; then
  printf '%s\n' 'context-pack: Python 3.11 or newer is required' >&2
  exit 3
fi

script_dir="$(CDPATH= cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)"
exec python3 -I "$script_dir/context-pack.py" "$@"
