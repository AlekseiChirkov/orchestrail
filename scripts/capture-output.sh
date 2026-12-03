#!/usr/bin/env bash
# Run one check once through the standard-library engine: store both output streams
# byte-exact with an integrity manifest under <git-common-dir>/orchestrail-output/ and
# print a bounded preview that reports the command outcome and the capture status apart.
# Usage: bash scripts/capture-output.sh run [--limit-bytes N] [--purpose PURPOSE]
#                                           [--parser auto|none] -- PROGRAM [ARGUMENT...]
#        bash scripts/capture-output.sh limits
# Exit (run): 0 for a complete capture of a zero exit; the child's status n > 0;
#   128 + n for a child ended by signal n; 127 or 126 when the program cannot start;
#   125 for a refusal before launch (empty stdout, one started=no line on stderr) or an
#   incomplete capture of a zero exit. Exit (limits): 0, 2 usage, 3 runtime unavailable.
# ORCHESTRAIL_OUTPUT_CAPTURE set to anything other than empty or "on" refuses run.
set -uo pipefail

if ! command -v python3 >/dev/null 2>&1 ||
   ! python3 -I -c 'import sys; sys.exit(0 if sys.version_info >= (3, 11) else 1)' >/dev/null 2>&1; then
  if [ "${1-}" = run ]; then
    printf '%s\n' 'capture-output: python-unavailable: started=no: Python 3.11 or newer is required' >&2
    exit 125
  fi
  printf '%s\n' 'capture-output: python-unavailable: Python 3.11 or newer is required' >&2
  exit 3
fi

script_dir="$(CDPATH= cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)"
exec python3 -I "$script_dir/capture-output.py" "$@"
