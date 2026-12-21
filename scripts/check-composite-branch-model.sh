#!/usr/bin/env bash
# Run with bash scripts/check-composite-branch-model.sh. Exit 1 on contract drift.
set -uo pipefail
cd "$(dirname "$0")/.." || exit 1
failures=0
check() {
    local name=$1
    shift
    if "$@"; then
        echo "PASS $name"
    else
        echo "FAIL $name"
        failures=$((failures + 1))
    fi
}
contains() {
    [[ $1 == *"$2"* ]]
}

layout=$(<rules/contract-state-layout.md)
workflow=$(<workflows/spec-run.md)
progress=$(<rules/contract-state-progress.md)
protected=$(<rules/contract-state-files.md)
protected=${protected#*'## Protected Sections Contract'}
protected=${protected%%$'\n## '*}
before_loop=${workflow%%'## Step 4 —'*}
check anchored_model contains $'\n'"$layout"$'\n' $'\nbranch_model: per-leaf | per-composite\n'
check legacy_default contains "$layout" 'A missing `branch_model:` reads as `per-leaf` when any block records `branch:`'
check immutable_model contains "$before_loop" 'Never change an existing `branch_model:` value.'
check invalid_membership_stop contains "$before_loop" '**stop**: "Composite <id> has no runnable children. Re-run /discovery-decompose."'
for field in validated_tip: restack_delivery: merge_commit: merge_base: 'tdd: command'; do
    check "progress $field" contains "$progress" "$field"
    check "protected $field" contains "$protected" "$field"
done
check protected_model contains "$protected" 'branch_model:'
exit "$((failures > 0))"
