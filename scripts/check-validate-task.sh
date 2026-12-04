#!/usr/bin/env bash
# Focused task artifact regression checks, outside the frozen validator inventory.
set -euo pipefail

SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
fixture="$(mktemp -d)"
trap 'rm -rf -- "$fixture"' EXIT

write_task() {
  local flow="$1" execution="$2"
  printf 'spec_path: report.md\n'
  if [ -n "$flow" ]; then printf 'flow: %s\n' "$flow"; fi
  printf '\n## Phases\n- discovery: complete\n- execution: %s\n- validation: not-started\n' "$execution"
}

write_quick_contract() {
  cat <<'EOF'

## Contract (quick)

### Off-limits
- Preserve service source.

### Invariants
- Preserve the report format.

### Acceptance Criteria
- Record the boundary behavior.
EOF
}

write_quick_tdd() {
  cat <<'EOF'

## TDD (quick)

level: smoke
tests: Replay the report boundary.
red-observed: yes — the replay reproduced the unexpected report.
green-observed: yes — the replay produced the expected report.
EOF
}

expect_result() {
  local label="$1" expected="$2" status=0 output
  shift 2
  output="$(bash "$SCRIPT_DIR/validate-task.sh" "$fixture" --phase execution)" || status=$?
  if [ "$status" -ne "$expected" ]; then
    printf '[FAIL] %s: expected exit %s, got %s\n%s\n' "$label" "$expected" "$status" "$output" >&2
    return 1
  fi
  local diagnostic
  for diagnostic in "$@"; do
    if ! grep -Fq -- "$diagnostic" <<< "$output"; then
      printf '[FAIL] %s: expected diagnostic %s\n%s\n' "$label" "$diagnostic" "$output" >&2
      return 1
    fi
  done
  printf '[PASS] %s\n' "$label"
}

for execution in in-progress complete; do
  { write_task quick "$execution"; write_quick_contract; write_quick_tdd; } > "$fixture/state.md"
  expect_result "quick execution $execution with inline evidence" 0
done

{ write_task quick in-progress; write_quick_contract; } > "$fixture/state.md"
expect_result 'quick execution can start before recording test evidence' 0

{ write_task quick in-progress; write_quick_contract | sed '/^### Invariants$/d'; } > "$fixture/state.md"
expect_result 'quick contract requires invariants' 1 'missing ### Invariants from ## Contract (quick)'

{
  write_task quick complete
  write_quick_contract | sed '/^### Invariants$/d'
  printf '\n## Unrelated\n### Invariants\n- An unrelated note.\n'
  write_quick_tdd
} > "$fixture/state.md"
expect_result 'a heading elsewhere cannot complete the quick contract' 1 'missing ### Invariants from ## Contract (quick)'

{ write_task quick complete; write_quick_contract; } > "$fixture/state.md"
expect_result 'completed quick execution requires inline test evidence' 1 '[FAIL] completed quick execution has recorded GREEN'

for flow in full ''; do
  for execution in in-progress complete; do
    { write_task "$flow" "$execution"; write_quick_contract; write_quick_tdd; } > "$fixture/state.md"
    expect_result "${flow:-legacy full} execution $execution requires decomposition and progress" 1 \
      '[FAIL] plan.md exists after discovery' '[FAIL] ## Subtask Progress exists once execution started'
    printf '\n## Subtask Progress\n' >> "$fixture/state.md"
    expect_result "${flow:-legacy full} execution $execution requires a progress block" 1 \
      '[FAIL] ## Subtask Progress contains at least one block'
  done
done
