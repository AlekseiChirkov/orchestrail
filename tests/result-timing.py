"""Check the validator's opt-in result timings where the uptime source is unavailable.

Usage: result-timing.py <scenario>; scenarios are listed in SCENARIOS.
Each scenario copies the validator's result helpers and acceptance scheduler, from the
result counters to the scheduler's closing marker line, into a disposable script and runs
it with real sleeps. It prints one line per broken expectation and exits 1, or exits 0
when all hold.

The validator reaches the uptime source only through the literal text `/proc/uptime`.
The `fallback` mode replaces that text with a path that does not exist, so the fallback
clock is used on every host; the `native` mode, run where the uptime source exists,
keeps it.
"""
from __future__ import annotations

import os
from pathlib import Path
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
from typing import Callable

ROOT = Path(__file__).resolve().parents[1]
VALIDATOR = ROOT / "scripts" / "validate-contracts.sh"
BEGIN = "PASS=0\n"
END = "# <<< acceptance scheduler\n"
UPTIME = "/proc/uptime"
ABSENT_UPTIME = "/nonexistent-uptime-for-result-timing"
WATCHDOG_SECONDS = 60.0
SLEPT_MS = 900
CEILING_MS = 30000
TIMING_LINE = re.compile(r"  time_ms=([0-9]+)")
# A locale whose decimal separator is a comma, where the host provides it.
COMMA_LOCALE = "de_DE.UTF-8"


def host_modes() -> list[str]:
    """Return `fallback`, plus `native` where the uptime source exists."""
    return ["fallback", "native"] if Path(UPTIME).exists() else ["fallback"]


def helpers(mode: str) -> str:
    source = VALIDATOR.read_text(encoding="utf-8")
    block = source[source.index(BEGIN):source.index(END) + len(END)]
    return block.replace(UPTIME, ABSENT_UPTIME) if mode == "fallback" else block


def bash() -> str:
    found = shutil.which("bash")
    if found is None:
        raise SystemExit("bash not found on PATH")
    return os.path.realpath(found)


def bash_problems() -> list[str]:
    version = subprocess.run([bash(), "-c", 'echo "${BASH_VERSINFO[0]} ${BASH_VERSINFO[1]}"'],
                             capture_output=True, text=True, timeout=WATCHDOG_SECONDS).stdout.split()
    if tuple(int(part) for part in version) >= (5, 1):
        return []
    return [f"bash 5.1 or later is required on PATH for workers, found {'.'.join(version)}"]


def clean_environment(**variables: str) -> dict[str, str]:
    environment = {key: value for key, value in os.environ.items()
                   if not key.startswith("ORCHESTRAIL_")}
    environment.update(variables)
    return environment


def run_harness(root: Path, script: str, environment: dict[str, str]) -> subprocess.CompletedProcess[str]:
    path = root / f"harness-{len(list(root.glob('harness-*')))}.sh"
    path.write_text(script, encoding="utf-8")
    return subprocess.run([bash(), str(path)], env=environment, capture_output=True, text=True,
                          stdin=subprocess.DEVNULL, timeout=WATCHDOG_SECONDS, start_new_session=True)


def describe(label: str, completed: subprocess.CompletedProcess[str]) -> str:
    return (f"{label}: exit {completed.returncode}; stdout {completed.stdout.strip()[-400:]!r}; "
            f"stderr {completed.stderr.strip()[-400:]!r}")


def timings_after(stdout: str, name: str) -> list[int]:
    """Return the time_ms values printed directly after the result line of `name`."""
    lines = stdout.splitlines()
    found: list[int] = []
    for index, line in enumerate(lines[:-1]):
        match = TIMING_LINE.fullmatch(lines[index + 1])
        if line == f"[PASS] {name}" and match is not None:
            found.append(int(match.group(1)))
    return found


def slept_problems(label: str, completed: subprocess.CompletedProcess[str], name: str) -> list[str]:
    values = timings_after(completed.stdout, name)
    if len(values) != 1 or not SLEPT_MS <= values[0] <= CEILING_MS:
        return [f"{label}: expected one time_ms of {SLEPT_MS}..{CEILING_MS} after {name!r}, "
                f"found {values}; {describe('run', completed)}"]
    return []


CHECK_BODY = r'''
check first pass
sleep 1
check slept pass
'''


def scenario_check_duration(root: Path) -> list[str]:
    problems = bash_problems()
    for mode in host_modes():
        for locale in ("C", COMMA_LOCALE):
            environment = clean_environment(ORCHESTRAIL_TEST_TIMINGS="1", LC_ALL=locale)
            completed = run_harness(root, helpers(mode) + CHECK_BODY, environment)
            problems += slept_problems(f"{mode} check under {locale}", completed, "slept")
    return problems


GROUP_BODY = r'''
ACCEPTANCE_PARALLEL_GROUPS=(slow quick)
acceptance_group slow 'sleep 1; echo pass'
acceptance_group quick 'echo pass'
run_acceptance_groups
'''


def scenario_group_duration(root: Path) -> list[str]:
    problems = bash_problems()
    for mode in host_modes():
        environment = clean_environment(ORCHESTRAIL_TEST_TIMINGS="1", ORCHESTRAIL_TEST_JOBS="2")
        completed = run_harness(root, helpers(mode) + GROUP_BODY, environment)
        problems += slept_problems(f"{mode} worker group", completed, "slow")
    return problems


CLOCK_VALUES = {
    "1700000000.006500": "1700000000006",
    "1700000000,123456": "1700000000123",
    "1700000000.5": "1700000000500",
    "1700000000.05": "1700000000050",
    "1700000000": "1700000000000",
    "": "unavailable",
    "not-a-clock": "unavailable",
}
VALUES_BODY = r'''
unset EPOCHREALTIME
while IFS= read -r value; do
  EPOCHREALTIME="$value"
  RESULT_UPTIME_MS=unset
  if read_result_uptime_ms; then echo "$RESULT_UPTIME_MS"; else echo unavailable; fi
done
'''


def scenario_clock_values(root: Path) -> list[str]:
    """Read fixed fallback clock values: decimal comma, short fractions, malformed values."""
    script = helpers("fallback") + "exec < " + shlex.quote(str(root / "values")) + "\n" + VALUES_BODY
    (root / "values").write_text("".join(value + "\n" for value in CLOCK_VALUES), encoding="utf-8")
    completed = run_harness(root, script, clean_environment())
    found = completed.stdout.splitlines()
    problems = [f"clock value {value!r}: expected {expected!r}, found {actual!r}"
                for (value, expected), actual in zip(CLOCK_VALUES.items(), found) if actual != expected]
    if len(found) != len(CLOCK_VALUES) or completed.stderr:
        problems.append(describe("clock values", completed))
    return problems


DISABLED_CASES = {"unset": None, "zero": "0", "word": "yes", "empty": ""}


def disabled_problems(root: Path, mode: str, prefix: str) -> list[str]:
    problems: list[str] = []
    for label, value in DISABLED_CASES.items():
        variables = {} if value is None else {"ORCHESTRAIL_TEST_TIMINGS": value}
        completed = run_harness(root, prefix + helpers(mode) + CHECK_BODY, clean_environment(**variables))
        if completed.stdout != "[PASS] first\n[PASS] slept\n" or completed.stderr:
            problems.append(describe(f"{mode} timings {label}", completed))
    return problems


def scenario_disabled(root: Path) -> list[str]:
    """No time_ms line unless timings are requested and a clock can be read."""
    problems: list[str] = []
    for mode in host_modes():
        problems += disabled_problems(root, mode, "")
    completed = run_harness(root, "unset EPOCHREALTIME\n" + helpers("fallback") + CHECK_BODY,
                            clean_environment(ORCHESTRAIL_TEST_TIMINGS="1"))
    if completed.stdout != "[PASS] first\n[PASS] slept\n" or completed.stderr:
        problems.append(describe("timings requested without any clock", completed))
    return problems


SCENARIOS: dict[str, Callable[[Path], list[str]]] = {
    "result-duration": scenario_check_duration,
    "group-duration": scenario_group_duration,
    "clock-values": scenario_clock_values,
    "disabled": scenario_disabled,
}


def main(argv: list[str]) -> int:
    if len(argv) != 1 or argv[0] not in SCENARIOS:
        print(f"usage: result-timing.py {{{','.join(SCENARIOS)}}}", file=sys.stderr)
        return 2
    root = Path(os.path.realpath(tempfile.mkdtemp(prefix="result timing ")))
    try:
        problems = SCENARIOS[argv[0]](root)
    finally:
        shutil.rmtree(root, ignore_errors=True)
    for problem in problems:
        print(problem)
    return 1 if problems else 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
