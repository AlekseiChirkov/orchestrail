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

publication=$(<rules/contract-git-publication.md)
publication=${publication#*'## Pull requests'}
publication=${publication%%$'\n## '*}
commits=$(<rules/contract-git-commits.md)
commits=${commits#*'## Commits'}
commits=${commits%%$'\n## '*}
close=$(<workflows/atomic-validation-close.md)
validation=$(<workflows/composite-validation.md)
tests=$(<workflows/atomic-execution-tests.md)
check publication_only_composite_branches_and_top contains "$publication" 'Only composite branches and top-level leaf branches are pushed; child branches are never pushed.'
check publication_a_composite_gets_one_draft contains "$publication" 'A composite gets one draft pull request whose base is the previous top-level stack branch.'
check workflow_reuse_the_pull_request_recorded contains "$workflow" 'Reuse the pull request recorded in the composite block'"'"'s `pr:`.'
check close_in_a_per_composite_task contains "$close" 'In a `per-composite` task, return `composite-ready: <composite id>` instead of invoking `/composite-validation`.'
check workflow_on_composite_ready_dispatch_one contains "$workflow" 'On `composite-ready`, dispatch one fresh validation agent on the composite branch to run `/composite-validation` once for the composite tip.'
check validation_git_diff_name_only_composite contains "$validation" 'git diff --name-only <composite base_commit>..<composite tip> -- .'
check workflow_on_a_child_branch_commit contains "$workflow" 'On a child branch, commit `test:` before the implementation commit for `red` and `pinned`, make one implementation commit for `n-a`, and keep the `pre-TDD task, TDD step skipped` note for a legacy in-progress block.'
check workflow_composite_validation_runs_once_per contains "$workflow" 'Composite validation runs once per composite tip.'
check workflow_a_composite_reaches_reviewed_only contains "$workflow" 'A composite reaches `reviewed` only when every child'"'"'s latest attempt is `accepted` or `cleaned` and composite validation passed on its tip.'
check commits_commit_pending_tracked_task_records contains "$commits" 'Commit pending tracked task records as `chore: update task records` on the child branch before switching to its composite branch, and write no tracked task record until the merge commit exists.'
check commits_after_acceptance contains "$commits" 'Commit them on the composite branch after recording an accepted integration and before cutting the next child branch or dispatching composite validation.'
check commits_after_review contains "$commits" 'Commit them on the composite branch after applying the composite validation deltas.'
check commits_the_switch_that_cuts_the contains "$commits" 'The switch that cuts the next stack branch makes no record commit.'
check workflow_commit_pending_tracked_task_records contains "$workflow" 'Commit pending tracked task records as `chore: update task records` on the child branch before switching to its composite branch, and write no tracked task record until the merge commit exists.'
check workflow_after_acceptance contains "$workflow" 'Commit them on the composite branch after recording an accepted integration and before cutting the next child branch or dispatching composite validation.'
check workflow_after_review contains "$workflow" 'Commit them on the composite branch after applying the composite validation deltas.'
check workflow_the_switch_that_cuts_the contains "$workflow" 'The switch that cuts the next stack branch makes no record commit.'
check tests_report_the_exact_command_that contains "$tests" 'Report the exact command that observed the `red` or `pinned` result.'
check workflow_run_a_composite_s_children contains "$workflow" 'Run a composite'"'"'s children one at a time in the stack order.'
check workflow_stop_the_run_when_a contains "$workflow" 'Stop the run when a child'"'"'s atomic validation returns NEEDS WORK, its `/atomic-execution-tests` reports `atomic-tests: failed`, or the child is blocked.'
check workflow_the_next_stack_branch_starts contains "$workflow" 'The next stack branch starts from the composite tip that is pushed.'
check workflow_only_when_the_repair_policy contains "$workflow" 'Only when the repair policy is active, run the repair loop on a child'"'"'s NEEDS WORK; never repair a `merged`, `accepted` or `cleaned` attempt; an accepted repair sets the attempt `validated`.'
check workflow_without_the_repair_policy_needs contains "$workflow" 'Without the repair policy, NEEDS WORK stops the run.'
check workflow_a_fix_sibling_runs_as contains "$workflow" 'A fix sibling runs as the next child; composite validation then runs again on the new composite tip.'
check command_record contains "$workflow" 'tdd: command — <command>'
check integration_evidence contains "$workflow" 'composite_review.py'
packet_contract() {
    local paragraph
    paragraph=$(awk -v RS='' '/When `packet` exits non-zero, dispatch without a packet\./ {print; exit}' workflows/spec-run.md)
    [[ $paragraph == *'--role implementer'* && $paragraph == *'--role validator'* &&
       $paragraph == *'--base-commit'* && $paragraph == *'available'* ]]
}
check packet_roles packet_contract

publication_example() {
    python3 -IB - <<'PYCODE'
from pathlib import Path
import re

text = Path('rules/contract-git-publication.md').read_text().split('## Pull requests', 1)[1].split('\n## ', 1)[0]
for body in re.findall(r'^```[^\n]*\n(.*?)^```', text, re.M | re.S):
    sections = re.split(r'^#{2,4} ', body, flags=re.M)[1:]
    if (len(sections) >= 2 and body.count('Stack position') == 1 and not re.search(r'T-\d', body)
            and all(re.search(r'\b(unit|integration|contract|smoke)\b', part)
                    and re.search(r'test:\s+[a-f0-9]{7,40}\b', part) for part in sections)):
        break
else:
    raise SystemExit('missing composite PR example')
PYCODE
}
check composite_pr_example publication_example
preserve_task_validation() {
    python3 -IB - <<'PYCODE'
import hashlib
from pathlib import Path
data = Path('workflows/spec-run.md').read_bytes()
section = data[data.index(b'## Step 5 '):data.index(b'## Step 6 ')]
raise SystemExit(hashlib.sha256(section).hexdigest() !=
                 '4dc8914fb302d6cc82b210164b2eb2735b054544133566fdf773238331ed2f98')
PYCODE
}
check unchanged_task_validation preserve_task_validation
restack=$(<workflows/restack.md)
check permanent_replay contains "$restack" 'In a `per-composite` task, skip child blocks; collect only composite blocks and top-level leaf blocks with `branch:`.'
check historical_child_notes contains "$restack" 'restack <date>: merge history linearized; child commit and merge hashes superseded'
check replay_report contains "$restack" "Report that the composite's merge commits were linearized."
for setting in rebase.rebaseMerges rebase.forkPoint; do
    check "$setting" contains "$restack" "$setting"
done
for gate in replay-verification-required replay-publication-not-authorized ready-pr-base-change publication_stage push-intent integration_binding; do
    check "$gate" contains "$restack" "$gate"
done
check separate_replay_receipt contains "$workflow" 'replay_verification'
check local_review contains "$workflow" 'replay-publication-not-authorized'
check historical_review contains "$(<workflows/composite-validation.md)" 'restack_delivery:'
pending_review() {
    local replay=${restack#*'## Step 2 — Replay'}
    replay=${replay%%'## Step 3 — Publish'*}
    [[ $replay == *'pending_replay_binding'* && $replay == *'before applying any tracked state delta'* &&
       $replay != *'the journal, apply completed-branch state deltas'* &&
       $replay != *'then apply them to'* && $replay != *'Apply final state deltas'* ]]
}
check review_before_tracked_deltas pending_review
exit "$((failures > 0))"
