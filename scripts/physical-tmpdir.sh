#!/usr/bin/env bash
# Print the physical temporary directory for the entry points to export as TMPDIR.
# Usage: bash scripts/physical-tmpdir.sh
# Input: TMPDIR; unset or empty means /tmp.
# Output: the directory with every symbolic link resolved and no trailing or doubled
# slash, on stdout.
# Exit: 0 printed; 1 the directory does not exist, cannot be resolved or is not a
# writable directory, with "ERROR: TMPDIR is not a usable directory: <value>" on stderr.
# Callers map exit 1 to their own documented code. Nothing is created or written.
set -u

value="${TMPDIR:-/tmp}"
refuse() {
  printf 'ERROR: TMPDIR is not a usable directory: %s\n' "$value" >&2
  exit 1
}

# CDPATH could select another directory for a relative value and print it.
physical="$(unset CDPATH; cd -P -- "$value" 2>/dev/null && pwd -P)" || refuse
case "$physical" in
  /*) ;;
  *) refuse ;;
esac
# A physical working directory is canonical except for a leading "//" kept by POSIX.
while [ "${physical#//}" != "$physical" ]; do
  physical="${physical#/}"
done
[ -d "$physical" ] && [ -w "$physical" ] && [ -x "$physical" ] || refuse
printf '%s\n' "$physical"
