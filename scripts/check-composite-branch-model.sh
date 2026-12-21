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

report=${workflow#*'## Step 8 —'}
branches=$(<rules/contract-git-branches.md)
check recovery_failed_check contains "$workflow" 'A failing post-merge check keeps the merge commit, sets the attempt `check-failed`, writes the failing command and child to the composite `blocker:` and stops the run.'
check recovery_retry contains "$workflow" 'On resume with `blocker: none`, rerun the post-merge commands on the composite tip; when every command exits 0, record `checks-passed` with the checked tip and tree before recording acceptance; otherwise stop again.'
check recovery_acceptance contains "$workflow" 'Record `merge_commit:` and `merge_base:` in the child block and the merge in the composite block'"'"'s `commits:`, and only then set the journal stage `accepted`.'
check recovery_prewrite contains "$workflow" 'Write the journal stage that precedes a git operation before running that operation.'
check recovery_tip contains "$workflow" 'After each commit on a child branch, record its SHA as the attempt `tip` in the journal before the next Git mutation.'
check recovery_pending contains "$workflow" 'Add a record commit'"'"'s SHA to `pending_commits` in the journal before the next Git mutation.'
check recovery_abort contains "$workflow" 'After a merge conflict, run `git merge --abort`, keep the child branch and stop the run.'
check recovery_promotion contains "$workflow" 'A leaf promoted to a composite keeps its `branch:`, `base_branch:`, `base_commit:` and `commits:` as the composite block'"'"'s fields, and its children start from its current tip.'
check recovery_initial contains "$workflow" 'Write the composite to the journal before its first child starts.'
check recovery_retirement contains "$report" 'Delete the composite journal after the Step 8 report when Execution is complete and every attempt is `cleaned`, after a record write that empties every `pending_commits` list.'
check recovery_restart contains "$workflow" 'Restart a `failed` or `blocked` attempt only after the owner has set `blocker:` to `none`.'
check recovery_conflict_retry contains "$workflow" 'When the owner has cleared `blocker:` after a merge conflict, set the attempt `dispatched`, run atomic validation again on the current child tip, then merge again.'
check recovery_missing contains "$workflow" 'Without a journal and with no composite started, or after Execution is complete, continue and delete no branch.'
check integration_start_composite contains "$workflow" 'git switch -c <composite-branch> <previous reviewed tip sha>'
check integration_start_child contains "$workflow" 'git switch -c <child-branch> <composite tip sha>'
check integration_resume_child contains "$workflow" 'git switch <child-branch>'
check integration_stage_records contains "$workflow" 'git add <explicit .ai paths>'
check integration_commit_records contains "$workflow" 'git commit -m "chore: update task records"'
check integration_resume_composite contains "$workflow" 'git switch <composite-branch>'
check integration_merge contains "$workflow" 'git merge --no-ff -m "Merge branch '"'"'<child-branch>'"'"' into <composite-branch>" <child-branch>'
check integration_abort contains "$workflow" 'git merge --abort'
check integration_delete contains "$workflow" 'git update-ref -d refs/heads/<child-branch> <attempt tip sha>'
check resume_review contains "$workflow" '| `needs-work` | Atomic validation, fresh agents, on the current child tip (owner fixes, if any, are commits on the child branch) |'
check resume_tests contains "$workflow" '| `tests-failed` | `/atomic-execution-tests` |'
check resume_blocked contains "$workflow" '| `uncommitted-work`, `blocker` | The first workflow after the last root checkpoint commit (`/atomic-execution-tests` when there is none) |'
check missing_journal contains "$workflow" '**stop**: "Composite journal missing for <task>; inspect the composite branches before resuming."'
check empty_child contains "$workflow" 'blocker: no-child-commit: <child id>'
check conflict_detail contains "$workflow" 'blocker: conflict: <child id>: <first conflicting path>'
check worker_detail contains "$workflow" 'blocker: <blocked_reason>: <one-line detail>'
check journal_path contains "$workflow" orchestrail-composite
check atomic_write contains "$workflow" '<journal>.tmp'
check manual_diff contains "$workflow" '--binary --full-index --no-renames --no-ext-diff --no-textconv --no-color'
check manual_owner contains "$workflow" --owner-recovery
check manual_commands contains "$workflow" post-merge-commands
check manual_untracked contains "$workflow" untracked_at_dispatch
check manual_check contains "$workflow" checked_tree
check manual_paths contains "$workflow" diff_sha256
check temporary_branch contains "$branches" '<composite-branch>--<child-slug>'

check manual_fallback contains "$workflow" 'composite_run.py'
check stage_vocabulary contains "$workflow" '`branched` | `dispatched` | `validated` | `merge-intent` | `merged` | `checks-passed` | `accepted` | `cleaned` | `check-failed` | `conflict` | `failed` | `blocked`'
for action in redo-composite-branch redo-branch record-tip inspect-worker redo-merge-precheck \
    record-merged stop-merge-in-progress run-post-merge-checks record-failure record-accepted \
    cleanup-pending record-cleaned record-composite-tip stop-mismatch none; do
    check "root action $action" contains "$workflow" "| \`$action\` | "
done
exit "$((failures > 0))"
