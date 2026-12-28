"""Check that validator fixtures run without GNU-only tools.

Usage: validator-fixture-portability.py <scenario>; scenarios are listed in SCENARIOS.
Each scenario works in a disposable directory, prints one line per broken expectation
and exits 1, or exits 0 when all hold. The bounded-run scenarios exercise
scripts/run-with-timeout.py from this checkout with real child processes; the identity
scenario runs the validator's identity scan fragment with the host's system tools first
on PATH under a UTF-8 locale.
"""
from __future__ import annotations

import os
from pathlib import Path
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import time

from fixture_process import check_survivors
from typing import Callable, NamedTuple

ROOT = Path(__file__).resolve().parents[1]
HELPER = ROOT / "scripts" / "run-with-timeout.py"
VALIDATOR = ROOT / "scripts" / "validate-contracts.sh"
HOOK_TIMING = ROOT / "tests" / "hook-timing.sh"
OUTER_LIMIT_SECONDS = 20.0
EXPIRY_LIMIT_SECONDS = 3.0
SYSTEM_PATH = "/usr/bin:/bin:/usr/sbin:/sbin"
SCAN_START = "    # Bash read drops embedded NUL bytes; normalize once to retain that behavior.\n"
SCAN_END = '  done < "$scratch/scan-files"'
BARE_TIMEOUT = re.compile(r"(?<![\w.=/-])timeout\s+(?:-\S+\s+)*[0-9]")


class BoundedRun(NamedTuple):
    """Observed outcome of one helper run."""

    status: int
    stdout: bytes
    stderr: bytes
    seconds: float


def run_helper(args: list[str], stdin: bytes = b"") -> BoundedRun:
    started = time.monotonic()
    completed = subprocess.run([sys.executable, "-I", str(HELPER), *args], cwd=ROOT,
                               input=stdin, capture_output=True, timeout=OUTER_LIMIT_SECONDS)
    return BoundedRun(completed.returncode, completed.stdout, completed.stderr,
                      time.monotonic() - started)


def helper_problems() -> list[str]:
    if HELPER.is_file():
        return []
    return [f"helper missing: {HELPER.relative_to(ROOT)}"]


def expect_status(label: str, run: BoundedRun, status: int) -> list[str]:
    if run.status == status:
        return []
    return [f"{label}: exit {run.status}, expected {status}; stderr {run.stderr.decode(errors='replace').strip()[-300:]!r}"]


def alive(pid: int) -> bool:
    """Whether a process exists and is not a zombie awaiting a reaper."""
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    state = subprocess.run(["ps", "-o", "stat=", "-p", str(pid)], capture_output=True, text=True,
                           timeout=OUTER_LIMIT_SECONDS).stdout.strip()
    return bool(state) and not state.startswith("Z")


def survivors(pid_file: Path) -> list[int]:
    if not pid_file.is_file():
        return []
    pids = [int(value) for value in pid_file.read_text().split()]
    deadline = time.monotonic() + 1.0
    while time.monotonic() < deadline and any(alive(pid) for pid in pids):
        time.sleep(0.05)
    remaining = [pid for pid in pids if alive(pid)]
    for pid in remaining:
        os.kill(pid, signal.SIGKILL)
    return remaining


def expiry_case(root: Path, case: tuple[str, str, str]) -> list[str]:
    label, bound, script = case
    pid_file = root / (label.replace(" ", "-") + ".pids")
    run = run_helper([bound, "sh", "-c", script, "fixture", str(pid_file)])
    problems = expect_status(label, run, 124)
    if run.seconds >= EXPIRY_LIMIT_SECONDS:
        problems.append(f"{label}: took {run.seconds:.2f} s, expected under {EXPIRY_LIMIT_SECONDS} s")
    if not pid_file.is_file():
        problems.append(f"{label}: the child never recorded its processes")
    left = survivors(pid_file)
    if left:
        problems.append(f"{label}: processes from the run still alive after expiry: {left}")
    return problems


EXPIRY_CASES: list[tuple[str, str, str]] = [
    ("sleep child", "1", 'echo $$ > "$1"; exec sleep 5'),
    ("fractional bound", "0.5", 'echo $$ > "$1"; exec sleep 5'),
    ("grandchild in group", "1", 'sleep 5 & echo "$! $$" > "$1"; wait'),
    ("child ignoring TERM", "1", 'trap "" TERM; echo $$ > "$1"; exec sleep 5'),
]


def scenario_expiry(root: Path) -> list[str]:
    problems = helper_problems()
    problems += check_survivors(root, survivors)
    for case in EXPIRY_CASES:
        problems += expiry_case(root, case)
    return problems


def scenario_status(root: Path) -> list[str]:
    problems = helper_problems()
    problems += expect_status("exit 7", run_helper(["5", "sh", "-c", "exit 7"]), 7)
    problems += expect_status("fractional bound", run_helper(["0.5", "true"]), 0)
    problems += expect_status("killed by TERM", run_helper(["5", "sh", "-c", "kill -TERM $$"]), 128 + 15)
    problems += expect_status("killed by KILL", run_helper(["5", "sh", "-c", "kill -KILL $$"]), 128 + 9)
    piped = run_helper(["5", "cat"], b"payload\n")
    problems += expect_status("stdin passthrough", piped, 0)
    if piped.stdout != b"payload\n":
        problems.append(f"stdin passthrough: stdout {piped.stdout!r}, expected b'payload\\n'")
    streams = run_helper(["5", "sh", "-c", "printf out; printf err >&2; exit 3"])
    problems += expect_status("stream passthrough", streams, 3)
    if (streams.stdout, streams.stderr) != (b"out", b"err"):
        problems.append(f"stream passthrough: got {(streams.stdout, streams.stderr)!r}")
    return problems


def scenario_usage(root: Path) -> list[str]:
    problems = helper_problems()
    marker = root / "ran"
    for bound in ("0", "x", "-1", "0.0"):
        run = run_helper([bound, "touch", str(marker)])
        problems += expect_status(f"bound {bound!r}", run, 2)
        if marker.exists():
            problems.append(f"bound {bound!r}: the command ran")
            marker.unlink()
    problems += expect_status("missing argv", run_helper(["2"]), 2)
    problems += expect_status("no arguments", run_helper([]), 2)
    return problems


def utf8_locale() -> str | None:
    listed = subprocess.run(["locale", "-a"], capture_output=True, text=True, timeout=5).stdout.split()
    if "en_US.UTF-8" in listed:
        return "en_US.UTF-8"
    return next((name for name in listed if "utf8" in name.lower().replace("-", "")), None)


def scan_fragment() -> str:
    source = VALIDATOR.read_bytes().decode("utf-8")
    start = source.index("test_public_identity_matches_exact_ledger_and_preserves_knowledge() (")
    start = source.index(SCAN_START, start)
    return source[start:source.index(SCAN_END, start)]


def scan_script() -> str:
    return ('scratch="$1"; input="$2"; file="$3"; identity_pattern=\'agentic\'\'[_-]\'\'workflows\'\n'
            ': > "$scratch/actual"\nscan() {\n' + scan_fragment() + '\n}\nscan\nstatus=$?\n'
            'cat "$scratch/actual"\nexit "$status"\n')


def scenario_identity(root: Path) -> list[str]:
    selected = utf8_locale()
    if selected is None:
        print("UTF-8 locale unavailable; identity locale check skipped", file=sys.stderr)
        return []
    scanned = root / "scanned"
    scanned.write_bytes(b"x\xff " + b"agentic" + b"-workflows\n")
    env = dict(os.environ, LC_ALL=selected, PATH=SYSTEM_PATH + os.pathsep + os.environ["PATH"])
    completed = subprocess.run(["bash", "-c", scan_script(), "identity-locale", str(root),
                                str(scanned), "scanned"], env=env, capture_output=True,
                               timeout=OUTER_LIMIT_SECONDS)
    output = completed.stdout.decode(errors="replace")
    problems: list[str] = []
    if "Identity scan failed" in output or completed.returncode != 0:
        problems.append(f"{selected}: exit {completed.returncode}; stdout {output.strip()[-300:]!r}; "
                        f"stderr {completed.stderr.decode(errors='replace').strip()[-300:]!r}")
    if "scanned\t1\t" + "agentic" + "-workflows\t1" not in output.splitlines():
        problems.append(f"{selected}: the token after byte 0xFF was not counted; stdout {output.strip()[-300:]!r}")
    return problems


def scenario_source(root: Path) -> list[str]:
    problems: list[str] = []
    for path in (VALIDATOR, HOOK_TIMING):
        for number, line in enumerate(path.read_text().splitlines(), start=1):
            label = f"{path.relative_to(ROOT)}:{number}"
            if BARE_TIMEOUT.search(line):
                problems.append(f"{label}: bare timeout invocation")
            if "stat -c" in line:
                problems.append(f"{label}: GNU stat format option")
    return problems


SCENARIOS: dict[str, Callable[[Path], list[str]]] = {
    "timeout-expiry": scenario_expiry,
    "timeout-status": scenario_status,
    "timeout-usage": scenario_usage,
    "identity-locale": scenario_identity,
    "source-forms": scenario_source,
}


def main(argv: list[str]) -> int:
    if len(argv) != 1 or argv[0] not in SCENARIOS:
        print(f"usage: validator-fixture-portability.py {{{','.join(SCENARIOS)}}}", file=sys.stderr)
        return 2
    root = Path(os.path.realpath(tempfile.mkdtemp(prefix="validator fixture portability ")))
    try:
        problems = SCENARIOS[argv[0]](root)
    finally:
        shutil.rmtree(root, ignore_errors=True)
    for problem in problems:
        print(problem)
    return 1 if problems else 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
