#!/usr/bin/env bash
# Run registered standalone Python suites sequentially, retaining a log for each.
# Usage: bash scripts/run-standalone-suites.sh [--timeout SECONDS] [suite-file-name ...]
# Exit 0 for success, 1 for suite or registration failures, 2 for usage, 3 for prerequisites.
set -uo pipefail

if ! python3 -IB -c 'import sys; sys.exit(sys.version_info < (3, 11))' 2>/dev/null; then
  echo 'ERROR: Python 3.11 or newer is required' >&2
  exit 3
fi
if (( BASH_VERSINFO[0] * 100 + BASH_VERSINFO[1] < 501 )); then
  echo 'ERROR: Bash 5.1 or newer is required' >&2
  exit 3
fi
for program in git jq flock; do
  if ! command -v "$program" >/dev/null; then
    echo "ERROR: $program is required" >&2
    exit 3
  fi
done

scripts="$(unset CDPATH; cd -P -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)" || exit 3
TMPDIR="$("$BASH" "$scripts/physical-tmpdir.sh")" || exit 3
export TMPDIR
exec python3 -IB - "$scripts" "$@" <<'PY'
import argparse
import contextlib
import json
import math
import os
from pathlib import Path
import re
import signal
import subprocess
import sys
import tempfile


def seconds(value):
    number = float(value)
    if not math.isfinite(number) or number <= 0:
        raise argparse.ArgumentTypeError(f"invalid timeout: {value}")
    return number


def summarize(log):
    text = log.read_text(encoding="utf-8", errors="replace")
    summaries = re.findall(r"^(?:OK|FAILED)(?: \(([^\n]*)\))?\s*$", text, re.M)
    if not summaries or not re.search(r"^Ran \d+ tests? in ", text, re.M):
        return "unknown", "unknown", []
    counts = {key: int(n) for key, n in re.findall(r"(\w+)=(\d+)", summaries[-1])}
    reasons = re.findall(r"^.*?\.\.\. skipped (.+)$", text, re.M)
    return counts.get("failures", 0) + counts.get("errors", 0), counts.get("skipped", 0), reasons


def run(unit, timeout, log):
    command = [sys.executable if arg == "{python}" else arg for arg in unit["argv"]]
    with log.open("wb") as output:
        # External Git event consumers can recreate files after a fixture removes its repository.
        environment = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1", "PYTHON_COLORS": "0",
                       "GIT_TRACE2_EVENT": "0"}
        try:
            if not (scripts.parent / unit["source"]).is_file():
                raise FileNotFoundError(unit["source"])
            process = subprocess.Popen(command, cwd=scripts.parent, stdin=subprocess.DEVNULL,
                                       stdout=output, stderr=subprocess.STDOUT, start_new_session=True,
                                       env=environment)
        except OSError as error:
            output.write(f"{error}\n".encode("utf-8", errors="replace"))
            return "unavailable"
        try:
            code = process.wait(timeout=timeout)
        except (subprocess.TimeoutExpired, KeyboardInterrupt) as error:
            with contextlib.suppress(ProcessLookupError):
                os.killpg(process.pid, signal.SIGKILL)
            process.wait()
            if isinstance(error, KeyboardInterrupt):
                raise
            return "timeout"
    return "passed" if code in unit.get("success_exit_codes", [0]) else "failed"


scripts = Path(sys.argv[1])
parser = argparse.ArgumentParser(prog="run-standalone-suites.sh", allow_abbrev=False)
parser.add_argument("--timeout", type=seconds, metavar="SECONDS")
parser.add_argument("names", nargs="*")
args = parser.parse_args(sys.argv[2:])
definition = json.loads((scripts / "test-set.json").read_text(encoding="utf-8"))
sources = {unit["source"]: unit for unit in definition["units"]}
suites = {Path(path).name: unit for path, unit in sources.items()
          if Path(path).parent == Path("scripts") and Path(path).match("check-*.py")}
for name in args.names:
    if name not in suites:
        parser.error(f"unknown suite: {name}")

failed = False
if not args.names:
    registered = set(sources) | {entry["path"] for entry in definition.get("excluded", [])}
    for path in sorted(scripts.glob("check-*")):
        if path.is_file() and path.suffix in (".py", ".sh") and f"scripts/{path.name}" not in registered:
            print(f"{path.name} unregistered", flush=True)
            failed = True
logs = Path(tempfile.mkdtemp(prefix="standalone-suites-"))
for name in args.names or suites:
    unit = suites[name]
    log = logs / f"{name}.log"
    status = run(unit, args.timeout or 4 * unit["timeout_seconds"], log)
    failures, skipped, reasons = summarize(log)
    print(f"{name} {status} failures={failures} skipped={skipped}")
    for reason in reasons:
        print(f"  skipped {reason}")
    print(f"  log: {log}", flush=True)
    failed |= status != "passed"
sys.exit(int(failed))
PY
