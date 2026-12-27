#!/usr/bin/env bash
# Offline release evidence from a committed tree. Run at the repository root.
# Usage: bash scripts/release-check.sh [--denylist FILE]
# Exit 0 all automated checks pass, 1 incomplete, 2 usage, 3 missing runtime.
set -uo pipefail
if [[ $# != 0 && ( $# != 2 || $1 != --denylist || -z ${2:-} || ${2:-} == --* ) ]]; then
    echo 'Usage: bash scripts/release-check.sh [--denylist FILE]' >&2
    exit 2
fi
command -v git >/dev/null && python3 -IB -c 'import sys; sys.exit(sys.version_info < (3, 11))' || exit 3
exec python3 -IB "${BASH_SOURCE[0]%/*}/release_check.py" "$@"
