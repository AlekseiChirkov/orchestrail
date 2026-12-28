"""Check that the acceptance scheduler's cleanup stops worker processes without /proc.

Usage: acceptance-cleanup.py <scenario>; scenarios are listed in SCENARIOS.
Each scenario runs the validator's acceptance scheduler, copied from between its marker
lines into a disposable script with minimal result helpers, over real processes, sessions
and process groups. It prints one line per broken expectation and exits 1, or exits 0
when all hold.

The scheduler reaches the process filesystem only through the literal text `/proc`. The
`ps` mode replaces that text with a path that does not exist, so the `ps` table is used
on every host; the `native` mode, run where /proc exists, keeps it. Scenarios that read a
worker's environment marker run in the host's own mode only, because the `ps -E`
environment listing exists on macOS but not in Linux procps.
"""
from __future__ import annotations

import os
from pathlib import Path
import shutil
import signal
import subprocess
import sys
import tempfile
import time
from unittest.mock import patch

from fixture_process import check_survivors
from typing import Callable

ROOT = Path(__file__).resolve().parents[1]
VALIDATOR = ROOT / "scripts" / "validate-contracts.sh"
BEGIN = "# >>> acceptance scheduler\n"
END = "# <<< acceptance scheduler\n"
ABSENT_PROC = "/nonexistent-proc-for-acceptance-cleanup"
MARKER = "ORCHESTRAIL_ACCEPTANCE_WORKER"
WARNING = "WARNING: acceptance cleanup unavailable:"
WATCHDOG_SECONDS = 60.0
GONE_SECONDS = 10.0
PRELUDE = r'''set -e
check() {
  if [ "$2" = pass ]; then printf '[PASS] %s\n' "$1"; else printf '[FAIL] %s: %s\n' "$1" "$2"; fi
}
read_result_uptime_ms() { return 1; }
RESULT_TIMINGS=0
ACCEPTANCE_GROUP_DIR=
wait_file() {
  local tries=0
  until [ -s "$1" ]; do
    tries=$((tries + 1)); [ "$tries" -le 1500 ] || return 1; sleep 0.02
  done
}
gone() {
  local state
  state="$(ps -o stat= -p "$1" 2>/dev/null)" || return 0
  case "$state" in ''|Z*) return 0 ;; esac
  return 1
}
'''


def host_modes() -> list[str]:
    """Return `ps`, plus `native` where /proc exists."""
    return ["ps", "native"] if Path("/proc/self/stat").exists() else ["ps"]


def scheduler(mode: str) -> str:
    source = VALIDATOR.read_text(encoding="utf-8")
    block = source[source.index(BEGIN):source.index(END) + len(END)]
    return block.replace("/proc", ABSENT_PROC) if mode == "ps" else block


def write_script(root: Path, mode: str, body: str) -> Path:
    path = root / f"harness-{mode}-{len(list(root.glob('harness-*')))}.sh"
    path.write_text(PRELUDE + scheduler(mode) + "\n" + body, encoding="utf-8")
    return path


def clean_environment(**variables: str) -> dict[str, str]:
    environment = {key: value for key, value in os.environ.items()
                   if key != MARKER and not key.startswith("ORCHESTRAIL_TEST_")}
    environment.update(variables)
    return environment


def bash() -> str:
    found = shutil.which("bash")
    if found is None:
        raise SystemExit("bash not found on PATH")
    return os.path.realpath(found)


def run_script(script: Path, args: list[str], environment: dict[str, str]) -> subprocess.CompletedProcess[str]:
    return subprocess.run([bash(), str(script), *args], env=environment, capture_output=True, text=True,
                          stdin=subprocess.DEVNULL, timeout=WATCHDOG_SECONDS, start_new_session=True)


def alive(pid: int) -> bool:
    """Whether a process exists and is not a zombie."""
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    state = subprocess.run(["ps", "-o", "stat=", "-p", str(pid)], capture_output=True, text=True,
                           timeout=WATCHDOG_SECONDS).stdout.strip()
    return bool(state) and not state.startswith("Z")


def survivors(pids: list[int]) -> list[int]:
    """Wait up to GONE_SECONDS for the processes to end; kill and return those still alive."""
    deadline = time.monotonic() + GONE_SECONDS
    while time.monotonic() < deadline and any(alive(pid) for pid in pids):
        time.sleep(0.05)
    remaining = [pid for pid in pids if alive(pid)]
    for pid in remaining:
        os.kill(pid, signal.SIGKILL)
    return remaining


def read_pids(marks: Path, names: list[str]) -> list[int]:
    return [int((marks / name).read_text()) for name in names if (marks / name).is_file()]


def describe(label: str, completed: subprocess.CompletedProcess[str]) -> str:
    return (f"{label}: exit {completed.returncode}; stdout {completed.stdout.strip()[-400:]!r}; "
            f"stderr {completed.stderr.strip()[-400:]!r}")


def bash_problems() -> list[str]:
    version = subprocess.run([bash(), "-c", 'echo "${BASH_VERSINFO[0]} ${BASH_VERSINFO[1]}"'],
                             capture_output=True, text=True, timeout=WATCHDOG_SECONDS).stdout.split()
    if tuple(int(part) for part in version) >= (5, 1):
        return []
    return [f"bash 5.1 or later is required on PATH for workers, found {'.'.join(version)}"]


DESCENDANT_BODY = r'''
ACCEPTANCE_PARALLEL_GROUPS=(leaving quick)
leave_descendants() {
  sh -c 'sleep 60 & echo $! > "$1.tmp"; mv "$1.tmp" "$1"; wait' descendants "$MARKS/grandchild" \
    </dev/null >/dev/null 2>&1 &
  echo $! > "$MARKS/child"
  wait_file "$MARKS/grandchild" && echo pass || echo 'the grandchild never started'
}
probe_descendants() {
  local name
  for name in child grandchild; do
    gone "$(cat "$MARKS/$name")" || { echo "the $name outlived its ended worker"; return 0; }
  done
  echo pass
}
acceptance_group leaving leave_descendants
acceptance_group quick 'echo pass'
acceptance_group probe probe_descendants
run_acceptance_groups
'''
DESCENDANT_RESULTS = "[PASS] leaving\n[PASS] quick\n[PASS] probe\n"


def descendants_in_mode(root: Path, mode: str) -> list[str]:
    marks = root / f"descendant marks {mode}"
    marks.mkdir()
    completed = run_script(write_script(root, mode, DESCENDANT_BODY), [],
                           clean_environment(MARKS=str(marks), ORCHESTRAIL_TEST_JOBS="2"))
    problems = [] if completed.stdout == DESCENDANT_RESULTS else [describe(f"{mode} worker descendants", completed)]
    left = survivors(read_pids(marks, ["child", "grandchild"]))
    if left:
        problems.append(f"{mode}: worker descendants still alive {GONE_SECONDS:.0f} s after the region: {left}")
    return problems


def scenario_descendants(root: Path) -> list[str]:
    problems = bash_problems()
    for mode in host_modes():
        problems += descendants_in_mode(root, mode)
    return problems


SESSION_BODY = r'''
ACCEPTANCE_PARALLEL_GROUPS=(detaching quick)
detach_child() {
  python3 -I -c 'import os, sys, time
os.setsid()
with open(sys.argv[1] + ".tmp", "w") as handle:
    handle.write(str(os.getpid()))
os.replace(sys.argv[1] + ".tmp", sys.argv[1])
time.sleep(60)' "$MARKS/session" </dev/null >/dev/null 2>&1 &
  wait_file "$MARKS/session" && echo pass || echo 'the session child never started'
}
acceptance_group detaching detach_child
acceptance_group quick 'echo pass'
run_acceptance_groups
'''


def session_child_survives(root: Path) -> list[str]:
    marks = root / "session marks"
    marks.mkdir()
    completed = run_script(write_script(root, "native", SESSION_BODY), [],
                           clean_environment(MARKS=str(marks), ORCHESTRAIL_TEST_JOBS="2"))
    expected = "[PASS] detaching\n[PASS] quick\n"
    problems = [] if completed.stdout == expected else [describe("session child run", completed)]
    left = survivors(read_pids(marks, ["session"]))
    if left:
        problems.append(f"a worker's setsid child still alive {GONE_SECONDS:.0f} s after the final sweep: {left}")
    return problems


def sleeper(marker: str | None = None) -> subprocess.Popen[bytes]:
    """Start a sleeping process in a new session, with the worker marker when given."""
    environment = clean_environment() if marker is None else clean_environment(**{MARKER: marker})
    return subprocess.Popen([sys.executable, "-I", "-c", "import time; time.sleep(60)"], env=environment,
                            stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, start_new_session=True)


def ended(process: subprocess.Popen[bytes]) -> bool:
    try:
        process.wait(timeout=GONE_SECONDS)
    except subprocess.TimeoutExpired:
        return False
    return True


def stop_cleanup(root: Path, mode: str, args: list[str]) -> subprocess.CompletedProcess[str]:
    script = write_script(root, mode, 'acceptance_stop_owned "$@"\necho returned\n')
    return run_script(script, args, clean_environment())


def marker_matching(root: Path) -> list[str]:
    run = root / "run dir"
    exact, longer, other = sleeper(f"{run}/1"), sleeper(f"{run}/10"), sleeper(f"{run}x/1")
    problems: list[str] = []
    try:
        stop_cleanup(root, "native", [f"{run}/1"])
        if not ended(exact):
            problems.append("an exact worker marker did not own its process")
        if longer.poll() is not None or other.poll() is not None:
            problems.append("an exact worker marker owned a process whose marker only begins with it")
        stop_cleanup(root, "native", [f"{run}/"])
        if not ended(longer):
            problems.append("the sweep marker <run dir>/ did not own a <run dir>/<index> process")
        if other.poll() is not None:
            problems.append("the sweep marker owned a process of another run directory")
    finally:
        for process in (exact, longer, other):
            process.kill()
            process.wait()
    return problems


def scenario_session(root: Path) -> list[str]:
    return bash_problems() + session_child_survives(root) + marker_matching(root)


INTERRUPT_BODY = r'''
ACCEPTANCE_PARALLEL_GROUPS=(first second)
hold() {
  sleep 60 </dev/null >/dev/null 2>&1 &
  echo $! > "$MARKS/$1.member"
  env -u ORCHESTRAIL_ACCEPTANCE_WORKER sleep 60 </dev/null >/dev/null 2>&1 &
  echo $! > "$MARKS/$1.unmarked"
  : > "$MARKS/$1.started"
  wait_file "$MARKS/never"
  echo "the $1 group was never interrupted"
}
acceptance_group first 'hold first'
acceptance_group second 'hold second'
run_acceptance_groups
echo 'the region ended without the interrupt'
'''
INTERRUPT_NAMES = ["first.member", "first.unmarked", "second.member", "second.unmarked"]


def await_started(marks: Path, process: subprocess.Popen[str]) -> bool:
    deadline = time.monotonic() + WATCHDOG_SECONDS
    while time.monotonic() < deadline and process.poll() is None:
        if (marks / "first.started").exists() and (marks / "second.started").exists():
            return True
        time.sleep(0.05)
    return False


def interrupt_in_mode(root: Path, mode: str) -> list[str]:
    marks = root / f"interrupt marks {mode}"
    marks.mkdir()
    process = subprocess.Popen([bash(), str(write_script(root, mode, INTERRUPT_BODY))], text=True,
                               env=clean_environment(MARKS=str(marks), ORCHESTRAIL_TEST_JOBS="2"),
                               stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                               start_new_session=True)
    problems = [] if await_started(marks, process) else [f"{mode}: the held groups never started"]
    pids = read_pids(marks, INTERRUPT_NAMES)
    process.send_signal(signal.SIGINT)
    stdout, stderr = process.communicate(timeout=WATCHDOG_SECONDS)
    if process.returncode != 130:
        problems.append(f"{mode}: interrupted region exit {process.returncode}, expected 130; "
                        f"stdout {stdout.strip()[-300:]!r}; stderr {stderr.strip()[-300:]!r}")
    left = survivors(pids)
    if left:
        problems.append(f"{mode}: recorded worker group processes alive after the interrupt sweep: {left}")
    return problems


def scenario_interrupt(root: Path) -> list[str]:
    problems = bash_problems()
    for mode in host_modes():
        problems += interrupt_in_mode(root, mode)
    return problems


def start_identity(mode: str, pid: int) -> str:
    """The group leader's start identity: /proc starttime natively, else `ps` lstart."""
    if mode == "native":
        return Path(f"/proc/{pid}/stat").read_bytes().rpartition(b")")[2].split()[19].decode()
    listed = subprocess.run(["ps", "-o", "lstart=", "-p", str(pid)], capture_output=True, text=True,
                            timeout=WATCHDOG_SECONDS).stdout
    return " ".join(listed.split())


def foreign_identity(mode: str) -> str:
    return "1" if mode == "native" else "Thu Jan 1 00:00:00 1970"


def identity_ownership(root: Path, mode: str) -> list[str]:
    run, leader = root / "run dir", sleeper()
    problems: list[str] = []
    try:
        stop_cleanup(root, mode, [f"{run}/", f"{leader.pid}:{foreign_identity(mode)}"])
        if leader.poll() is not None:
            problems.append(f"{mode}: a recorded group whose live leader has another start identity was signalled")
        stop_cleanup(root, mode, [f"{run}/", f"{leader.pid}:{start_identity(mode, leader.pid)}"])
        if not ended(leader):
            problems.append(f"{mode}: a recorded group whose leader has the recorded start identity was not owned")
    finally:
        leader.kill()
        leader.wait()
    bare = sleeper()
    stop_cleanup(root, mode, [f"{run}/", str(bare.pid)])
    if not ended(bare):
        problems.append(f"{mode}: a bare recorded group was not owned")
        bare.kill()
        bare.wait()
    return problems


def orphaned_member(root: Path, mode: str) -> list[str]:
    """A recorded group whose leader has exited still owns its remaining member."""
    leader = subprocess.Popen(["sh", "-c", "sleep 60 </dev/null >/dev/null 2>&1 & echo $!"], text=True,
                              env=clean_environment(), stdout=subprocess.PIPE, start_new_session=True)
    member = int(leader.communicate(timeout=WATCHDOG_SECONDS)[0])
    stop_cleanup(root, mode, [f"{root}/run dir/", f"{leader.pid}:{foreign_identity(mode)}"])
    left = survivors([member])
    if left:
        return [f"{mode}: the member of a recorded group whose leader exited was not owned: {left}"]
    return []


def protected_ancestors(root: Path, mode: str) -> list[str]:
    """Cleanup owning the group of the shell that runs it never signals that shell."""
    script = write_script(root, mode, 'acceptance_stop_owned "$1" "$$"\necho survived\n')
    completed = run_script(script, [f"{root}/run dir/"], clean_environment())
    if completed.returncode == 0 and completed.stdout == "survived\n":
        return []
    return [describe(f"{mode}: cleanup owning its own group signalled its ancestors", completed)]


def zombie_member(root: Path, mode: str) -> list[str]:
    """A group holding only a zombie is ended at once, without the KILL escalation."""
    process = subprocess.Popen(["true"], start_new_session=True)
    os.waitid(os.P_PID, process.pid, os.WEXITED | os.WNOWAIT)
    started = time.monotonic()
    stop_cleanup(root, mode, [f"{root}/run dir/", str(process.pid)])
    seconds = time.monotonic() - started
    process.wait()
    return [] if seconds < 1.5 else [f"{mode}: a zombie-only group held the cleanup for {seconds:.2f} s"]


def scheduler_evidence(root: Path) -> list[str]:
    """Observe recorder, sweep locale and unrecorded post-wait arguments."""
    tools = root / "locale probe"
    tools.mkdir()
    shim = tools / "ps"
    shim.write_text("""#!/bin/sh
printf '%s:%s\\n' "$LC_ALL" "$*" >> "$TRACE"
exec /bin/ps "$@"
""", encoding="utf-8")
    shim.chmod(0o755)
    trace = root / "ps calls"
    body = r'''
acceptance_record_group "$$"
acceptance_stop_owned "$MARKS/probe" "$$:different"
acceptance_record_group() { :; }
acceptance_stop_owned() {
  if [[ $1 == */0 ]]; then
    printf 'per-worker arguments=%s\n' "$#"
  fi
}
acceptance_group orphan 'echo pass'
run_acceptance_groups
'''
    result = run_script(write_script(root, "ps", body), [], clean_environment(
        PATH=str(tools) + os.pathsep + os.environ["PATH"], TRACE=str(trace),
        LC_ALL="POSIX", MARKS=str(root), ORCHESTRAIL_TEST_JOBS="2"))
    problems = []
    if result.returncode or "per-worker arguments=1\n" not in result.stdout:
        problems.append(describe("missing group identity", result))
    calls = trace.read_text().splitlines()
    if (not all(line.startswith("C:") for line in calls)
            or not all(any(option in line for line in calls) for option in ("-o lstart=", "-A -o", "-E"))):
        problems.append(f"expected C locale for recorder and cleanup: {calls}")
    return problems


def scenario_recorded(root: Path) -> list[str]:
    problems = scheduler_evidence(root)
    with patch.dict(globals(), GONE_SECONDS=0):
        problems += check_survivors(root, lambda path: survivors(read_pids(path.parent, path.read_text().split())))
    for mode in host_modes():
        for case in (identity_ownership, orphaned_member, protected_ancestors, zombie_member):
            problems += case(root, mode)
    return problems


def tool_directory(root: Path, failing_ps: bool) -> Path:
    """A PATH directory holding only python3, plus a failing `ps` when asked."""
    directory = root / ("failing ps bin" if failing_ps else "no ps bin")
    directory.mkdir()
    (directory / "python3").symlink_to(os.path.realpath(sys.executable))
    if failing_ps:
        (directory / "ps").write_text("#!/bin/sh\necho 'ps: refused' >&2\nexit 1\n", encoding="utf-8")
        (directory / "ps").chmod(0o755)
    return directory


def unavailable_case(root: Path, failing_ps: bool) -> list[str]:
    label = "failing ps" if failing_ps else "no ps"
    environment = clean_environment(PATH=str(tool_directory(root, failing_ps)))
    completed = run_script(write_script(root, "ps", 'acceptance_stop_owned "$@"\necho returned\n'),
                           [f"{root}/run dir/"], environment)
    warnings = [line for line in completed.stderr.splitlines() if line.startswith(WARNING)]
    problems: list[str] = []
    if len(warnings) != 1 or len(warnings[0]) <= len(WARNING) + 1:
        problems.append(f"{label}: expected one '{WARNING} <reason>' line; {describe('cleanup', completed)}")
    if "Traceback" in completed.stderr:
        problems.append(f"{label}: cleanup printed a traceback")
    if completed.stdout != "returned\n":
        problems.append(f"{label}: cleanup did not return to its caller; {describe('cleanup', completed)}")
    return problems


def scenario_unavailable(root: Path) -> list[str]:
    return unavailable_case(root, False) + unavailable_case(root, True)


SCENARIOS: dict[str, Callable[[Path], list[str]]] = {
    "worker-descendants": scenario_descendants,
    "session-child": scenario_session,
    "interrupt-sweep": scenario_interrupt,
    "recorded-groups": scenario_recorded,
    "unavailable": scenario_unavailable,
}


def main(argv: list[str]) -> int:
    if len(argv) != 1 or argv[0] not in SCENARIOS:
        print(f"usage: acceptance-cleanup.py {{{','.join(SCENARIOS)}}}", file=sys.stderr)
        return 2
    root = Path(os.path.realpath(tempfile.mkdtemp(prefix="acceptance cleanup ")))
    try:
        problems = SCENARIOS[argv[0]](root)
    finally:
        shutil.rmtree(root, ignore_errors=True)
    for problem in problems:
        print(problem)
    return 1 if problems else 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
