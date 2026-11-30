#!/bin/bash
# Run a selected golden case through the evaluator in the source checkout.
# Usage: tests/run-golden.sh <case> <workflow> [options]
# Exit 2 for missing case or workflow, 4 without --manifest, otherwise use the evaluator's exit code.
set -uo pipefail

if (( $# < 2 )); then
    printf '%s\n' 'Usage: tests/run-golden.sh <case> <workflow> --manifest FILE [options]' >&2
    exit 2
fi
case_name=$1
workflow=$2
shift 2

for option in "$@"; do
    case "$option" in
        --manifest|--manifest=*)
            wrapper_path=${BASH_SOURCE[0]}
            [[ $wrapper_path == */* ]] || wrapper_path=./$wrapper_path
            CDPATH= cd -P -- "${wrapper_path%/*}/.." || exit 2
            exec python3 -I scripts/golden-eval.py run --case "$case_name" --workflow "$workflow" "$@"
            ;;
        --) break ;;
    esac
done

printf '%s\n' 'Run requires --manifest.' >&2
exit 4
