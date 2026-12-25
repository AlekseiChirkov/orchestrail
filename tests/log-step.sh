#!/usr/bin/env bash
# Execute the run-log acceptance checks in a disposable checkout and log store.
# Usage: bash tests/log-step.sh. Exit 0 means every check passed; failures exit 1.
# The focused checks come from the contract validator; never run its full suite here.
set -euo pipefail

source_root="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd -P)"
acceptance_scratch="$(mktemp -d "${TMPDIR:-/tmp}/run log acceptance.XXXXXX")"
trap 'rm -rf -- "$acceptance_scratch"' EXIT
trap 'exit 130' INT
trap 'exit 143' TERM

# Override inherited helper/store choices before any helper can be invoked.
export ORCHESTRAIL_HOME="$acceptance_scratch/checkout"
export ORCHESTRAIL_LOG_ROOT="$acceptance_scratch/isolated store"
export TMPDIR="$acceptance_scratch/temporary fixtures"
mkdir -p "$ORCHESTRAIL_HOME" "$TMPDIR"
python3 - "$source_root" "$ORCHESTRAIL_HOME" <<'PY'
from pathlib import Path
import re
import shutil
import sys

source, checkout = map(Path, sys.argv[1:])
for directory in ('scripts', 'rules', 'workflows'):
    (checkout / directory).mkdir()
for name in ('scripts/log-step.sh', 'scripts/validate-contracts.sh', 'scripts/physical-tmpdir.sh', 'scripts/run-with-timeout.py', 'rules/contract-run-log.md'):
    shutil.copy2(source / name, checkout / name)
for workflow in (source / 'workflows').glob('*.md'):
    shutil.copy2(workflow, checkout / 'workflows' / workflow.name)
text = (checkout / 'scripts/validate-contracts.sh').read_text()
groups = (
    ('Run-log contract smoke checks', 'End run-log contract smoke checks'),
    ('Run-log producer smoke checks', 'End run-log producer smoke checks'),
    ('Retrospective executable corpus contract', 'End retrospective executable corpus contract'),
)
definitions = []
for opening, closing in groups:
    lines = text.splitlines(keepends=True)
    start = next(i for i, line in enumerate(lines) if line.startswith('# ── ' + opening))
    end = next(i for i in range(start + 1, len(lines)) if lines[i].startswith('# ── ' + closing))
    block = ''.join(lines[start + 1:end])
    # Remove only top-level check calls. Run each function directly in a fresh
    # shell so a caller's conditional cannot disable errexit inside assertions.
    block, removed = re.subn(r'^check [^\n]*\\\n[^\n]*\n', '', block, flags=re.M)
    assert removed > 0 and not re.search(r'^check ', block, re.M), opening
    definitions.append(block)
body = '\n'.join(definitions)
names = re.findall(r'^(test_(?:run_log|retro)_[a-z_]+)\(\)', body, re.M)
assert len(names) >= 20 and len(names) == len(set(names)), names
(checkout / 'focused-checks.sh').write_text(body)
(checkout / 'focused-names').write_text('\n'.join(names) + '\n')
PY

cd "$ORCHESTRAIL_HOME"
export REPO_ROOT="$ORCHESTRAIL_HOME"
# Every check owns its fixture, so a few run at once. Output keeps the list order and the
# first failing check ends the run. The runner stops the other checks before it exits.
python3 - "$ORCHESTRAIL_HOME" <<'PY' &
from concurrent.futures import ThreadPoolExecutor
import os
from pathlib import Path
import signal
import subprocess
import sys
import threading
import time

checkout = Path(sys.argv[1])
requested = os.environ.get('ORCHESTRAIL_TEST_JOBS', '')
jobs = min(4, int(requested)) if requested.isdecimal() and int(requested) > 0 else 4
running: set[subprocess.Popen[bytes]] = set()
guard = threading.RLock()
stopping = False


def signal_group(child: subprocess.Popen[bytes], number: int) -> None:
    try:
        os.killpg(child.pid, number)
    except (ProcessLookupError, PermissionError):
        pass


def stop(code: int) -> None:
    """End every running check, let its traps remove the fixture, then exit."""
    global stopping
    with guard:
        stopping = True
        remaining = list(running)
        for child in remaining:
            signal_group(child, signal.SIGTERM)
        deadline = time.monotonic() + 5
        for child in remaining:
            try:
                child.wait(timeout=max(0, deadline - time.monotonic()))
            except subprocess.TimeoutExpired:
                signal_group(child, signal.SIGKILL)
                child.wait()
    sys.stdout.flush()
    os._exit(code)


def run(name: str) -> tuple[int, bytes, bytes]:
    with guard:
        if stopping:
            return 1, b'', b''
        child = subprocess.Popen(
            ['bash', '-euo', 'pipefail', '-c', 'source "$1"; "$2"', 'acceptance',
             str(checkout / 'focused-checks.sh'), name],
            stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE, process_group=0)
        running.add(child)
    output, errors = child.communicate()
    with guard:
        running.discard(child)
    return child.returncode, output, errors


signal.signal(signal.SIGTERM, lambda *_: stop(143))
names = (checkout / 'focused-names').read_text().split()
pool = ThreadPoolExecutor(max_workers=jobs)
for name, result in [(name, pool.submit(run, name)) for name in names]:
    code, output, errors = result.result()
    sys.stdout.buffer.write(output)
    sys.stdout.buffer.flush()
    sys.stderr.buffer.write(errors)
    sys.stderr.buffer.flush()
    if code != 0:
        print(f'[FAIL] {name}', file=sys.stderr, flush=True)
        stop(1)
    print(f'[PASS] {name}', flush=True)
PY
runner=$!
trap 'kill -TERM "$runner" 2>/dev/null; wait "$runner"; exit 130' INT
trap 'kill -TERM "$runner" 2>/dev/null; wait "$runner"; exit 143' TERM
wait "$runner"
