#!/bin/bash
# Measure and check instruction sources without changing them.
# Usage: measure-context.sh check|measure|compare [options]
# Exit: 0 passed, 1 findings, 2 invalid input, 3 I/O or unavailable Python.
set -uo pipefail

script_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)" || exit 3
if ! command -v python3 >/dev/null 2>&1 || ! python3 -I -c 'import sys; sys.exit(sys.version_info < (3, 11))' >/dev/null 2>&1; then
    printf '%s\n' 'ERROR: Python 3.11 or newer is required.' >&2
    exit 3
fi
exec python3 -I "$script_dir/measure-context.py" "$@"
