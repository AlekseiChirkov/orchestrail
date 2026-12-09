#!/bin/bash
# Run the repository's test set defined in scripts/test-set.json.
# Usage: run-tests.sh [--list] [-h|--help]
# Exit: 0 passed, 2 usage or definition error, 3 unavailable Python or another
# environment precondition; the engine documents every other code.
set -uo pipefail

script_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)" || exit 3
# Every test runs under one physical temporary directory; an unusable one is a precondition.
TMPDIR="$("$BASH" "$script_dir/physical-tmpdir.sh")" || exit 3
export TMPDIR
if ! command -v python3 >/dev/null 2>&1 || ! python3 -I -c 'import sys; sys.exit(sys.version_info < (3, 11))' >/dev/null 2>&1; then
    printf '%s\n' 'ERROR: Python 3.11 or newer is required.' >&2
    exit 3
fi
exec python3 -I "$script_dir/run-tests.py" "$@"
