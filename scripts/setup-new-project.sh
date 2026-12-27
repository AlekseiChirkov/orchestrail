#!/bin/bash
# scripts/setup-new-project.sh
# Sets up workflow infrastructure for a new or existing project.
# Safe to run multiple times — never overwrites existing content.
# Usage: bash /path/to/orchestrail/scripts/setup-new-project.sh
# Run from the project root directory.
set -e

SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
WORKFLOWS_SRC="${ORCHESTRAIL_HOME:-$SCRIPT_DIR/..}"
WORKFLOWS_SRC="$(cd -- "$WORKFLOWS_SRC" 2>/dev/null && pwd)" || {
  echo "ERROR: source directory not found: ${ORCHESTRAIL_HOME:-$SCRIPT_DIR/..}" >&2
  exit 1
}
PROJECT_DIR="$PWD"

echo "=== Project: $PROJECT_DIR ==="
echo ""

# ── GUARD ──────────────────────────────────────────────────────────────
if [ "$PROJECT_DIR" = "$HOME" ]; then
  echo "ERROR: Do not run from home directory. cd into your project first."
  exit 1
fi

# ── UMBRELLA DETECTION ─────────────────────────────────────────────────
PARENT_AI=""
if [ -d "../.ai" ] && [ -f "../.ai/README.md" ]; then
  PARENT_AI="$(cd .. && pwd)/.ai"
  PARENT_REL="../.ai"
  echo "  Detected umbrella .ai/ at: $PARENT_AI"
  echo "  This service will use two-level context loading."
  echo ""
fi

# ── STEP 1: CLAUDE.md ──────────────────────────────────────────────────
echo "[1/4] CLAUDE.md"
if [ ! -f "CLAUDE.md" ]; then
  if [ -n "$PARENT_AI" ]; then
    # Two-level loading: umbrella first, then local overrides
    cat > CLAUDE.md << 'EOF'
# Project Claude Rules

## Context Loading Protocol

At the start of every session, read in this order:
1. `../.ai/memory/architecture.md`  — system topology (all services, how they interact)
2. `.ai/memory/architecture.md`     — this service's internal architecture
3. `.ai/memory/state.md`            — active tasks in this service
4. `../.ai/principles/`             — shared principles (architecture, coding, domain)
5. `.ai/principles/`                — local overrides for this service (if any)
6. `.ai/adr/index.md`               — decisions specific to this service

On demand (load only when relevant to current task):
- `.ai/context/runbook.md`           — how to run, test, and deploy this service
- `.ai/context/integrations.md`      — this service's specific integration details
- `../.ai/context/integrations.md`   — external systems shared across services
- `../.ai/context/environment.md`    — shared environments (GCP project IDs, etc.)
- `.ai/roadmap.md`                   — planned project outcomes
- `.ai/memory/progress.md`           — history of previous sessions

After every completed task, update:
- `.ai/memory/state.md`              — task status
- `.ai/memory/progress.md`           — append session summary (date, what was done, key decisions)

After every architectural decision, update:
- `.ai/adr/`                         — new ADR file
- `.ai/adr/index.md`                 — add one-line entry
EOF
    echo "  created: CLAUDE.md (two-level protocol — umbrella + local)"
  else
    # Standalone project: local .ai/ only
    cat > CLAUDE.md << 'EOF'
# Project Claude Rules
# Project-specific commands and standards live in .ai/
# See .ai/context/runbook.md → ## Commands
# See .ai/principles/coding.md → ## Standards
# See .ai/roadmap.md for planned project outcomes.
EOF
    echo "  created: CLAUDE.md (pointer only — commands and standards are in .ai/)"
  fi
else
  echo "  ok: CLAUDE.md already present"
fi

# Report old deployment directories without modifying them.
bash "$WORKFLOWS_SRC/scripts/report-legacy-artifacts.sh" project "$PROJECT_DIR"

# Link skills declared by the selected source's harness adapters.
if python3 -I -c 'import sys; sys.exit(sys.version_info < (3, 11))' >/dev/null 2>&1; then
  python3 -I "$WORKFLOWS_SRC/scripts/deploy-skills.py" link-project --from "$WORKFLOWS_SRC" --project "$PROJECT_DIR"
else
  echo 'WARNING: skill links unavailable: Python 3.11 or newer is required' >&2
fi

# ── STEP 2: .ai/ knowledge base ─────────────────────────────────────
echo "[2/4] .ai/ knowledge base"
if [ -d "$WORKFLOWS_SRC/templates/.ai" ]; then
  mkdir -p .ai
  # Copy template files only when missing — never overwrite project content.
  while IFS= read -r -d '' src; do
    rel="${src#$WORKFLOWS_SRC/templates/.ai/}"
    dst=".ai/$rel"
    if [ ! -e "$dst" ]; then
      mkdir -p "$(dirname "$dst")"
      cp "$src" "$dst"
      echo "  created: $dst"
    fi
  done < <(find "$WORKFLOWS_SRC/templates/.ai" -type f -print0)
  mkdir -p .ai/tasks/todo .ai/tasks/completed
  mkdir -p .ai/specs
  echo "  ok: .ai/specs/ ready"
  echo "  ok: .ai/ ready (memory/, tasks/, specs/, adr/, principles/, context/)"
else
  echo "  WARNING: $WORKFLOWS_SRC/templates/.ai not found — skipped"
fi

# ── STEP 3: AGENTS.md (Codex) ─────────────────────────────────────────
echo "[3/4] AGENTS.md"
if [ ! -f "AGENTS.md" ]; then
  if [ -f "$WORKFLOWS_SRC/templates/AGENTS.md" ]; then
    cp "$WORKFLOWS_SRC/templates/AGENTS.md" AGENTS.md
    echo "  created: AGENTS.md from template"

    # Stack overlay selection
    echo ""
    echo "  Select stack overlay (or press Enter to skip):"
    echo "    1) python-fastapi"
    echo "    2) none (fill ## Standards manually)"
    printf "  Choice [1/2, default=2]: "
    read -r stack_choice

    case "$stack_choice" in
      1)
        STACK_FILE="$WORKFLOWS_SRC/templates/stacks/python-fastapi.md"
        if [ -f "$STACK_FILE" ]; then
          # Replace the ## Standards injection comment block with stack content
          python3 - "$STACK_FILE" << 'PYEOF'
import sys, re, pathlib

stack_content = pathlib.Path(sys.argv[1]).read_text()

agents = pathlib.Path("AGENTS.md").read_text()
injection_block = (
    "<!-- Stack standards are injected here by scripts/setup-new-project.sh -->\n"
    "<!-- Run scripts/setup-new-project.sh to select a stack and populate this section -->\n"
    "<!-- If no stack was selected, define project-specific standards here -->"
)
agents = agents.replace(injection_block, stack_content.strip())
pathlib.Path("AGENTS.md").write_text(agents)
PYEOF
          echo "  Stack overlay applied: python-fastapi"
        else
          echo "  WARNING: $STACK_FILE not found — ## Standards left as injection comment"
        fi
        ;;
      *)
        echo "  No stack overlay applied. Fill ## Standards in AGENTS.md manually."
        ;;
    esac

    echo "  ACTION REQUIRED: fill in ## Project Context section in AGENTS.md"
  else
    echo "  WARNING: templates/AGENTS.md not found — skipped"
  fi
else
  echo "  ok: AGENTS.md already present"
fi

# ── STEP 4: .gitignore ────────────────────────────────────────────────
echo "[4/4] .gitignore"
if [ ! -f ".gitignore" ]; then
  touch .gitignore
  echo "  created: .gitignore"
fi

GITIGNORE_ENTRIES=(
  ".ai/"
  ".claude/skills/"
  "!.claude/skills/.gitkeep"
  ".env"
  "*.pyc"
  "__pycache__/"
  "/.parallel-coordinator.lock"
  ".ai/tasks/*/*/.parallel-*"
  ".ai/tasks/*/*/parallel-run.json"
  ".ai/tasks/*/*/parallel-artifacts/"
  ".state-tool.lock"
  ".state.md.*.tmp"
  ".ai/tasks/*/*/checkpoints/"
  ".ai/context/finalization/*/snapshot/task/checkpoints/"
)
# An entry is present only when a whole line equals it; comments, negations and longer or
# narrower lines never count. For the knowledge base a bare .ai line counts too.
gitignore_has() {
  grep -qxF -e "$1" .gitignore && return 0
  [ "$1" = ".ai/" ] && grep -qxF -e ".ai" .gitignore
}
# A repository that tracks files under .ai/ keeps them tracked: the index decides, so a
# staged file counts, and a directory outside a git repository tracks nothing.
KNOWLEDGE_TRACKED="$(git ls-files .ai 2>/dev/null | head -1)"
if [ -n "$KNOWLEDGE_TRACKED" ]; then
  GITIGNORE_ENTRIES+=(".ai/tasks/*/*/repairs/")
fi
GITIGNORE_APPENDED=0
for entry in "${GITIGNORE_ENTRIES[@]}"; do
  if gitignore_has "$entry"; then
    echo "  ok: $entry already in .gitignore"
  elif [ "$entry" = ".ai/" ] && [ -n "$KNOWLEDGE_TRACKED" ]; then
    echo "  skipped: .ai/ — files under .ai/ are tracked in this repository; preserving its tracking policy"
  elif [[ "$entry" == .ai/*/checkpoints/ ]] && [ -z "$KNOWLEDGE_TRACKED" ] && gitignore_has ".ai/"; then
    # The default knowledge-base rule already covers both journals.
    continue
  else
    # End an unterminated last line once, so the first appended entry starts its own line.
    # The last byte is compared as a byte: command substitution alone would drop a NUL byte.
    if [ "$GITIGNORE_APPENDED" -eq 0 ] && [ -s .gitignore ] &&
       [ "$(tail -c 1 .gitignore | od -An -tx1 | tr -d ' \n')" != "0a" ]; then
      echo >> .gitignore
      echo "  ok: ended the unterminated last line of .gitignore"
    fi
    GITIGNORE_APPENDED=1
    echo "$entry" >> .gitignore
    if [[ "$entry" == .ai/*/checkpoints/ ]]; then
      echo "  appended private checkpoint rule to .gitignore: $entry"
    elif [ "$entry" = ".ai/tasks/*/*/repairs/" ]; then
      echo "  appended private repair rule to .gitignore: $entry"
    else
      echo "  appended to .gitignore: $entry"
    fi
  fi
done

# Project setup is the sole writer of the activation registry. Resolve the physical
# cwd inside Python so command substitution cannot strip a trailing newline path.
if command -v python3 >/dev/null 2>&1; then
  python3 - <<'PY' || echo 'WARNING: project registration unavailable' >&2
import fcntl
import os
from pathlib import Path
import sys
import tempfile
import time

lock = None
temporary = None
try:
    project = os.getcwd()
    if '\n' in project or '\r' in project or '\x00' in project:
        raise ValueError('unsupported-project-path')
    config = Path(os.environ.get('XDG_CONFIG_HOME') or Path(os.environ['HOME']) / '.config')
    registry = config / 'orchestrail/projects'
    registry.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    lock_path = registry.with_name('projects.lock')
    if registry.is_symlink() or lock_path.is_symlink():
        raise ValueError('unsafe-registry-path')
    lock = os.open(lock_path, os.O_RDWR | os.O_CREAT, 0o600)
    deadline = time.monotonic() + 5
    while True:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            break
        except BlockingIOError:
            if time.monotonic() >= deadline:
                raise ValueError('registry-busy') from None
            time.sleep(0.025)
    data = registry.read_bytes() if registry.exists() else b''
    text = data.decode('utf-8')
    roots = text.split('\n') if text else []
    if roots and roots[-1] == '':
        roots.pop()
    if any(not root or '\r' in root or '\x00' in root or not os.path.isabs(root) or
           os.path.realpath(root) != root for root in roots):
        raise ValueError('invalid-registry')
    if project not in roots:
        roots.append(project)
        descriptor, filename = tempfile.mkstemp(prefix='.projects.', dir=registry.parent)
        temporary = Path(filename)
        with os.fdopen(descriptor, 'wb') as stream:
            stream.write(('\n'.join(roots) + '\n').encode('utf-8'))
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, registry)
except (OSError, ValueError, UnicodeError, KeyError):
    print('WARNING: project registration unavailable; existing entries preserved', file=sys.stderr)
finally:
    if temporary is not None:
        temporary.unlink(missing_ok=True)
    if lock is not None:
        os.close(lock)
PY
else
  echo 'WARNING: project registration unavailable: missing Python 3' >&2
fi

# ── SUMMARY ───────────────────────────────────────────────────────────
echo ""
echo "=== Done ==="
echo ""
echo "Next steps:"
echo "  1. Edit .ai/context/runbook.md → ## Commands with your project's test/lint commands"
echo "  2. Edit .ai/principles/coding.md → ## Standards with project-specific overrides (optional)"
echo "  3. Edit AGENTS.md → ## Project Context with project description and stack"
echo "  4. Edit AGENTS.md → ## Commands with actual test/lint commands"
echo "  5. Run /discovery to verify the installed workflows"
