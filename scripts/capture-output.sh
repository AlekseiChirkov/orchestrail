#!/usr/bin/env bash
# Run one check once through the standard-library engine: store both output streams
# byte-exact with an integrity manifest under <git-common-dir>/orchestrail-output/ and
# print a bounded preview that reports the command outcome and the capture status apart;
# read back exact stored bytes and verify an output reference.
# Usage: bash scripts/capture-output.sh run [--limit-bytes N] [--purpose PURPOSE]
#                                           [--parser auto|none|PARSER] [--timeout-seconds S]
#                                           -- PROGRAM [ARGUMENT...]
#        bash scripts/capture-output.sh read --artifact ID --stream stdout|stderr
#                                            (--full | --offset B --length N)
#                                            [--manifest-sha256 HEX] [--work DIR]
#        bash scripts/capture-output.sh verify --reference "OUTPUT LINE" [--work DIR]
#        bash scripts/capture-output.sh limits
# Exit (run): 0 for a complete capture of a zero exit; the child's status n > 0;
#   128 + n for a child ended by signal n or interrupted by forwarded signal n; 124 for
#   a timeout; 127 or 126 when the program cannot start; 125 for a refusal before launch
#   (empty stdout, one started=no line on stderr) or an incomplete capture of a zero exit.
# Exit (read, verify, limits): 0 success; 1 missing, corrupt or changed artifact, or a
#   reference mismatch; 2 usage, invalid range, malformed reference or no repository;
#   3 I/O error or runtime unavailable. read and verify never run the original command.
# ORCHESTRAIL_OUTPUT_CAPTURE set to anything other than empty or "on" refuses run;
# read, verify and limits work unchanged.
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
