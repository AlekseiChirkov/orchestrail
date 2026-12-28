#!/usr/bin/env python3
"""Engine of the repository test runner, launched by scripts/run-tests.sh.

Loads and validates the test-set definition scripts/test-set.json (schema version 1),
lists its units, checks that every tracked suite is accounted for by the definition, and
runs the units.

A definition problem is reported as one stderr line naming the file, the JSON path of
the first violation and the rule:
    ERROR: scripts/test-set.json: <JSON path>: <rule>: <detail>
and exits 2 before any unit starts.

`--static-inventory` prints, as one JSON array of `{path, identity, skip_markers}` in path
and then source order, every `test_*` method defined in a module-level class that derives
from an attribute of a module object (such as `unittest.TestCase`) or from such a class of
the same file. It parses with `ast` and never imports or runs a test file: the `.py` unit
sources, every tracked top-level tests/*.py and, in every tracked top-level tests/*.sh,
each quoted here-document whose body contains `import unittest`; files under
tests/fixtures/, tests/golden/ and tests/expected/ are skipped. Identities are
`<path>::<Class>.<method>`, or `<path>#<label>.<n>::<Class>.<method>` for the n-th
here-document with that delimiter label. Skip markers count the method's and its class's
decorators calling or naming `unittest.skip`, `skipIf`, `skipUnless` or `expectedFailure`
(directly or through a module-level name bound to such a call) and the method's
`self.skipTest(` calls. A source that cannot be read or parsed exits 3 with an `ERROR:`
line naming it. Like `--list`, it takes no lock.

A test run (no `--list`) first checks the platform, the run interpreter
(ORCHESTRAIL_TEST_PYTHON, an absolute path, else `python3` on PATH), pytest when a unit
requires it and every unit source, then takes the per-worktree lock
`<git dir>/orchestrail-run-tests.lock`. The job count is `--jobs N`, else
ORCHESTRAIL_TEST_JOBS, else the usable CPUs; a given value must match `^[1-9][0-9]*$` (else
exit 2 naming its source), values above 64 count as 64, and `--sequential` with `--jobs`
above 1 is a usage error. With `--sequential` or one job the units run one at a time in
test-set order without shards. Otherwise they run concurrently: whenever the running units
leave room, the runner starts the waiting item with the largest `expected_seconds` (ties in
test-set order, then shard index) that is admissible: its effective slots `min(slots, jobs)`
fit the free slots, no exclusive unit runs and it is not exclusive itself, it shares no
resource token with a running unit, and the running units' `memory_mib` plus its own stays
within 80 % of MemAvailable at start; an item is always admissible when nothing runs. A
unittest unit with `shards: N` above 1 runs as N items `<id>.<k>`, each the bootstrap with
`--shard k/N` and the unit's slots, memory and timeout; the unit's records are the union of
its shards', its duration spans its first shard's start to its last shard's end, its CPU
times are the sums of its shards' and its peak memory is the largest per-sample sum over
its shards. Every item runs from the repository root with its stdout and stderr in
`<run dir>/logs/<item>.out` and `.err` and the run directory's `bin/` first on PATH; a
unittest unit runs through scripts/run_tests_unit.py, and the validator unit receives
ORCHESTRAIL_TEST_RESULTS, ORCHESTRAIL_TEST_TIMINGS=1 and ORCHESTRAIL_TEST_JOBS=<its
effective slots>. It writes `<run dir>/report.json`, prints `start <item>` and
`done <item> <status> <seconds>s` to stderr in event order and only the result block to
stdout. The run directory is `--report-dir` or a new `${TMPDIR:-/tmp}/orchestrail-tests.*`,
removed after a passing run unless `--keep`.

The runner owns the processes it starts. It makes itself a child subreaper and starts each
item in a new session with ORCHESTRAIL_TEST_UNIT=<run id>/<item> and a private
TMPDIR, TMP and TEMP `<run dir>/tmp/<item>`, removed when the item ends. A unit with
`isolation.home: private` also gets private HOME and XDG directories, an empty git global
file, GIT_CONFIG_NOSYSTEM=1 and the caller's hygiene pattern path when that file exists.
A process belongs to a unit when it is the unit's root process, its initial environment
holds the unit's marker, or it descends from such a process. When a unit ends, the runner
stops (TERM, then KILL after 2 s) its remaining processes; when the last unit ends, it
stops every other process it adopted; it counts both as leaked processes and warns about
them on stderr. A unit running longer than its `timeout_seconds` is stopped with status
`timeout`. SIGINT or SIGTERM starts no further item and stops every running item and every
other owned process in one wave, counting only the latter as leaked, marks the running
units `interrupted` and the unstarted ones `not-run`, writes the report and exits 130 or
143. While an item runs, the sum of VmRSS over its processes is sampled once per second.

The run's wall time (CLOCK_MONOTONIC) and boot time (CLOCK_BOOTTIME) are taken from the
engine's first statement until every unit is reaped, with three decimals; the recorded boot
time is the wall time plus the rounded non-negative gap between the two intervals, and the
suspend check uses the unrounded gap. At start the runner records the host: CPU model, usable CPUs (the affinity reduced to the rounded-up
cgroup v2 `cpu.max` quota), memory, load, kernel, the processes of other suites
(validator, golden suite, check suites, test runners that are neither the runner, its
ancestors, its descendants nor holders of this run's marker), whether the host is a
reference host and quiet, and whether no `__pycache__` exists below the checkout. While
units run it counts other suites' processes once per second; any makes the host busy.
The test conditions of scripts/test-conditions.json, when present, are validated (a
violation exits 2 like a definition error) and evaluated at start, each from the
repository root in the unit environment with its own temporary directory: exit 0 true,
1 false, anything else or more than 10 s `unknown`. The ceiling verdict takes the first
matching reason (interrupted, sequential fallback, partial selection, jobs override,
host below the reference, suspended) or else compares the wall time with 900 and 810 s;
`CEILING EXCEEDED`, `CEILING WARNING` and `CEILING MARGIN` lines go to stderr, and a
sequential fallback prints its banner before the first unit and after the summary.

Coverage baseline (scripts/test-coverage-baseline.json, schema version 1):
`--write-baseline REPORT OUTPUT` writes it from a report of a sequential full run of the clean
HEAD in which every unit passed and every condition of scripts/test-conditions.json is true or
false: units, runtime records, validator group counts, revision, interpreter version and
conditions from the report, the static inventory of the current tree and empty approved
changes. It refuses with exit 2 and writes nothing otherwise, and never overwrites OUTPUT.
With `--previous BASELINE` it copies that baseline's approved changes and refuses with
exit 1, naming each item on stderr, when the new baseline loses a unit, a runtime or static
identity, a group's run count, a pass or a skip count or marker without a matching change.
`--compare-coverage BASELINE REPORT` prints one `<unit> <identity> <kind>` line per
violation (missing, not-pass, newly-skipped, unit-missing, fewer-run, more-skipped,
counts-unavailable, static-missing, more-skip-markers) and one stderr line
`relaxed condition: <name>` per condition whose value differs from the baseline's
(`unknown` always differs); such a condition lets its conditional identities be skipped and
its groups skip up to the sum of their `max_extra_skips` more tests. An approved change
counts only when complete and approved by its permitted approver (reduced-scale evidence
must be tracked); a rename or injected clock counts only when every replacement passes
without more skip markers, and a unit removal covers the unit's identities and groups; an
invalid baseline, report or change exits 2 naming the file and its JSON path. An uninterrupted
full run (no `--only`) compares against the baseline when present, records `coverage_comparison`, prints
`COVERAGE` lines and exits 6 when every unit passed and a violation exists.
`baseline_history_violations(root)` checks the current baseline against every version
reachable from HEAD, both sides of every merge included, with read-only git. None of these
commands takes the lock.

Exit codes: 0 every unit passed, 1 a unit did not pass, 2 usage or definition error,
3 environment precondition failed (including an unusable lock or report file, or a test
source the static inventory cannot read or parse),
4 every unit passed and the ceiling was exceeded on a quiet reference host,
5 another test run of the checkout holds the lock, 6 every unit passed and a coverage
violation exists, 130/143 interrupted by SIGINT/SIGTERM. An automatic comparison
error prints `ERROR: coverage not compared` and replaces exit 0 or 4 with 2.
Python 3.11+ standard library only.
"""

from __future__ import annotations

import argparse
import ast
from collections.abc import Callable, Iterable, Sequence
import contextlib
import ctypes
from datetime import date, datetime, timezone
import fcntl
import hashlib
import importlib.util
import json
import math
import os
from pathlib import Path
import re
import shlex
import shutil
import signal
import subprocess
import sys
import tempfile
import threading
import time
from types import ModuleType
from typing import Any, NoReturn
import uuid


ROOT = Path(__file__).resolve().parents[1]
DEFINITION = "scripts/test-set.json"
CONDITIONS = "scripts/test-conditions.json"
VALIDATOR_SOURCE = "scripts/validate-contracts.sh"
GOLDEN_SUITE = "tests/golden-runs.py"
BOOTSTRAP = "scripts/run_tests_unit.py"
EXIT_UNIT_FAILED = 1
EXIT_USAGE = 2
EXIT_PRECONDITION = 3
EXIT_CEILING = 4
EXIT_LOCKED = 5
EXIT_COVERAGE = 6

LOCK_NAME = "orchestrail-run-tests.lock"
RESULTS_NAME = "validator-results.bin"
MINIMUM_PYTHON = (3, 11)
PROBE_TIMEOUT_SECONDS = 60
EXCERPT_LINES = 60
SEQUENTIAL_JOBS = 1
MAX_JOBS = 64
JOBS_VARIABLE = "ORCHESTRAIL_TEST_JOBS"
JOBS_PATTERN = re.compile(r"[1-9][0-9]*")
MEMORY_ADMISSION_SHARE = 0.8
# A sharded unit takes the first of these that any of its shards has; a unit some of whose
# shards never started because of a stop signal is interrupted.
SHARD_STATUS_ORDER = ("interrupted", "timeout", "error", "missing-dependency", "fail")
SEQUENTIAL_BANNER = "CEILING NOT ENFORCED: sequential fallback"
SUSPEND_TOLERANCE_SECONDS = 1.0
PROC_ROOT = Path("/proc")
CGROUP_ROOT = Path("/sys/fs/cgroup")
CONDITION_TIMEOUT_SECONDS = 10.0
CONDITION_NAME = re.compile(r"[a-z0-9-]{1,48}")
CONDITIONS_TOP_KEYS = ("schema_version", "condition_definitions", "conditional")
CONDITION_KEYS = ("name", "argv", "home", "description")
CONDITIONAL_KEYS = ("unit", "identity", "group", "condition", "max_extra_skips")
BASELINE = "scripts/test-coverage-baseline.json"
BASELINE_KEYS = ("schema_version", "revision", "interpreter_version", "units", "runtime", "validator_groups",
                 "static", "environment", "approved_changes")
RUNTIME_KEYS = ("unit", "identity", "outcome")
BASELINE_GROUP_KEYS = ("name", "inner_ran", "inner_skipped")
STATIC_KEYS = ("path", "identity", "skip_markers")
APPROVED_KEYS = ("unit", "identity", "kind", "replacements", "reason", "evidence", "approved_by", "approved_on",
                 "approval_reference")
OWNER_KINDS = ("removed", "skipped", "count-reduced", "unit-removed")
REVIEW_KINDS = ("renamed", "clock-injected")
CHANGE_KINDS = (*OWNER_KINDS, "reduced-scale", *REVIEW_KINDS)
APPROVERS = ("owner", "independent-review")
OUTCOMES = ("pass", "fail", "error", "skip")
OUTCOME_RANK = {"pass": 0, "skip": 1, "fail": 2, "error": 3}
DATE_PATTERN = re.compile(r"\d{4}-\d{2}-\d{2}")
REVISION_PATTERN = re.compile(r"[0-9a-f]{40}")
HISTORY_UNAVAILABLE = "baseline history unavailable"
REPORT_KEY_ORDER = (
    "schema_version", "run_id", "mode", "selection", "jobs", "jobs_source", "revision", "host", "interpreter",
    "tools", "started_at", "ended_at", "wall_seconds", "boottime_seconds", "ceiling", "units", "validator_groups",
    "coverage", "coverage_comparison", "leaked_processes", "exit_code",
)
# A process of another suite: its command line names one of these.
SUITE_PROGRAMS = (b"validate-contracts.sh", b"golden-runs.py", b"scripts/check-", b"run-tests.py")
COUNT_KEYS = ("ran", "skipped", "failures", "errors")
RESULT_OUTCOMES = {"PASS": "pass", "FAIL": "fail", "SKIP": "skip"}
RESULT_PREFIXES = ("[PASS] ", "[FAIL] ", "[SKIP] ")
TIME_LINE = re.compile(r"  time_ms=(\d+)")
RAN_LINE = re.compile(r"^Ran (\d+) tests? in ")
SUMMARY_LINE = re.compile(r"^(?:OK|FAILED)\b")
SKIPPED_FIELD = re.compile(r"skipped=(\d+)")
SKIP_DECORATORS = frozenset({"skip", "skipIf", "skipUnless", "expectedFailure"})
STATIC_EXCLUDED = ("tests/fixtures/", "tests/golden/", "tests/expected/")
HERE_DOCUMENT = re.compile(
    r"(?<!<)<<(?!<)(-?)[ \t]*(?:'([^'\n]+)'|\"([^\"\n]+)\"|\\([A-Za-z_]\w*)|([A-Za-z_]\w*))"
)
PYTEST_PROVISIONING = (
    "Provision it with python3 -m venv <dir> && <dir>/bin/pip install pytest\n"
    "Without ensurepip, use pip from a separate environment: python3 -m venv --without-pip <dir> "
    "&& <other-dir>/bin/pip --python <dir>/bin/python install pytest\n"
    "Set ORCHESTRAIL_TEST_PYTHON to the absolute path of <dir>/bin/python."
)
UNIT_MARKER = "ORCHESTRAIL_TEST_UNIT"
HYGIENE_VARIABLE = "ORCHESTRAIL_HYGIENE_DENYLIST"
HYGIENE_FILE = ("orchestrail", "hygiene-patterns.txt")
PRIVATE_XDG = {
    "XDG_CONFIG_HOME": ".config", "XDG_CACHE_HOME": ".cache",
    "XDG_DATA_HOME": ".local/share", "XDG_STATE_HOME": ".local/state",
}
STOP_GRACE_SECONDS = 2.0
KILL_WAIT_SECONDS = 5.0
SAMPLE_INTERVAL_SECONDS = 1.0
POLL_SECONDS = 0.05
ENDED_STATES = ("Z", "X", "x")
STOP_SIGNALS = (signal.SIGINT, signal.SIGTERM)
PR_SET_CHILD_SUBREAPER = 36
PR_GET_CHILD_SUBREAPER = 37
# Printed by the run interpreter as one JSON line; any `-c` prelude a wrapper adds runs first.
INTERPRETER_PROBE = (
    "import json, sys\n"
    "try:\n"
    "    import pytest\n"
    "    pytest_version = str(getattr(pytest, '__version__', 'unknown'))\n"
    "except Exception:\n"
    "    pytest_version = None\n"
    "print(json.dumps({'executable': sys.executable, 'version': sys.version,\n"
    "                  'version_info': list(sys.version_info[:3]), 'pytest_version': pytest_version}))\n"
)

ID_PATTERN = re.compile(r"[a-z0-9][a-z0-9-]{0,47}")
RESOURCE_PATTERN = re.compile(r"[a-z0-9:._/-]{1,64}")
REFERENCE_RUN = re.compile(r"[A-Za-z0-9_.-]+")
KEY_PATTERN = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")

TOP_LEVEL_KEYS = (
    "schema_version", "ceiling_seconds", "warning_seconds", "reference_host",
    "quiet_host", "units", "excluded",
)
REFERENCE_HOST = {"min_usable_cpus": 8, "min_mem_total_mib": 14336}
QUIET_HOST = {"max_loadavg_1m": 1.0, "min_mem_available_mib": 6144}
UNIT_REQUIRED_KEYS = (
    "id", "kind", "source", "argv", "requires", "memory_mib", "expected_seconds",
    "timeout_seconds",
)
UNIT_DEFAULTS: dict[str, Any] = {
    "success_exit_codes": [0],
    "slots": 1,
    "exclusive": False,
    "resources": [],
    "shards": 1,
    "isolation": {"home": "inherit"},
    "provisional": False,
}
UNIT_KEYS = (
    "id", "kind", "source", "argv", "requires", "success_exit_codes", "slots", "exclusive",
    "resources", "memory_mib", "expected_seconds", "timeout_seconds", "shards",
    "isolation", "provisional",
)
KINDS = ("validator", "unittest", "check")
PROGRAMS = ("bash", "{python}")
PYTHON = "{python}"
HOME_MODES = ("inherit", "private")
EXCLUSION_KEYS = ("path", "reason")


class DefinitionError(Exception):
    """The first violation of the test-set definition, or of another tracked file it names."""

    def __init__(self, path: str, rule: str, detail: str, source: str = DEFINITION) -> None:
        super().__init__(f"{source}: {path}: {rule}: {detail}")
        self.path = path
        self.rule = rule
        self.detail = detail
        self.source = source


def member(path: str, key: str) -> str:
    """Return the JSON path of an object member."""
    if KEY_PATTERN.fullmatch(key):
        return f"{path}.{key}"
    return f"{path}[{json.dumps(key, ensure_ascii=False)}]"


def is_integer(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def is_number(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def require_object(value: Any, path: str) -> dict[str, Any]:
    if not isinstance(value, dict):
        raise DefinitionError(path, "type", "expected an object")
    return value


def require_array(value: Any, path: str) -> list[Any]:
    if not isinstance(value, list):
        raise DefinitionError(path, "type", "expected an array")
    return value


def require_string(value: Any, path: str) -> str:
    if not isinstance(value, str):
        raise DefinitionError(path, "type", "expected a string")
    return value


def require_boolean(value: Any, path: str) -> bool:
    if not isinstance(value, bool):
        raise DefinitionError(path, "type", "expected a boolean")
    return value


def require_integer(value: Any, path: str, minimum: int, maximum: int | None = None) -> int:
    if not is_integer(value):
        raise DefinitionError(path, "type", "expected an integer")
    if value < minimum or (maximum is not None and value > maximum):
        bound = f"between {minimum} and {maximum}" if maximum is not None else f"at least {minimum}"
        raise DefinitionError(path, "range", f"{value} is not {bound}")
    return value


def check_keys(value: dict[str, Any], path: str, allowed: Sequence[str],
               required: Sequence[str]) -> None:
    """Reject the first unknown key, then the first missing required key."""
    for key in value:
        if key not in allowed:
            raise DefinitionError(member(path, key), "unknown-key", "not part of schema version 1")
    for key in required:
        if key not in value:
            raise DefinitionError(member(path, key), "required-key", "missing")


def check_constant(value: Any, path: str, expected: Any) -> None:
    valid = is_number(value) if isinstance(expected, float) else is_integer(value)
    if not valid:
        raise DefinitionError(path, "type", f"expected {type(expected).__name__}")
    if value != expected:
        raise DefinitionError(path, "const", f"must be {expected}")


def check_constant_object(value: Any, path: str, expected: dict[str, Any]) -> None:
    obj = require_object(value, path)
    check_keys(obj, path, tuple(expected), tuple(expected))
    for key, constant in expected.items():
        check_constant(obj[key], member(path, key), constant)


def check_repository_path(value: Any, path: str, tracked: frozenset[str]) -> str:
    text = require_string(value, path)
    parts = text.split("/")
    if not text or text.startswith("/") or any(part in ("", ".", "..") for part in parts):
        raise DefinitionError(path, "repository-path", f"{text!r} is not a repository-relative path")
    if text not in tracked:
        raise DefinitionError(path, "untracked", f"{text} is not a tracked file")
    return text


def check_argv(unit: dict[str, Any], path: str, kind: str, source: str) -> None:
    argv_path = member(path, "argv")
    argv = require_array(unit["argv"], argv_path)
    if not argv:
        raise DefinitionError(argv_path, "non-empty", "argv has no element")
    for index, element in enumerate(argv):
        require_string(element, f"{argv_path}[{index}]")
    if argv[0] not in PROGRAMS:
        raise DefinitionError(f"{argv_path}[0]", "argv-program", "element 0 must be bash or {python}")
    for index, element in enumerate(argv[1:], start=1):
        if element == PYTHON:
            raise DefinitionError(f"{argv_path}[{index}]", "python-first-only",
                                  "{python} may appear only as element 0")
    if source not in argv:
        raise DefinitionError(member(path, "source"), "source-in-argv", f"{source} is not an argv element")
    if kind == "unittest":
        if argv[0] != PYTHON:
            raise DefinitionError(f"{argv_path}[0]", "unittest-python", "a unittest unit starts with {python}")
        for index in range(1, argv.index(source)):
            if not argv[index].startswith("-"):
                raise DefinitionError(f"{argv_path}[{index}]", "interpreter-flags",
                                      "only interpreter flags may precede the source")


def check_unit(value: Any, path: str, tracked: frozenset[str], seen_ids: set[str],
               seen_sources: set[str], validator_seen: bool) -> bool:
    """Validate one unit; return whether it is the validator unit."""
    unit = require_object(value, path)
    check_keys(unit, path, UNIT_KEYS, UNIT_REQUIRED_KEYS)

    unit_id = require_string(unit["id"], member(path, "id"))
    if not ID_PATTERN.fullmatch(unit_id):
        raise DefinitionError(member(path, "id"), "id-pattern", f"{unit_id!r} does not match {ID_PATTERN.pattern}")
    if unit_id in seen_ids:
        raise DefinitionError(member(path, "id"), "duplicate-id", f"{unit_id} is already used")
    seen_ids.add(unit_id)

    kind = require_string(unit["kind"], member(path, "kind"))
    if kind not in KINDS:
        raise DefinitionError(member(path, "kind"), "enum", f"{kind!r} is not one of {', '.join(KINDS)}")
    is_validator = kind == "validator"
    if is_validator and validator_seen:
        raise DefinitionError(member(path, "kind"), "single-validator", "a second validator unit")

    source = check_repository_path(unit["source"], member(path, "source"), tracked)
    if source in seen_sources:
        raise DefinitionError(member(path, "source"), "duplicate-source", f"{source} is already a unit source")
    seen_sources.add(source)

    check_argv(unit, path, kind, source)

    requires = require_array(unit["requires"], member(path, "requires"))
    if requires not in ([], ["pytest"]):
        raise DefinitionError(member(path, "requires"), "enum", 'must be [] or ["pytest"]')

    if "success_exit_codes" in unit:
        codes_path = member(path, "success_exit_codes")
        codes = require_array(unit["success_exit_codes"], codes_path)
        if not codes:
            raise DefinitionError(codes_path, "non-empty", "at least one exit code is required")
        for index, code in enumerate(codes):
            require_integer(code, f"{codes_path}[{index}]", 0, 255)

    if "slots" in unit:
        require_integer(unit["slots"], member(path, "slots"), 1, 64)
    if "exclusive" in unit:
        require_boolean(unit["exclusive"], member(path, "exclusive"))
    if "resources" in unit:
        check_resources(unit["resources"], member(path, "resources"))

    require_integer(unit["memory_mib"], member(path, "memory_mib"), 64)
    expected = require_integer(unit["expected_seconds"], member(path, "expected_seconds"), 1)
    timeout_path = member(path, "timeout_seconds")
    timeout = require_integer(unit["timeout_seconds"], timeout_path, 1, 3600)
    if timeout < 2 * expected:
        raise DefinitionError(timeout_path, "timeout-below-twice-expected",
                              f"{timeout} is below twice expected_seconds ({2 * expected})")

    if "shards" in unit:
        shards_path = member(path, "shards")
        shards = require_integer(unit["shards"], shards_path, 1, 16)
        if shards > 1 and kind != "unittest":
            raise DefinitionError(shards_path, "shards-unittest-only", "only a unittest unit may have shards")

    if "isolation" in unit:
        isolation_path = member(path, "isolation")
        isolation = require_object(unit["isolation"], isolation_path)
        check_keys(isolation, isolation_path, ("home",), ())
        if "home" in isolation:
            home = require_string(isolation["home"], member(isolation_path, "home"))
            if home not in HOME_MODES:
                raise DefinitionError(member(isolation_path, "home"), "enum", "must be inherit or private")

    if "provisional" in unit:
        require_boolean(unit["provisional"], member(path, "provisional"))
    return is_validator


def check_resources(value: Any, path: str) -> None:
    resources = require_array(value, path)
    seen: set[str] = set()
    for index, resource in enumerate(resources):
        item_path = f"{path}[{index}]"
        text = require_string(resource, item_path)
        if not RESOURCE_PATTERN.fullmatch(text):
            raise DefinitionError(item_path, "resource-pattern", f"{text!r} does not match {RESOURCE_PATTERN.pattern}")
        if text in seen:
            raise DefinitionError(item_path, "duplicate-resource", f"{text} is listed twice")
        seen.add(text)


def check_exclusions(value: Any, path: str, tracked: frozenset[str]) -> None:
    exclusions = require_array(value, path)
    seen: set[str] = set()
    for index, entry in enumerate(exclusions):
        entry_path = f"{path}[{index}]"
        exclusion = require_object(entry, entry_path)
        check_keys(exclusion, entry_path, EXCLUSION_KEYS, EXCLUSION_KEYS)
        excluded = check_repository_path(exclusion["path"], member(entry_path, "path"), tracked)
        if excluded in seen:
            raise DefinitionError(member(entry_path, "path"), "duplicate-path", f"{excluded} is excluded twice")
        seen.add(excluded)
        reason = require_string(exclusion["reason"], member(entry_path, "reason"))
        if not reason.strip():
            raise DefinitionError(member(entry_path, "reason"), "non-empty", "a reason is required")


def validate_definition(definition: Any, tracked: frozenset[str]) -> dict[str, Any]:
    """Return the definition when it satisfies schema version 1; raise on the first violation."""
    top = require_object(definition, "$")
    check_keys(top, "$", TOP_LEVEL_KEYS, TOP_LEVEL_KEYS)
    check_constant(top["schema_version"], "$.schema_version", 1)
    check_constant(top["ceiling_seconds"], "$.ceiling_seconds", 900)
    check_constant(top["warning_seconds"], "$.warning_seconds", 810)
    check_constant_object(top["reference_host"], "$.reference_host", REFERENCE_HOST)
    check_constant_object(top["quiet_host"], "$.quiet_host", QUIET_HOST)

    units = require_array(top["units"], "$.units")
    if not units:
        raise DefinitionError("$.units", "non-empty", "at least one unit is required")
    seen_ids: set[str] = set()
    seen_sources: set[str] = set()
    validator_seen = False
    for index, unit in enumerate(units):
        if check_unit(unit, f"$.units[{index}]", tracked, seen_ids, seen_sources, validator_seen):
            validator_seen = True
    if not validator_seen:
        raise DefinitionError("$.units", "single-validator", "no unit has kind validator")

    check_exclusions(top["excluded"], "$.excluded", tracked)
    return top


def reject_duplicate_keys(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise DefinitionError("$", "duplicate-key", f"key {key!r} appears twice in one object")
        result[key] = value
    return result


def reject_constant(name: str) -> NoReturn:
    raise DefinitionError("$", "invalid-json", f"{name} is not valid JSON")


def read_definition(root: Path, relative: str = DEFINITION) -> Any:
    """Read and parse the definition file, or another JSON file of the same rules, under root."""
    path = root / relative
    try:
        data = path.read_bytes()
    except FileNotFoundError:
        raise DefinitionError("$", "file-missing", "the file does not exist") from None
    except OSError as error:
        raise DefinitionError("$", "unreadable", error.strerror or str(error)) from None
    try:
        text = data.decode("utf-8")
        return json.loads(text, object_pairs_hook=reject_duplicate_keys, parse_constant=reject_constant)
    except UnicodeDecodeError as error:
        raise DefinitionError("$", "invalid-json", f"not UTF-8 at byte {error.start}") from None
    except json.JSONDecodeError as error:
        raise DefinitionError("$", "invalid-json", f"{error.msg} at line {error.lineno} column {error.colno}") from None


def tracked_files(root: Path) -> frozenset[str]:
    """Return the repository-relative paths git tracks under root."""
    environment = dict(os.environ, GIT_OPTIONAL_LOCKS="0")
    try:
        completed = subprocess.run(
            ["git", "-C", str(root), "ls-files", "-z"], env=environment,
            stdin=subprocess.DEVNULL, capture_output=True, check=False,
        )
    except OSError as error:
        raise DefinitionError("$", "untracked", f"git is unavailable: {error}") from None
    if completed.returncode != 0:
        detail = completed.stderr.decode("utf-8", "replace").strip() or "git ls-files failed"
        raise DefinitionError("$", "untracked", detail)
    return frozenset(
        entry.decode("utf-8", "surrogateescape") for entry in completed.stdout.split(b"\0") if entry
    )


def load_definition(root: Path) -> tuple[dict[str, Any], frozenset[str]]:
    """Read and validate the definition under root; return it with the tracked paths."""
    definition = read_definition(root)
    tracked = tracked_files(root)
    return validate_definition(definition, tracked), tracked


def check_condition_definition(value: Any, path: str, seen: set[str]) -> dict[str, Any]:
    entry = require_object(value, path)
    check_keys(entry, path, CONDITION_KEYS, CONDITION_KEYS)
    name = require_string(entry["name"], member(path, "name"))
    if not CONDITION_NAME.fullmatch(name):
        raise DefinitionError(member(path, "name"), "name-pattern", f"{name!r} does not match {CONDITION_NAME.pattern}")
    if name in seen:
        raise DefinitionError(member(path, "name"), "duplicate-name", f"{name} is already defined")
    seen.add(name)
    argv_path = member(path, "argv")
    argv = require_array(entry["argv"], argv_path)
    if not argv:
        raise DefinitionError(argv_path, "non-empty", "at least the program is required")
    for index, element in enumerate(argv):
        require_string(element, f"{argv_path}[{index}]")
    home = require_string(entry["home"], member(path, "home"))
    if home not in HOME_MODES:
        raise DefinitionError(member(path, "home"), "enum", "must be inherit or private")
    if not require_string(entry["description"], member(path, "description")).strip():
        raise DefinitionError(member(path, "description"), "non-empty", "a description is required")
    return entry


def check_conditional(value: Any, path: str, names: set[str]) -> None:
    entry = require_object(value, path)
    check_keys(entry, path, CONDITIONAL_KEYS, CONDITIONAL_KEYS)
    unit_id = require_string(entry["unit"], member(path, "unit"))
    if not ID_PATTERN.fullmatch(unit_id):
        raise DefinitionError(member(path, "unit"), "id-pattern", f"{unit_id!r} does not match {ID_PATTERN.pattern}")
    named = [key for key in ("identity", "group") if isinstance(entry[key], str) and entry[key]]
    for key in ("identity", "group"):
        if entry[key] is not None and key not in named:
            raise DefinitionError(member(path, key), "type", "expected a non-empty string or null")
    if len(named) != 1:
        raise DefinitionError(path, "identity-or-group", "exactly one of identity and group is a string")
    condition = require_string(entry["condition"], member(path, "condition"))
    if condition not in names:
        raise DefinitionError(member(path, "condition"), "undefined-condition", f"{condition} is not defined")
    require_integer(entry["max_extra_skips"], member(path, "max_extra_skips"), 0)


def validate_conditions(document: Any) -> list[dict[str, Any]]:
    """Return the condition definitions of a valid conditions file; raise on the first violation."""
    top = require_object(document, "$")
    check_keys(top, "$", CONDITIONS_TOP_KEYS, CONDITIONS_TOP_KEYS)
    check_constant(top["schema_version"], "$.schema_version", 1)
    seen: set[str] = set()
    definitions = [
        check_condition_definition(entry, f"$.condition_definitions[{index}]", seen)
        for index, entry in enumerate(require_array(top["condition_definitions"], "$.condition_definitions"))
    ]
    for index, entry in enumerate(require_array(top["conditional"], "$.conditional")):
        check_conditional(entry, f"$.conditional[{index}]", seen)
    return definitions


def read_condition_file(root: Path) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Return the condition definitions and conditional entries under root; no file means none."""
    if not (root / CONDITIONS).exists():
        return [], []
    try:
        document = read_definition(root, CONDITIONS)
        return validate_conditions(document), list(document["conditional"])
    except DefinitionError as error:
        raise DefinitionError(error.path, error.rule, error.detail, CONDITIONS) from None


def read_conditions(root: Path) -> list[dict[str, Any]]:
    """Read the test conditions under root; no file means no condition."""
    return read_condition_file(root)[0]


def unit_value(unit: dict[str, Any], key: str) -> Any:
    return unit.get(key, UNIT_DEFAULTS.get(key))


def list_lines(definition: dict[str, Any]) -> list[str]:
    """Return one `id kind expected_seconds slots shards` line per unit."""
    return [
        " ".join((
            unit["id"], unit["kind"], str(unit["expected_seconds"]),
            str(unit_value(unit, "slots")), str(unit_value(unit, "shards")),
        ))
        for unit in definition["units"]
    ]


def referenced_names(text: str, names: frozenset[str]) -> set[str]:
    """Return the names that text references by delimited basename."""
    found: set[str] = set()
    for match in REFERENCE_RUN.finditer(text):
        run = match.group()
        ends = [index for index, character in enumerate(run) if character == "."]
        for end in (*ends, len(run)):
            candidate = run[:end]
            if candidate in names:
                found.add(candidate)
    return found


def read_text(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return ""


def reachable_test_files(root: Path, starts: Iterable[str], candidates: Iterable[str]) -> set[str]:
    """Return the candidates reachable by basename reference from the start files."""
    by_name: dict[str, list[str]] = {}
    for candidate in candidates:
        by_name.setdefault(Path(candidate).name, []).append(candidate)
    names = frozenset(by_name)
    reached: set[str] = set()
    pending = list(dict.fromkeys(starts))
    visited: set[str] = set()
    while pending:
        current = pending.pop()
        if current in visited:
            continue
        visited.add(current)
        for name in referenced_names(read_text(root / current), names):
            for path in by_name[name]:
                if path not in reached:
                    reached.add(path)
                    pending.append(path)
    return reached


def is_check_suite(path: str) -> bool:
    directory, _, name = path.rpartition("/")
    return directory == "scripts" and name.startswith("check-") and name.endswith((".py", ".sh"))


def is_top_level_test_file(path: str) -> bool:
    directory, _, name = path.rpartition("/")
    return directory == "tests" and name.endswith((".py", ".sh"))


def completeness_violations(root: Path) -> list[str]:
    """Name every tracked suite the definition does not account for.

    A tracked scripts/check-*.py, scripts/check-*.sh or tests/golden-runs.py must be a
    unit source or an excluded path. A tracked top-level tests/*.py or tests/*.sh must be
    a unit source, an excluded path, or reachable by basename reference from
    scripts/validate-contracts.sh or a unit source through a chain of such references.
    """
    root = Path(root)
    try:
        definition, tracked = load_definition(root)
    except DefinitionError as error:
        return [str(error)]
    sources = [unit["source"] for unit in definition["units"]]
    accounted = set(sources) | {entry["path"] for entry in definition["excluded"]}

    violations: list[str] = []
    suites = sorted(path for path in tracked if is_check_suite(path) or path == GOLDEN_SUITE)
    for path in suites:
        if path not in accounted:
            violations.append(f"{path}: neither a unit source nor an excluded path")

    test_files = sorted(
        path for path in tracked
        if is_top_level_test_file(path) and path != GOLDEN_SUITE and path not in accounted
    )
    starts = [path for path in (VALIDATOR_SOURCE, *sources) if path in tracked]
    reached = reachable_test_files(root, starts, test_files)
    for path in test_files:
        if path not in reached:
            violations.append(
                f"{path}: neither a unit source, an excluded path nor referenced from "
                f"{VALIDATOR_SOURCE} or a unit source"
            )
    return violations


class InventoryError(Exception):
    """A scanned test source that cannot be read or parsed."""


def here_documents(text: str) -> list[tuple[str, bool, int, str]]:
    """Return every here-document of a shell text as (label, quoted, first body line, body).

    Operators are looked for only on lines outside here-document bodies; the bodies of
    the operators on one line follow that line in order, each ending at the line that
    equals its delimiter (after leading tabs for `<<-`) or at the end of the text.
    """
    lines = text.splitlines()
    documents: list[tuple[str, bool, int, str]] = []
    index = 0
    while index < len(lines):
        line = lines[index]
        index += 1
        if line.lstrip().startswith("#"):
            continue
        for match in HERE_DOCUMENT.finditer(line):
            strip_tabs = bool(match.group(1))
            quoted_label = match.group(2) or match.group(3) or match.group(4)
            label = quoted_label or match.group(5)
            first = index + 1
            body: list[str] = []
            while index < len(lines):
                current = lines[index]
                index += 1
                if (current.lstrip("\t") if strip_tabs else current) == label:
                    break
                body.append(current.lstrip("\t") if strip_tabs else current)
            documents.append((label, quoted_label is not None, first, "\n".join(body) + "\n"))
    return documents


def is_unittest_skip(node: ast.expr) -> bool:
    return (isinstance(node, ast.Attribute) and isinstance(node.value, ast.Name)
            and node.value.id == "unittest" and node.attr in SKIP_DECORATORS)


def skip_aliases(tree: ast.Module) -> set[str]:
    """Return the module-level names bound to a call of a unittest skip decorator."""
    names: set[str] = set()
    for statement in tree.body:
        if (isinstance(statement, ast.Assign) and isinstance(statement.value, ast.Call)
                and is_unittest_skip(statement.value.func)):
            names.update(target.id for target in statement.targets if isinstance(target, ast.Name))
    return names


def skip_decorators(decorators: Iterable[ast.expr], aliases: set[str]) -> int:
    count = 0
    for decorator in decorators:
        callee = decorator.func if isinstance(decorator, ast.Call) else decorator
        if is_unittest_skip(callee) or (isinstance(callee, ast.Name) and callee.id in aliases):
            count += 1
    return count


def skip_test_calls(method: ast.AST) -> int:
    return sum(
        1 for node in ast.walk(method)
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
        and node.func.attr == "skipTest" and isinstance(node.func.value, ast.Name)
        and node.func.value.id == "self"
    )


def is_test_class(node: ast.ClassDef, test_classes: set[str]) -> bool:
    """A class derives from an attribute of a module object or from a same-file test class."""
    return any(
        (isinstance(base, ast.Attribute) and isinstance(base.value, ast.Name))
        or (isinstance(base, ast.Name) and base.id in test_classes)
        for base in node.bases
    )


def module_tests(label: str, text: str, first_line: int = 1) -> list[tuple[str, int]]:
    """Return (identity, skip markers) for every test method of the module-level test classes."""
    try:
        tree = ast.parse(text, filename=label)
    except (SyntaxError, ValueError) as error:
        line = getattr(error, "lineno", None)
        where = f"line {first_line + line - 1}: " if isinstance(line, int) else ""
        message = getattr(error, "msg", None) or str(error)
        raise InventoryError(f"{label}: {where}{message}") from None
    aliases = skip_aliases(tree)
    test_classes: set[str] = set()
    entries: list[tuple[str, int]] = []
    for statement in tree.body:
        if not isinstance(statement, ast.ClassDef) or not is_test_class(statement, test_classes):
            continue
        test_classes.add(statement.name)
        class_markers = skip_decorators(statement.decorator_list, aliases)
        for item in statement.body:
            if isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef)) and item.name.startswith("test_"):
                markers = class_markers + skip_decorators(item.decorator_list, aliases) + skip_test_calls(item)
                entries.append((f"{label}::{statement.name}.{item.name}", markers))
    return entries


def read_source(root: Path, path: str) -> str:
    try:
        return (root / path).read_bytes().decode("utf-8")
    except UnicodeDecodeError as error:
        raise InventoryError(f"{path}: not UTF-8 at byte {error.start}") from None
    except OSError as error:
        raise InventoryError(f"{path}: {error.strerror or error}") from None


def is_statically_scanned(path: str) -> bool:
    return not path.startswith(STATIC_EXCLUDED)


def static_inventory(root: Path) -> list[dict[str, Any]]:
    """Return the static inventory of the checkout at root without importing any test file.

    Scans the `.py` unit sources of the definition, every tracked top-level tests/*.py and
    the quoted here-documents containing `import unittest` of every tracked top-level
    tests/*.sh, in path order. Raises DefinitionError or InventoryError.
    """
    root = Path(root)
    definition, tracked = load_definition(root)
    python_files = {unit["source"] for unit in definition["units"] if unit["source"].endswith(".py")}
    python_files.update(path for path in tracked if is_top_level_test_file(path) and path.endswith(".py"))
    shell_files = {path for path in tracked if is_top_level_test_file(path) and path.endswith(".sh")}
    inventory: list[dict[str, Any]] = []
    for path in sorted((python_files | shell_files)):
        if not is_statically_scanned(path):
            continue
        text = read_source(root, path)
        if path in python_files:
            tests = module_tests(path, text)
        else:
            tests = []
            seen: dict[str, int] = {}
            for label, quoted, first, body in here_documents(text):
                seen[label] = seen.get(label, 0) + 1
                if quoted and "import unittest" in body:
                    tests.extend(module_tests(f"{path}#{label}.{seen[label]}", body, first))
        inventory.extend({"path": path, "identity": identity, "skip_markers": markers}
                         for identity, markers in tests)
    return inventory


# Coverage baseline, comparison and history. A baseline or report problem is a
# DefinitionError whose source is the file as named on the command line.

def read_json_file(path: Path, label: str) -> Any:
    """Read a JSON file under the definition's parsing rules, naming it as `label` on error."""
    try:
        return read_definition(Path.cwd(), str(path))
    except DefinitionError as error:
        raise DefinitionError(error.path, error.rule, error.detail, label) from None


def relabelled(label: str, check: Callable[[], Any]) -> Any:
    """Run a validation, naming `label` as the source of its first violation."""
    try:
        return check()
    except DefinitionError as error:
        raise DefinitionError(error.path, error.rule, error.detail, label) from None


def require_text(value: Any, path: str) -> str:
    text = require_string(value, path)
    if not text:
        raise DefinitionError(path, "non-empty", "an empty string is not allowed")
    return text


def require_count(value: Any, path: str) -> int | None:
    """Return an inner count: null or an integer of at least 0."""
    if value is None:
        return None
    return require_integer(value, path, 0)


def check_object(value: Any, path: str, keys: Sequence[str]) -> dict[str, Any]:
    entry = require_object(value, path)
    check_keys(entry, path, keys, keys)
    return entry


def check_approved_change(value: Any, path: str, root: Path | None,
                          tracked: frozenset[str] | None = None) -> dict[str, Any]:
    """Validate one approved change.

    With `root`, reduced-scale evidence must be a file there that git tracks (`tracked`).
    """
    record = check_object(value, path, APPROVED_KEYS)
    for key in ("unit", "identity", "reason", "approval_reference"):
        require_text(record[key], member(path, key))
    kind = require_string(record["kind"], member(path, "kind"))
    if kind not in CHANGE_KINDS:
        raise DefinitionError(member(path, "kind"), "enum", f"{kind!r} is not one of {', '.join(CHANGE_KINDS)}")
    replacements = require_array(record["replacements"], member(path, "replacements"))
    for index, replacement in enumerate(replacements):
        require_text(replacement, f"{member(path, 'replacements')}[{index}]")
    evidence = require_text(record["evidence"], member(path, "evidence"))
    parts = evidence.split("/")
    if evidence.startswith("/") or any(part in ("", ".", "..") for part in parts):
        raise DefinitionError(member(path, "evidence"), "repository-path",
                              f"{evidence!r} is not a path inside the repository")
    approver = require_string(record["approved_by"], member(path, "approved_by"))
    if approver not in APPROVERS:
        raise DefinitionError(member(path, "approved_by"), "enum", f"{approver!r} is not one of {', '.join(APPROVERS)}")
    if kind in OWNER_KINDS and approver != "owner":
        raise DefinitionError(member(path, "approved_by"), "approver", f"a {kind} change needs approved_by owner")
    if kind in REVIEW_KINDS:
        if approver != "independent-review":
            raise DefinitionError(member(path, "approved_by"), "approver",
                                  f"a {kind} change needs approved_by independent-review")
        if not replacements:
            raise DefinitionError(member(path, "replacements"), "non-empty", f"a {kind} change names its replacements")
    if kind == "reduced-scale" and root is not None:
        if not (root / evidence).is_file():
            raise DefinitionError(member(path, "evidence"), "evidence-missing", f"{evidence} does not exist in the tree")
        if evidence not in (tracked if tracked is not None else tracked_files(root)):
            raise DefinitionError(member(path, "evidence"), "evidence-untracked", f"{evidence} is not tracked by git")
    approved_on = require_string(record["approved_on"], member(path, "approved_on"))
    try:
        if not DATE_PATTERN.fullmatch(approved_on):
            raise ValueError(approved_on)
        date.fromisoformat(approved_on)
    except ValueError:
        raise DefinitionError(member(path, "approved_on"), "date", f"{approved_on!r} is not a YYYY-MM-DD date") from None
    return record


def validate_baseline(document: Any, root: Path | None) -> dict[str, Any]:
    """Return a valid coverage baseline (schema version 1); raise on its first violation."""
    top = check_object(document, "$", BASELINE_KEYS)
    check_constant(top["schema_version"], "$.schema_version", 1)
    if not REVISION_PATTERN.fullmatch(require_string(top["revision"], "$.revision")):
        raise DefinitionError("$.revision", "revision", "expected 40 lowercase hexadecimal digits")
    require_text(top["interpreter_version"], "$.interpreter_version")
    units = require_array(top["units"], "$.units")
    for index, unit_id in enumerate(units):
        if require_text(unit_id, f"$.units[{index}]") in units[:index]:
            raise DefinitionError(f"$.units[{index}]", "duplicate-unit", f"{unit_id} appears twice")
    seen: set[tuple[str, str]] = set()
    for index, value in enumerate(require_array(top["runtime"], "$.runtime")):
        path = f"$.runtime[{index}]"
        record = check_object(value, path, RUNTIME_KEYS)
        key = (require_text(record["unit"], member(path, "unit")), require_text(record["identity"], member(path, "identity")))
        if require_string(record["outcome"], member(path, "outcome")) not in OUTCOMES:
            raise DefinitionError(member(path, "outcome"), "enum", f"{record['outcome']!r} is not an outcome")
        if key in seen:
            raise DefinitionError(path, "duplicate-identity", f"{key[0]} {key[1]} appears twice")
        seen.add(key)
    for index, value in enumerate(require_array(top["validator_groups"], "$.validator_groups")):
        path = f"$.validator_groups[{index}]"
        group = check_object(value, path, BASELINE_GROUP_KEYS)
        require_text(group["name"], member(path, "name"))
        require_count(group["inner_ran"], member(path, "inner_ran"))
        require_count(group["inner_skipped"], member(path, "inner_skipped"))
    for index, value in enumerate(require_array(top["static"], "$.static")):
        path = f"$.static[{index}]"
        entry = check_object(value, path, STATIC_KEYS)
        require_text(entry["path"], member(path, "path"))
        require_text(entry["identity"], member(path, "identity"))
        require_integer(entry["skip_markers"], member(path, "skip_markers"), 0)
    environment = require_object(top["environment"], "$.environment")
    for name, value in environment.items():
        require_boolean(value, member("$.environment", name))
    tracked: frozenset[str] | None = None
    for index, value in enumerate(require_array(top["approved_changes"], "$.approved_changes")):
        if root is not None and tracked is None and isinstance(value, dict) and value.get("kind") == "reduced-scale":
            tracked = tracked_files(root)
        check_approved_change(value, f"$.approved_changes[{index}]", root, tracked)
    return top


def validate_report(document: Any) -> dict[str, Any]:
    """Check the report fields a comparison or a baseline reads; raise on the first violation."""
    report = require_object(document, "$")
    for key in ("units", "coverage", "validator_groups", "host"):
        if key not in report:
            raise DefinitionError(member("$", key), "required-key", "missing")
    for index, value in enumerate(require_array(report["units"], "$.units")):
        unit = require_object(value, f"$.units[{index}]")
        require_text(unit.get("id"), f"$.units[{index}].id")
    for index, value in enumerate(require_array(report["coverage"], "$.coverage")):
        path = f"$.coverage[{index}]"
        record = require_object(value, path)
        require_text(record.get("unit"), member(path, "unit"))
        require_text(record.get("identity"), member(path, "identity"))
        if record.get("outcome") not in OUTCOMES:
            raise DefinitionError(member(path, "outcome"), "enum", f"{record.get('outcome')!r} is not an outcome")
    for index, value in enumerate(require_array(report["validator_groups"], "$.validator_groups")):
        path = f"$.validator_groups[{index}]"
        group = require_object(value, path)
        require_text(group.get("name"), member(path, "name"))
        require_count(group.get("inner_ran"), member(path, "inner_ran"))
        require_count(group.get("inner_skipped"), member(path, "inner_skipped"))
    host = require_object(report["host"], "$.host")
    conditions = require_object(host.get("conditions"), "$.host.conditions")
    for name, value in conditions.items():
        if not (value is True or value is False or value == "unknown"):
            raise DefinitionError(member("$.host.conditions", name), "enum", "expected true, false or unknown")
    return report


class Approvals:
    """The approved changes of a baseline, looked up by kind."""

    def __init__(self, records: Iterable[dict[str, Any]]) -> None:
        self.records = list(records)

    def matches(self, kinds: Iterable[str], unit: str | None, identity: str) -> list[dict[str, Any]]:
        wanted = set(kinds)
        return [record for record in self.records if record["kind"] in wanted and record["identity"] == identity
                and (unit is None or record["unit"] == unit)]

    def has(self, kinds: Iterable[str], unit: str | None, identity: str) -> bool:
        return bool(self.matches(kinds, unit, identity))

    def unit_removed(self, unit: str) -> bool:
        return any(record["kind"] == "unit-removed" and record["unit"] == unit for record in self.records)

    def replaced(self, unit: str | None, identity: str, satisfied: Callable[[str], bool]) -> bool:
        """True when a renamed or clock-injected change names replacements that all satisfy `satisfied`."""
        return any(all(satisfied(replacement) for replacement in record["replacements"])
                   for record in self.matches(REVIEW_KINDS, unit, identity))


class Ownership:
    """Which unit a baseline's static paths and validator groups belong to.

    A static path belongs to the unit whose runtime identities name it as `<path>::…`, else to
    the unit of the definition with that source, else to the validator unit. A group belongs
    to the unit with a runtime identity `<group name>#<n>`, else to the validator unit.
    """

    def __init__(self, baseline: dict[str, Any], definition: dict[str, Any] | None) -> None:
        self.validator: str | None = None
        self.paths: dict[str, str] = {}
        if definition is not None:
            self.validator = next(unit["id"] for unit in definition["units"] if unit["kind"] == "validator")
        for record in baseline["runtime"]:
            if "::" in record["identity"]:
                self.paths.setdefault(record["identity"].split("::", 1)[0], record["unit"])
        for unit in (definition or {}).get("units", []):
            self.paths.setdefault(unit["source"], unit["id"])
        self.groups: dict[str, str] = {}
        for record in baseline["runtime"]:
            name, separator, ordinal = record["identity"].rpartition("#")
            if separator and ordinal.isdigit():
                self.groups.setdefault(name, record["unit"])

    def of_path(self, path: str) -> str | None:
        return self.paths.get(path, self.validator)

    def of_group(self, name: str) -> str | None:
        return self.groups.get(name, self.validator)


def condition_differs(baseline: dict[str, Any], current: dict[str, Any], name: str) -> bool:
    """A condition differs when its current value is unknown, missing or unequal to the baseline's."""
    value = current.get(name)
    if value is not True and value is not False:
        return True
    return baseline.get(name) is not value


def static_markers(entries: Iterable[dict[str, Any]]) -> dict[str, int]:
    """Return each static identity's skip marker count, the highest when an identity repeats."""
    markers: dict[str, int] = {}
    for entry in entries:
        markers[entry["identity"]] = max(entry["skip_markers"], markers.get(entry["identity"], 0))
    return markers


def compare_coverage(baseline: dict[str, Any], report: dict[str, Any], root: Path,
                     definition: dict[str, Any]) -> tuple[list[tuple[str, str, str]], list[str]]:
    """Compare a report and the current tree with a baseline.

    Returns the violations as (unit, identity, kind) and the relaxed condition names.
    """
    _definitions, conditional = read_condition_file(root)
    environment, current = baseline["environment"], report["host"]["conditions"]
    differing = {entry["condition"] for entry in conditional if condition_differs(environment, current, entry["condition"])}
    relaxed_identities = {(entry["unit"], entry["identity"]) for entry in conditional
                          if entry["identity"] and entry["condition"] in differing}
    allowance: dict[str, int] = {}
    for entry in conditional:
        if entry["group"] and entry["condition"] in differing:
            allowance[entry["group"]] = allowance.get(entry["group"], 0) + entry["max_extra_skips"]
    approvals = Approvals(baseline["approved_changes"])
    owners = Ownership(baseline, definition)
    defined = {unit["id"] for unit in definition["units"]}
    reported = {unit["id"] for unit in report["units"]}
    violations: list[tuple[str, str, str]] = []
    absent: set[str] = set()
    for unit_id in baseline["units"]:
        if unit_id in reported and unit_id in defined:
            continue
        absent.add(unit_id)
        if not approvals.unit_removed(unit_id):
            violations.append((unit_id, unit_id, "unit-missing"))

    outcomes: dict[tuple[str, str], str] = {}
    for record in report["coverage"]:
        key = (record["unit"], record["identity"])
        previous = outcomes.get(key)
        if previous is None or OUTCOME_RANK[record["outcome"]] > OUTCOME_RANK[previous]:
            outcomes[key] = record["outcome"]
    for record in baseline["runtime"]:
        unit_id, identity = record["unit"], record["identity"]
        if unit_id in absent:
            continue
        outcome = outcomes.get((unit_id, identity))
        if outcome is None:
            if not (approvals.has(("removed",), unit_id, identity) or approvals.replaced(
                    unit_id, identity, lambda name: outcomes.get((unit_id, name)) == "pass")):
                violations.append((unit_id, identity, "missing"))
        elif outcome == "skip":
            if record["outcome"] != "skip" and (unit_id, identity) not in relaxed_identities \
                    and not approvals.has(("skipped",), unit_id, identity):
                violations.append((unit_id, identity, "newly-skipped"))
        elif outcome != "pass":
            violations.append((unit_id, identity, "not-pass"))

    groups = {group["name"]: group for group in report["validator_groups"]}
    for group in baseline["validator_groups"]:
        name = group["name"]
        owner = owners.of_group(name) or name
        if owner in absent or (group["inner_ran"] is None and group["inner_skipped"] is None):
            continue
        found = groups.get(name)
        if found is None:
            if not approvals.has(("removed", "count-reduced"), owner, name):
                violations.append((owner, name, "missing"))
            continue
        if found["inner_ran"] is None or found["inner_skipped"] is None:
            violations.append((owner, name, "counts-unavailable"))
            continue
        reduced = approvals.has(("count-reduced",), owner, name)
        if group["inner_ran"] is not None and found["inner_ran"] < group["inner_ran"] and not reduced:
            violations.append((owner, name, "fewer-run"))
        if group["inner_skipped"] is not None and not reduced \
                and found["inner_skipped"] > group["inner_skipped"] + allowance.get(name, 0) \
                and not approvals.has(("skipped",), owner, name):
            violations.append((owner, name, "more-skipped"))

    current_static = static_markers(static_inventory(root))
    for entry in baseline["static"]:
        unit_id = owners.of_path(entry["path"]) or entry["path"]
        if unit_id in absent:
            continue
        identity, limit = entry["identity"], entry["skip_markers"]
        markers = current_static.get(identity)
        if markers is None:
            if not (approvals.has(("removed",), None, identity) or approvals.replaced(
                    None, identity, lambda name: name in current_static and current_static[name] <= limit)):
                violations.append((unit_id, identity, "static-missing"))
        elif markers > limit and not approvals.has(("skipped",), None, identity):
            violations.append((unit_id, identity, "more-skip-markers"))
    return violations, sorted(differing)


def baseline_losses(older: dict[str, Any], newer: dict[str, Any], approvals: Approvals, *,
                    compare_skips: bool) -> list[str]:
    """Return one message per coverage item of `older` that `newer` loses without an approved change.

    An approved removal of a unit covers its runtime and static identities and its groups.
    Skip outcomes and skip counts are compared only when `compare_skips` is true.
    """
    losses: list[str] = []
    removed: set[str] = set()
    for unit_id in older["units"]:
        if unit_id not in newer["units"]:
            if approvals.unit_removed(unit_id):
                removed.add(unit_id)
            else:
                losses.append(f"unit {unit_id} is missing")
    owners = Ownership(older, None)
    newer_runtime = {(record["unit"], record["identity"]): record["outcome"] for record in newer["runtime"]}
    for record in older["runtime"]:
        unit_id, identity = record["unit"], record["identity"]
        if unit_id in removed:
            continue
        outcome = newer_runtime.get((unit_id, identity))
        if outcome is None:
            if not (approvals.has(("removed",), unit_id, identity) or approvals.replaced(
                    unit_id, identity, lambda name: newer_runtime.get((unit_id, name)) == "pass")):
                losses.append(f"runtime identity {unit_id} {identity} is missing")
        elif compare_skips and record["outcome"] == "pass" and outcome == "skip" \
                and not approvals.has(("skipped",), unit_id, identity):
            losses.append(f"runtime identity {unit_id} {identity} is skip where an earlier baseline recorded pass")
    newer_groups = {group["name"]: group for group in newer["validator_groups"]}
    for group in older["validator_groups"]:
        name = group["name"]
        if owners.of_group(name) in removed:
            continue
        found = newer_groups.get(name)
        reduced = approvals.has(("count-reduced", "removed"), None, name)
        if found is None:
            if not reduced:
                losses.append(f"validator group {name} is missing")
            continue
        if group["inner_ran"] is not None and (found["inner_ran"] is None or found["inner_ran"] < group["inner_ran"]) \
                and not reduced:
            losses.append(f"validator group {name} ran {found['inner_ran']} tests where an earlier baseline "
                          f"recorded {group['inner_ran']}")
        if compare_skips and group["inner_skipped"] is not None and found["inner_skipped"] is not None \
                and found["inner_skipped"] > group["inner_skipped"] and not reduced \
                and not approvals.has(("skipped",), None, name):
            losses.append(f"validator group {name} skipped {found['inner_skipped']} tests where an earlier baseline "
                          f"recorded {group['inner_skipped']}")
    newer_static = static_markers(newer["static"])
    for entry in older["static"]:
        if owners.of_path(entry["path"]) in removed:
            continue
        identity, limit = entry["identity"], entry["skip_markers"]
        markers = newer_static.get(identity)
        if markers is None:
            if not (approvals.has(("removed",), None, identity) or approvals.replaced(
                    None, identity, lambda name: name in newer_static and newer_static[name] <= limit)):
                losses.append(f"static identity {identity} is missing")
        elif markers > limit and not approvals.has(("skipped",), None, identity):
            losses.append(f"static identity {identity} has {markers} skip markers where an earlier baseline "
                          f"recorded {limit}")
    return losses


def git_text(root: Path, *arguments: str) -> str | None:
    output = git_output(root, *arguments)
    return None if output is None else output.decode("utf-8", "replace")


def baseline_history_violations(root: Path) -> list[str]:
    """Return one message per coverage item that the current baseline lost against any committed version.

    Reads every version of the baseline in the history of HEAD with read-only git. Without
    any committed version and without a current file, nothing is checked. When the history
    cannot be read, the only message is `baseline history unavailable`.
    """
    root = Path(root)
    shallow = git_text(root, "rev-parse", "--is-shallow-repository")
    commits = git_text(root, "rev-list", "--full-history", "HEAD", "--", BASELINE)
    if shallow is None or shallow.strip() != "false" or commits is None:
        return [HISTORY_UNAVAILABLE]
    versions: list[tuple[str, Any]] = []
    messages: list[str] = []
    for commit in commits.split():
        text = git_text(root, "show", f"{commit}:{BASELINE}")
        if text is None:
            continue
        try:
            versions.append((commit, json.loads(text)))
        except json.JSONDecodeError as error:
            messages.append(f"{BASELINE} at {commit} is not valid JSON: {error.msg}")
    path = root / BASELINE
    if not path.exists():
        if versions:
            messages.append(f"{BASELINE} is missing although {len(versions)} committed versions exist")
        return messages
    try:
        current = validate_baseline(read_json_file(path, BASELINE), root)
    except DefinitionError as error:
        return messages + [str(error)]
    approvals = Approvals(current["approved_changes"])
    for commit, document in versions:
        try:
            older = validate_baseline(document, None)
        except DefinitionError as error:
            messages.append(f"{BASELINE} at {commit}: {error.path}: {error.rule}: {error.detail}")
            continue
        for record in older["approved_changes"]:
            if record not in current["approved_changes"]:
                messages.append(f"approved change {record['kind']} of {record['unit']} {record['identity']} "
                                f"from {commit} is missing")
        same_environment = older["environment"] == current["environment"]
        for loss in baseline_losses(older, current, approvals, compare_skips=same_environment):
            messages.append(f"{loss} (committed in {commit})")
    unique: list[str] = []
    for message in messages:
        if message not in unique:
            unique.append(message)
    return unique


def exit_code(*, usage_error: bool = False, precondition_failed: bool = False, lock_held: bool = False,
              interrupted_by: int | None = None, units_passed: bool = True,
              coverage_violation: bool = False, verdict: str | None = None) -> int:
    """Return the exit code of a test run's outcome.

    Outcomes before any unit starts end the run on their own: a usage or configuration
    error (2), a failed environment precondition (3) or a lock held by another test run (5).
    Afterwards the precedence is: interrupted by a signal (128 + its number, so 130 for
    SIGINT and 143 for SIGTERM), a unit that did not pass (1), a coverage violation (6),
    the verdict `exceeded` (4), otherwise 0.
    """
    if usage_error:
        return EXIT_USAGE
    if precondition_failed:
        return EXIT_PRECONDITION
    if lock_held:
        return EXIT_LOCKED
    if interrupted_by is not None:
        return 128 + int(interrupted_by)
    if not units_passed:
        return EXIT_UNIT_FAILED
    if coverage_violation:
        return EXIT_COVERAGE
    if verdict == "exceeded":
        return EXIT_CEILING
    return 0


class UsageError(Exception):
    """A command-line or configuration problem found before any unit starts."""


class Interpreter:
    """The run interpreter and the facts its probe reported."""

    def __init__(self, path: str, version: str, version_info: tuple[int, ...],
                 pytest_version: str | None, executable: str = "") -> None:
        self.path = path
        self.version = version
        self.version_info = version_info
        self.pytest_version = pytest_version
        self.executable = executable


class UnitRun:
    """The execution of one unit and everything the report records about it."""

    def __init__(self, unit: dict[str, Any]) -> None:
        self.unit = unit
        self.status = "not-run"
        self.exit_code: int | None = None
        self.start_offset_seconds = 0.0
        self.duration_seconds = 0.0
        self.user_seconds: float | None = None
        self.system_seconds: float | None = None
        self.logs: list[Path] = []
        self.counts: dict[str, int | None] = dict.fromkeys(COUNT_KEYS)
        self.coverage: list[dict[str, Any]] = []
        self.diagnostic: str | None = None
        self.stopped_by: str | None = None
        self.peak_tree_rss_mib: float | None = None
        self.items: list[ItemRun] = []

    @property
    def unit_id(self) -> str:
        return self.unit["id"]

    @property
    def sharded(self) -> bool:
        return any(item.shard is not None for item in self.items)


class ItemRun:
    """One process tree the runner starts: a whole unit, or one shard of a sharded unit."""

    def __init__(self, owner: UnitRun, order: int, slots: int, shard: int | None = None,
                 shards: int = 1) -> None:
        self.owner = owner
        self.unit = owner.unit
        self.order = order
        self.slots = slots
        self.shard = shard
        self.shards = shards
        self.name = self.unit["id"] if shard is None else f"{self.unit['id']}.{shard}"
        self.status = "not-run"
        self.exit_code: int | None = None
        self.start_offset_seconds = 0.0
        self.duration_seconds = 0.0
        self.user_seconds: float | None = None
        self.system_seconds: float | None = None
        self.logs: list[Path] = []
        self.diagnostic: str | None = None
        self.stopped_by: str | None = None
        self.peak_tree_rss_mib: float | None = None
        self.records: Path | None = None
        self.coverage: list[dict[str, Any]] = []
        self.started: float | None = None
        self.ended: float | None = None
        self.process: subprocess.Popen[bytes] | None = None
        self.directories: UnitDirectories | None = None
        self.streams: list[Any] = []

    @property
    def root(self) -> int:
        assert self.process is not None
        return self.process.pid

    @property
    def memory_mib(self) -> int:
        return self.unit["memory_mib"]

    @property
    def exclusive(self) -> bool:
        return bool(unit_value(self.unit, "exclusive"))

    @property
    def resources(self) -> frozenset[str]:
        return frozenset(unit_value(self.unit, "resources"))

    def priority(self, mode: str) -> tuple[Any, ...]:
        """Sort key: test-set order when sequential, else the longest expected first."""
        index = self.shard if self.shard is not None else 0
        if mode == "sequential":
            return (self.order, index)
        return (-self.unit["expected_seconds"], self.order, index)


class SignalState:
    """Records SIGINT and SIGTERM while a test run starts units, instead of dying on them."""

    def __init__(self) -> None:
        self.received: int | None = None
        self.previous: dict[int, Any] = {}

    def handle(self, number: int, frame: Any) -> None:
        if self.received is None:
            self.received = number

    def install(self) -> None:
        if threading.current_thread() is not threading.main_thread():
            return
        for number in STOP_SIGNALS:
            self.previous[number] = signal.signal(number, self.handle)

    def restore(self) -> None:
        for number, handler in self.previous.items():
            signal.signal(number, handler)
        self.previous.clear()


class RunContext:
    """What every unit launch of one test run shares."""

    def __init__(self, root: Path, run_dir: Path, interpreter: Interpreter, started: float,
                 run_id: str = "", signals: SignalState | None = None) -> None:
        self.root = root
        self.run_dir = run_dir
        self.interpreter = interpreter
        self.started = started
        self.run_id = run_id
        self.signals = signals if signals is not None else SignalState()
        self.hygiene_patterns = hygiene_patterns(os.environ)
        self.leaked_processes = 0
        self.foreign_during_run = 0
        # Root processes of running items, whose exit status only their own wait collects.
        self.running_roots: set[int] = set()

    @property
    def results_path(self) -> Path:
        return self.run_dir / RESULTS_NAME

    def marker(self, unit_id: str) -> str:
        return f"{self.run_id}/{unit_id}"


def selected_units(definition: dict[str, Any], only: str | None) -> list[dict[str, Any]]:
    """Return the units to run in test-set order; `--only` names a subset by id."""
    units = definition["units"]
    if only is None:
        return list(units)
    wanted = only.split(",")
    known = {unit["id"] for unit in units}
    for unit_id in wanted:
        if unit_id not in known:
            raise UsageError(f"--only: unknown unit id {unit_id!r}")
    return [unit for unit in units if unit["id"] in wanted]


def interpreter_setting() -> str | None:
    """Return ORCHESTRAIL_TEST_PYTHON when set; it must be an absolute path."""
    value = os.environ.get("ORCHESTRAIL_TEST_PYTHON")
    if value is not None and not os.path.isabs(value):
        raise UsageError(f"ORCHESTRAIL_TEST_PYTHON must be an absolute path, not {value!r}")
    return value


def checked_report_dir(value: str | None) -> Path | None:
    """Return the absolute --report-dir, which must not exist or be an empty directory."""
    if value is None:
        return None
    path = Path(os.path.abspath(value))
    if path.exists() or path.is_symlink():
        if not path.is_dir():
            raise UsageError(f"--report-dir {path} is not a directory")
        if any(path.iterdir()):
            raise UsageError(f"--report-dir {path} is not empty")
    return path


def probe_interpreter(path: str) -> tuple[Interpreter | None, str | None]:
    """Run the interpreter's probe; return its facts or the reason it failed."""
    try:
        completed = subprocess.run(
            [path, "-I", "-c", INTERPRETER_PROBE], stdin=subprocess.DEVNULL, capture_output=True,
            text=True, errors="replace", timeout=PROBE_TIMEOUT_SECONDS, check=False,
        )
    except (OSError, subprocess.SubprocessError) as error:
        return None, f"the run interpreter {path} cannot be started: {error}"
    try:
        facts = json.loads(completed.stdout.strip().splitlines()[-1])
        version_info = tuple(int(part) for part in facts["version_info"])
        interpreter = Interpreter(path, str(facts["version"]), version_info, facts["pytest_version"],
                                  str(facts["executable"]))
    except (IndexError, KeyError, TypeError, ValueError):
        detail = (completed.stderr.strip().splitlines() or [f"exit {completed.returncode}"])[-1]
        return None, f"the run interpreter {path} cannot be probed: {detail}"
    return interpreter, None


def check_interpreter(setting: str | None) -> tuple[Interpreter | None, list[str]]:
    """Resolve and check the run interpreter; return it or the failed checks.

    ORCHESTRAIL_TEST_PYTHON is used as given; otherwise `python3` on PATH is resolved to the
    `sys.executable` it reports.
    """
    if setting is None:
        found = shutil.which("python3")
        if found is None:
            return None, ["python3 is not on PATH"]
        interpreter, problem = probe_interpreter(found)
        if interpreter is not None and interpreter.executable:
            interpreter.path = interpreter.executable
    else:
        if not os.path.exists(setting):
            return None, [f"the run interpreter {setting} does not exist"]
        if not os.path.isfile(setting) or not os.access(setting, os.X_OK):
            return None, [f"the run interpreter {setting} is not executable"]
        interpreter, problem = probe_interpreter(setting)
    if interpreter is None:
        return None, [problem or "the run interpreter cannot be probed"]
    if interpreter.version_info < MINIMUM_PYTHON:
        found_version = ".".join(str(part) for part in interpreter.version_info)
        return None, [f"the run interpreter {interpreter.path} is Python {found_version}; "
                      f"Python 3.11 or newer is required"]
    return interpreter, []


def check_preconditions(root: Path, units: list[dict[str, Any]],
                        setting: str | None) -> tuple[Interpreter | None, list[str]]:
    """Check the platform, the run interpreter, pytest and every unit source.

    Returns the interpreter and one message per failed check; a failed platform check is
    reported alone.
    """
    if not sys.platform.startswith("linux"):
        return None, ["Linux is required"]
    problems: list[str] = []
    interpreter, interpreter_problems = check_interpreter(setting)
    problems += interpreter_problems
    needing_pytest = [unit["id"] for unit in units if "pytest" in unit["requires"]]
    if interpreter is not None and needing_pytest and interpreter.pytest_version is None:
        problems.append(
            f"pytest is not importable by the run interpreter {interpreter.path}, required by "
            f"{', '.join(needing_pytest)}\n{PYTEST_PROVISIONING}"
        )
    for unit in units:
        if not (root / unit["source"]).is_file():
            problems.append(f"unit {unit['id']}: source {unit['source']} does not exist")
    return interpreter, problems


class RunLock:
    """The exclusive lock that lets one test run start units in a checkout."""

    def __init__(self, path: Path, handle: Any) -> None:
        self.path = path
        self.handle = handle

    def release(self) -> None:
        self.handle.close()


def lock_path(root: Path) -> Path:
    """Return the per-worktree lock file, or a runtime path outside a git checkout."""
    try:
        completed = subprocess.run(
            ["git", "-C", str(root), "rev-parse", "--absolute-git-dir"], stdin=subprocess.DEVNULL,
            capture_output=True, text=True, env=dict(os.environ, GIT_OPTIONAL_LOCKS="0"), check=False,
        )
    except OSError:
        completed = None
    if completed is not None and completed.returncode == 0 and completed.stdout.strip():
        return Path(completed.stdout.strip()) / LOCK_NAME
    digest = hashlib.sha256(str(root).encode("utf-8", "surrogateescape")).hexdigest()[:16]
    runtime = os.environ.get("XDG_RUNTIME_DIR") or "/tmp"
    return Path(runtime) / f"orchestrail-run-tests-{digest}.lock"


class LockUnusable(Exception):
    """The lock file cannot be opened, locked or written."""


def acquire_lock(root: Path) -> tuple[RunLock | None, str]:
    """Take the lock; on failure return None and the holder's process id when known.

    Raises LockUnusable when the lock file itself cannot be used.
    """
    path = lock_path(root)
    try:
        handle = open(path, "a+", encoding="utf-8")
    except OSError as error:
        raise LockUnusable(f"cannot use the lock file {path}: {error.strerror or error}") from None
    try:
        fcntl.flock(handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        handle.seek(0)
        holder = handle.read().strip() or "unknown"
        handle.close()
        return None, f"another test run of this checkout holds {path} (process {holder})"
    except OSError as error:
        handle.close()
        raise LockUnusable(f"cannot lock {path}: {error.strerror or error}") from None
    try:
        handle.seek(0)
        handle.truncate()
        handle.write(f"{os.getpid()}\n")
        handle.flush()
    except OSError as error:
        handle.close()
        raise LockUnusable(f"cannot write the lock file {path}: {error.strerror or error}") from None
    return RunLock(path, handle), ""


def create_run_directory(report_dir: Path | None, interpreter: Interpreter) -> Path:
    """Create the run directory layout with its `bin/python3` interpreter script."""
    if report_dir is None:
        base = os.environ.get("TMPDIR") or "/tmp"
        try:
            run_dir = Path(os.path.abspath(tempfile.mkdtemp(prefix="orchestrail-tests.", dir=base)))
        except OSError as error:
            raise UsageError(f"cannot create a run directory under {base}: {error.strerror or error}") from None
    else:
        run_dir = report_dir
    try:
        run_dir.mkdir(parents=True, exist_ok=True)
        for name in ("logs", "records", "bin", "tmp"):
            (run_dir / name).mkdir()
        wrapper = run_dir / "bin" / "python3"
        wrapper.write_text(f"#!/bin/sh\nexec {shlex.quote(interpreter.path)} \"$@\"\n", encoding="utf-8")
        wrapper.chmod(0o755)
    except OSError as error:
        raise UsageError(f"--report-dir {run_dir} cannot hold the run directory: {error.strerror or error}") from None
    return run_dir


def unit_command(context: RunContext, unit: dict[str, Any], records: Path | None,
                 shard: int | None = None, shards: int = 1) -> list[str]:
    """Return the argv that starts a unit or one of its shards; unittest units run through the bootstrap."""
    argv = [context.interpreter.path if element == PYTHON else element for element in unit["argv"]]
    if unit["kind"] != "unittest" or records is None:
        return argv
    position = unit["argv"].index(unit["source"])
    selection = ["--shard", f"{shard}/{shards}"] if shard is not None else []
    return [argv[0], *argv[1:position], BOOTSTRAP, "--records", str(records), *selection, "--",
            unit["source"], *argv[position + 1:]]


def hygiene_patterns(environment: dict[str, str] | os._Environ[str]) -> str | None:
    """Resolve the caller's hygiene pattern file; return its absolute path only when it exists.

    The variable ORCHESTRAIL_HYGIENE_DENYLIST wins when set; otherwise the file lies under
    XDG_CONFIG_HOME, or under HOME/.config, as the contract validator resolves it.
    """
    if HYGIENE_VARIABLE in environment:
        candidate = environment[HYGIENE_VARIABLE]
    elif environment.get("XDG_CONFIG_HOME"):
        candidate = os.path.join(environment["XDG_CONFIG_HOME"], *HYGIENE_FILE)
    elif environment.get("HOME"):
        candidate = os.path.join(environment["HOME"], ".config", *HYGIENE_FILE)
    else:
        return None
    return os.path.abspath(candidate) if candidate and os.path.exists(candidate) else None


class UnitDirectories:
    """The private directories of one unit or shard under `<run dir>/tmp/`."""

    def __init__(self, run_dir: Path, unit: dict[str, Any], name: str | None = None) -> None:
        name = name if name is not None else unit["id"]
        self.temporary = run_dir / "tmp" / name
        self.private = run_dir / "tmp" / f"{name}.home"
        self.home_mode = unit_value(unit, "isolation").get("home", "inherit")

    @property
    def home(self) -> Path:
        return self.private / "home"

    @property
    def git_config(self) -> Path:
        return self.private / "gitconfig"

    def create(self) -> None:
        self.temporary.mkdir(parents=True)
        if self.home_mode == "private":
            self.home.mkdir(parents=True)
            for relative in PRIVATE_XDG.values():
                (self.home / relative).mkdir(parents=True)
            self.git_config.write_bytes(b"")

    def remove(self) -> None:
        for directory in (self.temporary, self.private):
            shutil.rmtree(directory, ignore_errors=True)


def unit_environment(context: RunContext, unit: dict[str, Any], directories: UnitDirectories | None = None,
                     name: str | None = None, slots: int = SEQUENTIAL_JOBS) -> dict[str, str]:
    """Return the caller's environment with the run's bin/ first on PATH and the unit's isolation.

    `name` is the unit or shard the marker names; the validator receives its effective
    slots as its job count.
    """
    environment = dict(os.environ)
    path = environment.get("PATH")
    bin_dir = str(context.run_dir / "bin")
    environment["PATH"] = f"{bin_dir}{os.pathsep}{path}" if path else bin_dir
    environment[UNIT_MARKER] = context.marker(name if name is not None else unit["id"])
    if directories is not None:
        for name in ("TMPDIR", "TMP", "TEMP"):
            environment[name] = str(directories.temporary)
        if directories.home_mode == "private":
            environment["HOME"] = str(directories.home)
            for name, relative in PRIVATE_XDG.items():
                environment[name] = str(directories.home / relative)
            environment["GIT_CONFIG_NOSYSTEM"] = "1"
            environment["GIT_CONFIG_GLOBAL"] = str(directories.git_config)
            environment.pop(HYGIENE_VARIABLE, None)
            if context.hygiene_patterns is not None:
                environment[HYGIENE_VARIABLE] = context.hygiene_patterns
    if unit["kind"] == "validator":
        environment["ORCHESTRAIL_TEST_RESULTS"] = str(context.results_path)
        environment["ORCHESTRAIL_TEST_TIMINGS"] = "1"
        environment[JOBS_VARIABLE] = str(slots)
    return environment


# Process ownership. A process is identified by its id and its start time in clock ticks,
# so a later process that reuses the id is never mistaken for it.

class ProcessInfo:
    """One line of /proc: parent, state and start time of a process."""

    def __init__(self, pid: int, ppid: int, state: str, start_ticks: int) -> None:
        self.pid = pid
        self.ppid = ppid
        self.state = state
        self.start_ticks = start_ticks

    @property
    def alive(self) -> bool:
        return self.state not in ENDED_STATES

    @property
    def identity(self) -> tuple[int, int]:
        return (self.pid, self.start_ticks)


def read_process(pid: int, proc: Path = PROC_ROOT) -> ProcessInfo | None:
    """Read /proc/<pid>/stat; return None when the process does not exist."""
    try:
        text = (proc / str(pid) / "stat").read_text(encoding="utf-8", errors="replace")
    except OSError:
        return None
    fields = text.rpartition(")")[2].split()
    try:
        return ProcessInfo(pid, int(fields[1]), fields[0], int(fields[19]))
    except (IndexError, ValueError):
        return None


def process_identity(pid: int) -> tuple[int, int] | None:
    """Return `(pid, start_ticks)` of a process, or None when it does not exist."""
    info = read_process(pid)
    return info.identity if info is not None else None


def is_running(identity: tuple[int, int]) -> bool:
    """Tell whether the process with this identity exists and has not ended."""
    info = read_process(identity[0])
    return info is not None and info.identity == identity and info.alive


def reap(pid: int) -> None:
    """Collect an ended child so that it leaves the process table."""
    with contextlib.suppress(ChildProcessError, OSError):
        os.waitpid(pid, os.WNOHANG)


def wait_until_ended(identities: list[tuple[int, int]], seconds: float,
                     unreaped: frozenset[int]) -> list[tuple[int, int]]:
    """Wait until the processes end, reaping those that are children; return the survivors."""
    deadline = time.monotonic() + seconds
    while True:
        for identity in identities:
            if identity[0] not in unreaped:
                reap(identity[0])
        running = [identity for identity in identities if is_running(identity)]
        if not running or time.monotonic() >= deadline:
            return running
        time.sleep(0.02)


def send(identity: tuple[int, int], number: int) -> None:
    if is_running(identity):
        with contextlib.suppress(ProcessLookupError, PermissionError):
            os.kill(identity[0], number)


def stop_processes(identities: Iterable[tuple[int, int]], grace_seconds: float = STOP_GRACE_SECONDS,
                   unreaped: Iterable[int] = ()) -> int:
    """Stop the processes whose identity still matches: TERM, then KILL after the grace period.

    Returns how many matching processes were running. Children among them are reaped,
    except the process ids in `unreaped`, whose exit status the caller collects.
    """
    keep = frozenset(unreaped)
    unique = dict.fromkeys((int(pid), int(start)) for pid, start in identities)
    targets = [identity for identity in unique if is_running(identity)]
    for identity in targets:
        send(identity, signal.SIGTERM)
    survivors = wait_until_ended(targets, grace_seconds, keep)
    for identity in survivors:
        send(identity, signal.SIGKILL)
    wait_until_ended(survivors, KILL_WAIT_SECONDS, keep)
    return len(targets)


def process_table(proc: Path = PROC_ROOT) -> dict[int, ProcessInfo]:
    """Return every process currently listed in /proc."""
    table: dict[int, ProcessInfo] = {}
    with contextlib.suppress(OSError):
        for entry in os.listdir(proc):
            if entry.isdigit():
                info = read_process(int(entry), proc)
                if info is not None:
                    table[info.pid] = info
    return table


def descendants(table: dict[int, ProcessInfo], ancestor: int) -> set[int]:
    """Return the live processes below `ancestor` in the table."""
    children: dict[int, list[int]] = {}
    for info in table.values():
        children.setdefault(info.ppid, []).append(info.pid)
    found: set[int] = set()
    pending = list(children.get(ancestor, []))
    while pending:
        pid = pending.pop()
        if pid in found or pid == ancestor:
            continue
        found.add(pid)
        pending += children.get(pid, [])
    return {pid for pid in found if table[pid].alive}


def holds_marker(pid: int, marker: str) -> bool:
    """Tell whether a process's initial environment holds exactly this unit marker."""
    try:
        environment = Path(f"/proc/{pid}/environ").read_bytes()
    except OSError:
        return False
    return f"{UNIT_MARKER}={marker}".encode("utf-8", "surrogateescape") in environment.split(b"\0")


def owned_processes(table: dict[int, ProcessInfo]) -> set[int]:
    """Return the live processes this runner started or adopted."""
    return descendants(table, os.getpid())


def attributed_processes(table: dict[int, ProcessInfo], root: int | None, marker: str) -> set[int]:
    """Return the owned processes of a unit.

    They are its root, the holders of its marker, and every live descendant of either.
    """
    owned = owned_processes(table)
    heads = {pid for pid in owned if holds_marker(pid, marker)}
    if root is not None and root in table and table[root].alive:
        heads.add(root)
    found = set(heads)
    for head in heads:
        found |= descendants(table, head)
    return found


def tree_rss_mib(pids: Iterable[int]) -> float:
    """Return the sum of VmRSS over the processes, in MiB."""
    total_kib = 0
    for pid in pids:
        try:
            lines = Path(f"/proc/{pid}/status").read_text(encoding="utf-8", errors="replace").splitlines()
        except OSError:
            continue
        for line in lines:
            if line.startswith("VmRSS:"):
                with contextlib.suppress(IndexError, ValueError):
                    total_kib += int(line.split()[1])
                break
    return total_kib / 1024


def identities_of(table: dict[int, ProcessInfo], pids: Iterable[int]) -> list[tuple[int, int]]:
    return [table[pid].identity for pid in pids if pid in table]


def reap_adopted(exclude: Iterable[int] = ()) -> None:
    """Collect ended children of the runner, such as adopted orphans."""
    skip = set(exclude)
    for info in process_table().values():
        if info.ppid == os.getpid() and not info.alive and info.pid not in skip:
            reap(info.pid)


def stop_leftovers(context: RunContext, marker: str | None) -> None:
    """Stop the remaining processes of an item that ended (or every owned one), counting leaks.

    The roots of items still running are neither stopped by marker nor reaped here.
    """
    table = process_table()
    pids = attributed_processes(table, None, marker) if marker is not None else owned_processes(table)
    context.leaked_processes += stop_processes(identities_of(table, pids), unreaped=context.running_roots)
    reap_adopted(exclude=context.running_roots)


class ChildSubreaper:
    """Makes the runner the reaper of its orphaned descendants while units run."""

    def __init__(self) -> None:
        self.previous: int | None = None
        self.prctl: Any = None

    def enable(self) -> None:
        try:
            libc = ctypes.CDLL(None, use_errno=True)
            self.prctl = libc.prctl
            previous = ctypes.c_int(0)
            if self.prctl(PR_GET_CHILD_SUBREAPER, ctypes.byref(previous), 0, 0, 0) == 0:
                self.previous = previous.value
            self.prctl(PR_SET_CHILD_SUBREAPER, 1, 0, 0, 0)
        except (OSError, AttributeError):
            self.prctl = None

    def restore(self) -> None:
        if self.prctl is not None and self.previous is not None:
            self.prctl(PR_SET_CHILD_SUBREAPER, self.previous, 0, 0, 0)


# Clocks, host facts and the ceiling verdict.

def read_clocks() -> tuple[float, float]:
    """Return the CLOCK_MONOTONIC and CLOCK_BOOTTIME readings, in seconds.

    A host without CLOCK_BOOTTIME is not Linux and fails the platform check before any
    interval is computed; its boot reading repeats the monotonic one so that the engine
    reaches that check instead of raising.
    """
    monotonic = time.clock_gettime(time.CLOCK_MONOTONIC)
    boot_clock = getattr(time, "CLOCK_BOOTTIME", None)
    if boot_clock is None:
        return monotonic, monotonic
    return monotonic, time.clock_gettime(boot_clock)


def requested_jobs(arguments: argparse.Namespace,
                   environment: dict[str, str] | os._Environ[str] = os.environ) -> tuple[int | None, str]:
    """Return the job count given by `--jobs` or ORCHESTRAIL_TEST_JOBS, clamped at 64, and its source.

    Without either the count is None and the source `default`. A given value that is not a
    positive decimal integer without leading zeros is a usage error naming its source, and
    so is `--sequential` with `--jobs` above 1.
    """
    if getattr(arguments, "jobs", None) is not None:
        value, source, label = arguments.jobs, "option", "--jobs"
    elif JOBS_VARIABLE in environment:
        value, source, label = environment[JOBS_VARIABLE], "environment", JOBS_VARIABLE
    else:
        return None, "default"
    if JOBS_PATTERN.fullmatch(value) is None:
        raise UsageError(f"{label}: {value!r} is not a positive integer without leading zeros")
    # A value longer than the limit's digits is above it; comparing the length first keeps a
    # value beyond the interpreter's integer conversion limit from raising.
    jobs = MAX_JOBS if len(value) > len(str(MAX_JOBS)) else min(int(value), MAX_JOBS)
    if source == "option" and arguments.sequential and jobs > SEQUENTIAL_JOBS:
        raise UsageError("--sequential cannot be combined with --jobs greater than 1")
    return jobs, source


def resolve_jobs(arguments: argparse.Namespace, host: dict[str, Any]) -> tuple[int, str]:
    """Return the job slots of a test run and their source: option, variable, else the usable CPUs."""
    jobs, source = requested_jobs(arguments)
    if jobs is None:
        jobs = max(SEQUENTIAL_JOBS, min(int(host.get("usable_cpus") or SEQUENTIAL_JOBS), MAX_JOBS))
    return jobs, source


def ceiling_verdict(*, interrupted: bool, mode: str, selection: str, jobs_source: str, reference: bool,
                    quiet: bool, wall_seconds: float, boottime_seconds: float,
                    limit_seconds: float = 900, warning_seconds: float = 810) -> tuple[str, str | None]:
    """Return the ceiling verdict and its reason.

    A run that cannot be held to the ceiling takes the first matching reason: interrupted,
    sequential fallback, partial selection, a jobs override, a host below the reference, or
    a suspend (boot time ahead of wall time by more than 1 s). Otherwise the wall time
    decides: above the limit `exceeded` on a quiet host and `exceeded-busy` on a busy one,
    above the warning `within-margin-warning`, else `within`.
    """
    if interrupted:
        return "not-applicable", "interrupted"
    if mode == "sequential":
        return "not-enforced", "sequential-fallback"
    if selection != "full":
        return "not-applicable", "partial-selection"
    if jobs_source != "default":
        return "not-applicable", "jobs-override"
    if not reference:
        return "not-applicable", "host-below-reference"
    if round(boottime_seconds - wall_seconds, 3) > SUSPEND_TOLERANCE_SECONDS:
        return "not-applicable", "suspended"
    if wall_seconds > limit_seconds:
        return ("exceeded" if quiet else "exceeded-busy"), None
    if wall_seconds > warning_seconds:
        return "within-margin-warning", None
    return "within", None


def ceiling_message(verdict: str, wall_seconds: float, limit_seconds: int) -> str | None:
    """Return the stderr line a verdict prints at the end of a run, if any."""
    if verdict == "exceeded":
        return f"CEILING EXCEEDED: {wall_seconds:.3f}s > {limit_seconds}s"
    if verdict == "exceeded-busy":
        return f"CEILING WARNING: {wall_seconds:.3f}s > {limit_seconds}s on a busy host"
    if verdict == "within-margin-warning":
        return f"CEILING MARGIN: {wall_seconds:.3f}s of {limit_seconds}s"
    if verdict == "not-enforced":
        return SEQUENTIAL_BANNER
    return None


def read_file(path: Path) -> str | None:
    try:
        return path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return None


def meminfo_mib(text: str | None, key: str) -> int:
    """Return one /proc/meminfo value in whole MiB, 0 when it is missing."""
    for line in (text or "").splitlines():
        name, _, rest = line.partition(":")
        if name == key:
            with contextlib.suppress(IndexError, ValueError):
                return int(rest.split()[0]) // 1024
    return 0


def loadavg_1m(proc: Path) -> float:
    fields = (read_file(proc / "loadavg") or "").split()
    with contextlib.suppress(IndexError, ValueError):
        return float(fields[0])
    return os.getloadavg()[0]


def cpu_model(proc: Path) -> str | None:
    for line in (read_file(proc / "cpuinfo") or "").splitlines():
        name, _, value = line.partition(":")
        if name.strip() == "model name" and value.strip():
            return value.strip()
    return None


def cgroup_cpu_limit(proc: Path, cgroup: Path) -> float | None:
    """Return quota/period of the process's cgroup v2 `cpu.max`, or None without a numeric quota."""
    for line in (read_file(proc / "self" / "cgroup") or "").splitlines():
        if line.startswith("0::"):
            text = read_file(cgroup / line[3:].strip().lstrip("/") / "cpu.max")
            fields = (text or "").split()
            if len(fields) == 2 and fields[0] != "max":
                with contextlib.suppress(ValueError, ZeroDivisionError):
                    quota, period = int(fields[0]), int(fields[1])
                    if quota > 0 and period > 0:
                        return quota / period
            return None
    return None


def default_affinity() -> Iterable[int]:
    return os.sched_getaffinity(0)


def cpu_counts(proc: Path, cgroup: Path,
               affinity: Callable[[], Iterable[int]]) -> tuple[int, int, float | None]:
    """Return the usable CPUs, the affinity CPUs and the cgroup CPU limit.

    The usable CPUs are the affinity reduced to the rounded-up cgroup quota; when the
    affinity cannot be read, one CPU is usable.
    """
    limit = cgroup_cpu_limit(proc, cgroup)
    try:
        affinity_cpus = len(set(affinity()))
    except (OSError, AttributeError, ValueError):
        affinity_cpus = 0
    if affinity_cpus < 1:
        return 1, 1, limit
    usable = affinity_cpus if limit is None else max(1, min(affinity_cpus, math.ceil(limit)))
    return usable, affinity_cpus, limit


def has_bytecode_cache(root: Path) -> bool:
    """Tell whether any `__pycache__` directory exists below root."""
    for _, directories, _ in os.walk(root):
        if "__pycache__" in directories:
            return True
    return False


def process_owner(proc: Path, pid: int) -> int | None:
    for line in (read_file(proc / str(pid) / "status") or "").splitlines():
        if line.startswith("Uid:"):
            with contextlib.suppress(IndexError, ValueError):
                return int(line.split()[1])
    with contextlib.suppress(OSError):
        return (proc / str(pid)).stat().st_uid
    return None


def suite_process_ids(*, runner_pid: int | None = None, proc: Path = PROC_ROOT,
                      run_id: str = "") -> set[int]:
    """Return the live processes of this user that belong to another suite.

    A suite process names the contract validator, the golden suite, a standalone check
    suite or a test runner in its command line. The runner itself, its ancestors, the
    processes it started or adopted and the holders of this run's unit marker never count.
    """
    runner = os.getpid() if runner_pid is None else runner_pid
    table = process_table(proc)
    excluded = {runner} | descendants(table, runner)
    ancestor = table[runner].ppid if runner in table else None
    while ancestor and ancestor not in excluded:
        excluded.add(ancestor)
        ancestor = table[ancestor].ppid if ancestor in table else None
    marker = f"{UNIT_MARKER}={run_id}/".encode("utf-8") if run_id else None
    uid = os.getuid()
    found: set[int] = set()
    for pid, info in table.items():
        if pid in excluded or not info.alive:
            continue
        try:
            command = (proc / str(pid) / "cmdline").read_bytes()
        except OSError:
            continue
        if not any(program in command for program in SUITE_PROGRAMS) or process_owner(proc, pid) != uid:
            continue
        if marker is not None:
            try:
                environment = (proc / str(pid) / "environ").read_bytes().split(b"\0")
            except OSError:
                environment = []
            if any(entry.startswith(marker) for entry in environment):
                continue
        found.add(pid)
    return found


def collect_host(root: Path, definition: dict[str, Any], *, proc: Path = PROC_ROOT, cgroup: Path = CGROUP_ROOT,
                 affinity: Callable[[], Iterable[int]] = default_affinity, runner_pid: int | None = None,
                 run_id: str = "") -> dict[str, Any]:
    """Return the host facts at the start of a test run, without the test conditions."""
    reference_host = definition.get("reference_host", REFERENCE_HOST)
    quiet_host = definition.get("quiet_host", QUIET_HOST)
    usable, affinity_cpus, limit = cpu_counts(proc, cgroup, affinity)
    meminfo = read_file(proc / "meminfo")
    mem_total, mem_available = meminfo_mib(meminfo, "MemTotal"), meminfo_mib(meminfo, "MemAvailable")
    load = loadavg_1m(proc)
    foreign = len(suite_process_ids(runner_pid=runner_pid, proc=proc, run_id=run_id))
    return {
        "cpu_model": cpu_model(proc), "usable_cpus": usable, "affinity_cpus": affinity_cpus,
        "cgroup_cpu_limit": limit, "mem_total_mib": mem_total, "mem_available_mib": mem_available,
        "loadavg_1m": load, "kernel": os.uname().release, "other_suite_processes": foreign,
        "other_suite_processes_during_run": 0,
        "reference": usable >= reference_host["min_usable_cpus"] and mem_total >= reference_host["min_mem_total_mib"],
        "quiet": (load <= quiet_host["max_loadavg_1m"] and mem_available >= quiet_host["min_mem_available_mib"]
                  and foreign == 0),
        "cold_start": not has_bytecode_cache(root),
    }


def evaluate_condition(context: RunContext, condition: dict[str, Any]) -> bool | str:
    """Run one test condition from the repository root in the unit environment.

    Exit 0 means true, 1 false; any other exit, a failed start or more than 10 s is
    `unknown`. Every process the condition leaves is stopped.
    """
    pseudo_unit = {"id": f"condition.{condition['name']}", "kind": "check",
                   "isolation": {"home": condition["home"]}}
    directories = UnitDirectories(context.run_dir, pseudo_unit)
    marker = context.marker(pseudo_unit["id"])
    process: subprocess.Popen[bytes] | None = None
    try:
        directories.create()
        process = subprocess.Popen(
            condition["argv"], cwd=context.root, env=unit_environment(context, pseudo_unit, directories),
            stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            start_new_session=True,
        )
        code = process.wait(timeout=CONDITION_TIMEOUT_SECONDS)
    except (OSError, subprocess.SubprocessError):
        code = None
    finally:
        table = process_table()
        root = process.pid if process is not None and process.returncode is None else None
        pids = attributed_processes(table, root, marker)
        stop_processes(identities_of(table, pids), unreaped=(root,) if root is not None else ())
        if process is not None and process.returncode is None:
            with contextlib.suppress(OSError, subprocess.SubprocessError):
                process.wait(timeout=KILL_WAIT_SECONDS)
        reap_adopted()
        directories.remove()
    if code == 0:
        return True
    if code == 1:
        return False
    return "unknown"


def evaluate_conditions(context: RunContext, conditions: list[dict[str, Any]]) -> dict[str, bool | str]:
    return {condition["name"]: evaluate_condition(context, condition) for condition in conditions}


def launch(context: RunContext, item: ItemRun) -> None:
    """Start an item in its own session with its output in its two log files.

    A failure to prepare or start it is recorded as its diagnostic; the item then has no process.
    """
    item.started = time.monotonic()
    item.start_offset_seconds = round(item.started - context.started, 3)
    logs = context.run_dir / "logs"
    item.directories = UnitDirectories(context.run_dir, item.unit, item.name)
    try:
        item.directories.create()
    except OSError as error:
        item.diagnostic = f"cannot create its private directories: {error.strerror or error}"
        return
    try:
        for suffix in (".out", ".err"):
            path = logs / f"{item.name}{suffix}"
            item.streams.append(open(path, "wb"))
            item.logs.append(path)
    except OSError as error:
        item.diagnostic = f"cannot write its log files: {error.strerror or error}"
        return
    if item.unit["kind"] == "unittest":
        item.records = context.run_dir / "records" / f"{item.name}.jsonl"
    command = unit_command(context, item.unit, item.records, item.shard, item.shards)
    try:
        item.process = subprocess.Popen(
            command, cwd=context.root,
            env=unit_environment(context, item.unit, item.directories, item.name, item.slots),
            stdin=subprocess.DEVNULL, stdout=item.streams[0], stderr=item.streams[1], start_new_session=True,
        )
    except OSError as error:
        item.diagnostic = f"cannot start {command[0]}: {error.strerror or error}"
        with contextlib.suppress(OSError):
            item.streams[1].write(f"run-tests: {item.diagnostic}\n".encode("utf-8", "replace"))
        return
    context.running_roots.add(item.root)


def item_status(item: ItemRun) -> str:
    """Derive an item's status from how it was stopped and its exit code."""
    if item.stopped_by is not None:
        return item.stopped_by
    if item.exit_code is None:
        return "error"
    if item.exit_code not in unit_value(item.unit, "success_exit_codes"):
        return "missing-dependency" if item.exit_code == 3 and "pytest" in item.unit["requires"] else "fail"
    return "pass"


def finish(context: RunContext, item: ItemRun, wait_status: int | None, usage: Any) -> None:
    """Record an ended item: exit code and CPU times, its leftover processes stopped and its directories removed."""
    if item.process is not None and wait_status is not None:
        context.running_roots.discard(item.root)
        code = os.waitstatus_to_exitcode(wait_status)
        item.process.returncode = code
        item.exit_code = code if code >= 0 else 128 - code
        item.user_seconds = round(usage.ru_utime, 3)
        item.system_seconds = round(usage.ru_stime, 3)
    for stream in item.streams:
        with contextlib.suppress(OSError):
            stream.close()
    stop_leftovers(context, context.marker(item.name))
    if item.directories is not None:
        item.directories.remove()
    item.ended = time.monotonic()
    item.duration_seconds = round(item.ended - (item.started if item.started is not None else item.ended), 3)
    item.status = item_status(item)


def collect_shard(item: ItemRun) -> None:
    """Read a shard's bootstrap records; a passing shard whose records are incomplete is an error.

    A shard that selects no test records nothing and still passes.
    """
    bootstrap = load_bootstrap()
    try:
        records, complete = bootstrap.read_records(item.records) if item.records is not None else ([], False)
    except OSError:
        records, complete = [], False
    item.coverage = [
        coverage_record(item.unit["id"], bootstrap.coverage_identity(item.unit["source"], record["id"]),
                        record["outcome"], record["duration_seconds"])
        for record in records
    ]
    if item.status == "pass" and not complete:
        item.status = "error"
        item.diagnostic = "its record file is unreadable or ends inside a record"


def collect_whole(context: RunContext, run: UnitRun, item: ItemRun) -> None:
    """Give an unsharded unit its item's outcome, then its counts and coverage records."""
    for name in ("status", "exit_code", "start_offset_seconds", "duration_seconds", "user_seconds",
                 "system_seconds", "logs", "diagnostic", "stopped_by", "peak_tree_rss_mib"):
        setattr(run, name, getattr(item, name))
    if run.unit["kind"] == "unittest":
        collect_unittest(run, item.records)
    elif run.unit["kind"] == "validator":
        collect_validator(run, context.results_path)
    else:
        run.coverage = [coverage_record(run.unit_id, run.unit_id, "pass" if run.status == "pass" else "fail",
                                        run.duration_seconds)]
    item.status = run.status


def aggregate_shards(run: UnitRun) -> None:
    """Combine a sharded unit's shards: union of records, summed CPU times, first start to last end."""
    started = [item for item in run.items if item.started is not None]
    if not started:
        return
    first = min(item.started for item in started if item.started is not None)
    last = max(item.ended if item.ended is not None else first for item in started)
    run.start_offset_seconds = min(item.start_offset_seconds for item in started)
    run.duration_seconds = round(last - first, 3)
    for key in ("user_seconds", "system_seconds"):
        values = [getattr(item, key) for item in started if getattr(item, key) is not None]
        setattr(run, key, round(sum(values), 3) if values else None)
    run.logs = [path for item in run.items for path in item.logs]
    run.coverage = [record for item in run.items for record in item.coverage]
    outcomes = [record["outcome"] for record in run.coverage]
    run.counts = {"ran": len(outcomes), "skipped": outcomes.count("skip"),
                  "failures": outcomes.count("fail"), "errors": outcomes.count("error")}
    peaks = [item.peak_tree_rss_mib for item in started if item.peak_tree_rss_mib is not None]
    if run.peak_tree_rss_mib is None and peaks:
        run.peak_tree_rss_mib = max(peaks)
    statuses = [item.status for item in run.items]
    failing = next((status for status in SHARD_STATUS_ORDER if status in statuses), None)
    if failing is None and "not-run" in statuses:
        failing = "interrupted"
    if failing is not None:
        run.status = failing
        culprit = next((item for item in run.items if item.status == failing), None)
        run.exit_code = culprit.exit_code if culprit is not None else None
    else:
        run.status = "pass" if run.coverage else "empty"
        run.exit_code = run.items[0].exit_code
    run.diagnostic = next((item.diagnostic for item in run.items if item.diagnostic), None)


def complete(context: RunContext, item: ItemRun, wait_status: int | None, usage: Any) -> None:
    """Finish an item, collect what it recorded and print its `done` line."""
    finish(context, item, wait_status, usage)
    if item.shard is None:
        collect_whole(context, item.owner, item)
    else:
        collect_shard(item)
    print(f"done {item.name} {item.status} {item.duration_seconds:.1f}s", file=sys.stderr, flush=True)


def admissible(item: ItemRun, running: list[ItemRun], jobs: int, memory_budget_mib: float) -> bool:
    """Tell whether an item may start beside the running ones; any item may start when none runs."""
    if not running:
        return True
    if item.exclusive or any(other.exclusive for other in running):
        return False
    if sum(other.slots for other in running) + item.slots > jobs:
        return False
    if any(item.resources & other.resources for other in running):
        return False
    return sum(other.memory_mib for other in running) + item.memory_mib <= memory_budget_mib


def sample(context: RunContext, running: list[ItemRun]) -> None:
    """Sample each running item's tree memory, each sharded unit's sum over its shards, and foreign suites."""
    table = process_table()
    totals: dict[int, tuple[UnitRun, float]] = {}
    for item in running:
        value = tree_rss_mib(attributed_processes(table, item.root, context.marker(item.name)))
        if item.peak_tree_rss_mib is None or value > item.peak_tree_rss_mib:
            item.peak_tree_rss_mib = round(value, 1)
        if item.shard is not None:
            owner, total = totals.get(id(item.owner), (item.owner, 0.0))
            totals[id(item.owner)] = (owner, total + value)
    for owner, total in totals.values():
        if owner.peak_tree_rss_mib is None or total > owner.peak_tree_rss_mib:
            owner.peak_tree_rss_mib = round(total, 1)
    foreign = len(suite_process_ids(runner_pid=os.getpid(), run_id=context.run_id))
    context.foreign_during_run = max(context.foreign_during_run, foreign)


def stop_on_timeout(context: RunContext, item: ItemRun) -> None:
    """Stop an item over its watchdog with its own processes, then collect its root."""
    item.stopped_by = "timeout"
    table = process_table()
    pids = attributed_processes(table, item.root, context.marker(item.name))
    stop_processes(identities_of(table, pids), unreaped=context.running_roots)
    _, wait_status, usage = os.wait4(item.root, 0)
    complete(context, item, wait_status, usage)


def stop_wave(context: RunContext, running: list[ItemRun]) -> None:
    """On a stop signal, stop every running item and every other owned process in one wave.

    Only the processes outside the running items count as leaked.
    """
    table = process_table()
    item_pids: set[int] = set()
    for item in running:
        item.stopped_by = "interrupted"
        item_pids |= attributed_processes(table, item.root, context.marker(item.name))
    others = owned_processes(table) - item_pids
    context.leaked_processes += sum(is_running(identity) for identity in identities_of(table, others))
    stop_processes(identities_of(table, item_pids | others), unreaped=context.running_roots)
    for item in running:
        _, wait_status, usage = os.wait4(item.root, 0)
        complete(context, item, wait_status, usage)


def plan_items(units: list[dict[str, Any]], jobs: int, mode: str) -> list[UnitRun]:
    """Return one run per unit with its items: one per shard for a sharded unittest unit in a concurrent run."""
    runs: list[UnitRun] = []
    for order, unit in enumerate(units):
        run = UnitRun(unit)
        slots = min(unit_value(unit, "slots"), jobs)
        shards = unit_value(unit, "shards") if mode == "parallel" and unit["kind"] == "unittest" else 1
        if shards > 1:
            run.items = [ItemRun(run, order, slots, shard, shards) for shard in range(shards)]
        else:
            run.items = [ItemRun(run, order, slots)]
        runs.append(run)
    return runs


def run_scheduled(context: RunContext, units: list[dict[str, Any]], jobs: int, mode: str,
                  memory_budget_mib: float) -> list[UnitRun]:
    """Run the units' items within the job slots, starting the admissible item that comes first.

    Free slots are filled at once whenever an item ends. After a stop signal no further item
    starts; the unstarted ones stay `not-run`.
    """
    runs = plan_items(units, jobs, mode)
    waiting = [item for run in runs for item in run.items]
    running: list[ItemRun] = []
    next_sample = time.monotonic()
    while waiting or running:
        if context.signals.received is not None:
            if running:
                stop_wave(context, running)
                running.clear()
            break
        for candidate in sorted(waiting, key=lambda item: item.priority(mode)):
            if context.signals.received is not None or not admissible(candidate, running, jobs, memory_budget_mib):
                continue
            waiting.remove(candidate)
            print(f"start {candidate.name}", file=sys.stderr, flush=True)
            launch(context, candidate)
            if candidate.process is None:
                complete(context, candidate, None, None)
            else:
                running.append(candidate)
                next_sample = time.monotonic()
        ended = False
        for item in list(running):
            pid, wait_status, usage = os.wait4(item.root, os.WNOHANG)
            if pid == item.root:
                running.remove(item)
                complete(context, item, wait_status, usage)
                ended = True
            elif context.signals.received is None and \
                    time.monotonic() - (item.started or 0.0) > item.unit["timeout_seconds"]:
                running.remove(item)
                stop_on_timeout(context, item)
                ended = True
        if running and time.monotonic() >= next_sample:
            sample(context, running)
            next_sample = time.monotonic() + SAMPLE_INTERVAL_SECONDS
        if not ended and running:
            time.sleep(POLL_SECONDS)
    for run in runs:
        if run.sharded:
            aggregate_shards(run)
    return runs


def coverage_record(unit_id: str, identity: str, outcome: str, duration: float | None) -> dict[str, Any]:
    return {"unit": unit_id, "identity": identity, "outcome": outcome, "duration_seconds": duration}


def collect_unittest(run: UnitRun, records_path: Path | None) -> None:
    """Read the bootstrap records: coverage, counts, and `empty` or `error` for a passing exit."""
    bootstrap = load_bootstrap()
    try:
        records, complete = bootstrap.read_records(records_path) if records_path is not None else ([], False)
    except OSError:
        records, complete = [], False
    source = run.unit["source"]
    run.coverage = [
        coverage_record(run.unit_id, bootstrap.coverage_identity(source, record["id"]), record["outcome"],
                        record["duration_seconds"])
        for record in records
    ]
    outcomes = [record["outcome"] for record in records]
    run.counts = {"ran": len(outcomes), "skipped": outcomes.count("skip"),
                  "failures": outcomes.count("fail"), "errors": outcomes.count("error")}
    if run.status == "pass":
        if not complete:
            run.status = "error"
            run.diagnostic = "its record file is unreadable or ends inside a record"
        elif not records:
            run.status = "empty"


def read_results(path: Path) -> tuple[list[tuple[str, str]], bool]:
    """Read NUL-terminated `<PASS|FAIL|SKIP><TAB><description>` records.

    Returns the complete records and whether every record was complete; a missing file
    holds no record. Raises OSError when the file exists but cannot be read.
    """
    try:
        data = path.read_bytes()
    except FileNotFoundError:
        return [], True
    parts = data.split(b"\0")
    complete = parts.pop() == b""
    records: list[tuple[str, str]] = []
    for part in parts:
        try:
            status, description = part.decode("utf-8").split("\t", 1)
        except (UnicodeDecodeError, ValueError):
            complete = False
            continue
        if status not in RESULT_OUTCOMES:
            complete = False
            continue
        records.append((status, description))
    return records, complete


def collect_validator(run: UnitRun, results_path: Path) -> None:
    """Turn the validator's results records into coverage identities `<description>#<n>`.

    The validator writes its results file on every default run, so a passing validator
    without one is an error.
    """
    missing = not os.path.lexists(results_path)
    try:
        records, complete = read_results(results_path)
    except OSError:
        records, complete = [], False
    seen: dict[str, int] = {}
    for status, description in records:
        seen[description] = seen.get(description, 0) + 1
        run.coverage.append(coverage_record(run.unit_id, f"{description}#{seen[description]}",
                                            RESULT_OUTCOMES[status], None))
    statuses = [status for status, _ in records]
    run.counts = {"ran": len(statuses), "skipped": statuses.count("SKIP"),
                  "failures": statuses.count("FAIL"), "errors": None}
    if run.status == "pass" and missing:
        run.status = "error"
        run.diagnostic = "it exited 0 without writing its results file"
    elif run.status == "pass" and not complete:
        run.status = "error"
        run.diagnostic = "its results file is unreadable or ends inside a record"


def read_text_lines(path: Path) -> list[str]:
    try:
        return path.read_bytes().decode("utf-8", "replace").splitlines()
    except OSError:
        return []


def result_times(stdout_lines: list[str]) -> list[int | None]:
    """Return, per result line of the validator's stdout, the `time_ms` line that follows it."""
    times: list[int | None] = []
    for line in stdout_lines:
        if line.startswith(RESULT_PREFIXES):
            times.append(None)
            continue
        match = TIME_LINE.fullmatch(line)
        if match and times and times[-1] is None:
            times[-1] = int(match.group(1))
    return times


def inner_counts(lines: list[str]) -> tuple[int | None, int | None]:
    """Sum `Ran N tests` lines and the `skipped=K` of the OK or FAILED line after each."""
    ran = skipped = 0
    found = False
    pending = False
    for line in lines:
        match = RAN_LINE.match(line)
        if match:
            ran += int(match.group(1))
            found = pending = True
            continue
        if pending and SUMMARY_LINE.match(line):
            pending = False
            skip = SKIPPED_FIELD.search(line)
            if skip:
                skipped += int(skip.group(1))
    return (ran, skipped) if found else (None, None)


def validator_groups(run: UnitRun | None, results_path: Path) -> list[dict[str, Any]]:
    """Name each acceptance group from the group index, time it and count its inner tests."""
    groups_dir = Path(f"{results_path}.groups")
    index_lines = read_text_lines(groups_dir / "index.tsv")
    if run is None or not index_lines:
        return []
    try:
        records, _ = read_results(results_path)
    except OSError:
        records = []
    out_log = next((path for path in run.logs if path.suffix == ".out"), None)
    times = result_times(read_text_lines(out_log)) if out_log is not None else []
    groups: list[dict[str, Any]] = []
    position = 0
    for line in index_lines:
        ordinal_text, separator, name = line.partition("\t")
        if not separator or not ordinal_text.isdigit():
            continue
        time_ms = None
        for index in range(position, len(records)):
            if records[index][1] == name:
                time_ms = times[index] if index < len(times) else None
                position = index + 1
                break
        inner_ran, inner_skipped = inner_counts(read_text_lines(groups_dir / f"{ordinal_text}.log"))
        groups.append({"ordinal": int(ordinal_text), "name": name, "time_ms": time_ms,
                       "inner_ran": inner_ran, "inner_skipped": inner_skipped})
    return groups


def git_output(root: Path, *arguments: str) -> bytes | None:
    try:
        completed = subprocess.run(
            ["git", "-C", str(root), *arguments], stdin=subprocess.DEVNULL, capture_output=True,
            env=dict(os.environ, GIT_OPTIONAL_LOCKS="0"), check=False,
        )
    except OSError:
        return None
    return completed.stdout if completed.returncode == 0 else None


def revision(root: Path) -> dict[str, Any]:
    """Return HEAD and the paths `git status` reports as changed or untracked."""
    head_output = git_output(root, "rev-parse", "HEAD")
    head = head_output.decode("ascii", "replace").strip() if head_output else None
    if head is not None and not re.fullmatch(r"[0-9a-f]{40}", head):
        head = None
    status = git_output(root, "status", "--porcelain=v1", "-z") or b""
    entries = status.split(b"\0")
    paths: list[str] = []
    index = 0
    while index < len(entries):
        entry = entries[index]
        index += 1
        if len(entry) < 4:
            continue
        paths.append(entry[3:].decode("utf-8", "replace"))
        if entry[:1] in (b"R", b"C"):
            index += 1
    return {"head": head, "dirty_paths": paths}


def tool_version(*command: str) -> str | None:
    try:
        completed = subprocess.run(list(command), stdin=subprocess.DEVNULL, capture_output=True,
                                   text=True, errors="replace", timeout=PROBE_TIMEOUT_SECONDS, check=False)
    except (OSError, subprocess.SubprocessError):
        return None
    lines = completed.stdout.strip().splitlines()
    return lines[0] if completed.returncode == 0 and lines else None


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds")


def excerpt(run: UnitRun) -> list[str]:
    """Return the last lines of a unit's output files, stdout before stderr."""
    lines: list[str] = []
    for path in run.logs:
        lines += read_text_lines(path)
    if run.diagnostic:
        lines.append(f"run-tests: {run.diagnostic}")
    return lines[-EXCERPT_LINES:]


def result_line(run: UnitRun) -> str:
    if run.status == "pass":
        return f"[PASS] {run.unit_id} {run.duration_seconds:.1f}s"
    code = "none" if run.exit_code is None else str(run.exit_code)
    return f"[FAIL] {run.unit_id} {run.duration_seconds:.1f}s {run.status} exit={code}"


def shard_report(item: ItemRun) -> dict[str, Any]:
    return {
        "index": item.shard, "status": item.status, "exit_code": item.exit_code,
        "start_offset_seconds": item.start_offset_seconds, "duration_seconds": item.duration_seconds,
        "user_seconds": item.user_seconds, "system_seconds": item.system_seconds,
        "peak_tree_rss_mib": item.peak_tree_rss_mib, "logs": [str(path) for path in item.logs],
    }


def unit_report(run: UnitRun) -> dict[str, Any]:
    slots = run.items[0].slots if run.items else min(unit_value(run.unit, "slots"), SEQUENTIAL_JOBS)
    return {
        "id": run.unit_id, "status": run.status, "exit_code": run.exit_code,
        "start_offset_seconds": run.start_offset_seconds, "duration_seconds": run.duration_seconds,
        "user_seconds": run.user_seconds, "system_seconds": run.system_seconds,
        "effective_slots": slots,
        "logs": [str(path) for path in run.logs], "peak_tree_rss_mib": run.peak_tree_rss_mib,
        "counts": run.counts, "shards": [shard_report(item) for item in run.items if item.shard is not None],
    }


def write_report(path: Path, report: dict[str, Any]) -> None:
    """Write the report through a sibling file and a rename, so it is complete or absent."""
    partial = path.with_name(path.name + ".partial")
    try:
        partial.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        os.replace(partial, path)
    except OSError:
        with contextlib.suppress(OSError):
            partial.unlink()
        raise


def summary_lines(runs: list[UnitRun], wall: float, verdict: str, reason: str | None,
                  report_path: Path, comparison: dict[str, Any] | None = None) -> list[str]:
    """Return the stdout block: results, excerpts of units that did not pass, coverage violations, summary."""
    lines = [result_line(run) for run in runs]
    for run in runs:
        if run.status != "pass":
            lines.append(f"--- {run.unit_id}: last {EXCERPT_LINES} lines ---")
            lines += excerpt(run)
    violations = comparison["violations"] if comparison is not None else []
    lines += [f"COVERAGE {item['unit']} {item['identity']} {item['kind']}" for item in violations]
    passed = sum(run.status == "pass" for run in runs)
    lines += [
        "=== All tests ===",
        f"  Units: {passed} passed, {len(runs) - passed} not passed",
        f"  Coverage: {len(violations)} violations" if comparison is not None else "  Coverage: not compared",
        f"  Wall: {wall:.3f}s; ceiling 900s: {verdict}" + (f" ({reason})" if reason else ""),
        f"  Report: {report_path}",
    ]
    return lines


def run_units(definition: dict[str, Any], arguments: argparse.Namespace,
              clock_start: tuple[float, float] | None = None) -> int:
    """Run the selected units, concurrently or one at a time in test-set order, and report them.

    `clock_start` holds the clock readings taken at the engine's first statement.
    """
    if clock_start is None:
        clock_start = read_clocks()
    started = time.monotonic()
    started_at = utc_now()
    requested_jobs(arguments)
    units = selected_units(definition, arguments.only)
    conditions = read_conditions(ROOT)
    setting = interpreter_setting()
    report_dir = checked_report_dir(arguments.report_dir)
    interpreter, problems = check_preconditions(ROOT, units, setting)
    if problems or interpreter is None:
        for problem in problems:
            print(f"ERROR: {problem}", file=sys.stderr)
        return exit_code(precondition_failed=True)
    try:
        lock, holder = acquire_lock(ROOT)
    except LockUnusable as error:
        print(f"ERROR: {error}", file=sys.stderr)
        return exit_code(precondition_failed=True)
    if lock is None:
        print(f"ERROR: {holder}", file=sys.stderr)
        return exit_code(lock_held=True)
    signals = SignalState()
    reaper = ChildSubreaper()
    try:
        signals.install()
        reaper.enable()
        run_dir = create_run_directory(report_dir, interpreter)
        run_id = str(uuid.uuid4())
        context = RunContext(ROOT, run_dir, interpreter, started, run_id, signals)
        host = collect_host(ROOT, definition, runner_pid=os.getpid(), run_id=run_id)
        jobs, jobs_source = resolve_jobs(arguments, host)
        mode = "sequential" if arguments.sequential or jobs == SEQUENTIAL_JOBS else "parallel"
        if arguments.sequential:
            jobs = SEQUENTIAL_JOBS
        selection = "partial" if arguments.only is not None else "full"
        host["conditions"] = evaluate_conditions(context, conditions)
        report: dict[str, Any] = {
            "schema_version": 1, "run_id": run_id, "mode": mode, "selection": selection,
            "jobs": jobs, "jobs_source": jobs_source, "revision": revision(ROOT), "host": host,
            "interpreter": {"path": interpreter.path, "version": interpreter.version,
                            "pytest_version": interpreter.pytest_version},
            "tools": {"bash": tool_version("bash", "--version"), "git": tool_version("git", "--version")},
            "started_at": started_at,
        }
        if mode == "sequential":
            print(SEQUENTIAL_BANNER, file=sys.stderr, flush=True)
        runs = run_scheduled(context, units, jobs, mode, MEMORY_ADMISSION_SHARE * host["mem_available_mib"])
        stop_leftovers(context, None)
        if context.leaked_processes:
            print(f"WARNING: {context.leaked_processes} leaked processes stopped", file=sys.stderr, flush=True)
        clock_end = read_clocks()
        wall_delta = clock_end[0] - clock_start[0]
        suspended_seconds = (clock_end[1] - clock_start[1]) - wall_delta
        wall = round(wall_delta, 3)
        # The clocks are read one after the other, so the boot-time interval can come out a
        # fraction of a millisecond shorter than the wall interval; the recorded boot time is
        # the wall time plus the non-negative gap, while the verdict sees the true gap.
        boottime = round(wall + round(max(0.0, suspended_seconds), 3), 3)
        verdict_boottime = wall + suspended_seconds
        host["other_suite_processes_during_run"] = context.foreign_during_run
        if context.foreign_during_run > 0:
            host["quiet"] = False
        units_passed = all(run.status == "pass" for run in runs)
        limits = {"limit_seconds": definition["ceiling_seconds"], "warning_seconds": definition["warning_seconds"]}
        validator = next((run for run in runs if run.unit["kind"] == "validator"), None)
        report.update({
            "units": [unit_report(run) for run in runs],
            "validator_groups": validator_groups(validator, context.results_path),
            "coverage": [record for run in runs for record in run.coverage],
        })
        comparison, comparison_failed = automatic_comparison(definition, report, selection,
                                                             interrupted=signals.received is not None)
        coverage_violation = bool(comparison and comparison["violations"])

        def outcome() -> tuple[str, str | None, int]:
            verdict, reason = ceiling_verdict(
                interrupted=signals.received is not None, mode=mode, selection=selection,
                jobs_source=jobs_source, reference=host["reference"], quiet=host["quiet"],
                wall_seconds=wall, boottime_seconds=verdict_boottime, **limits)
            code = exit_code(interrupted_by=signals.received, units_passed=units_passed,
                             coverage_violation=coverage_violation, verdict=verdict)
            if comparison_failed and code in (0, EXIT_CEILING):
                code = EXIT_USAGE
            return verdict, reason, code

        verdict, reason, code = outcome()
        report.update({
            "ended_at": utc_now(), "wall_seconds": wall, "boottime_seconds": boottime,
            "ceiling": dict(limits, verdict=verdict, reason=reason),
            "coverage_comparison": comparison, "leaked_processes": context.leaked_processes, "exit_code": code,
        })
        # Keep the documented key order of the report.
        report = {key: report[key] for key in REPORT_KEY_ORDER}
        report_path = run_dir / "report.json"
        try:
            write_report(report_path, report)
            late = outcome()
            if late != (verdict, reason, code):
                verdict, reason, code = late
                report["ceiling"] = dict(limits, verdict=verdict, reason=reason)
                report["exit_code"] = code
                write_report(report_path, report)
        except OSError as error:
            print(f"ERROR: cannot write the report {report_path}: {error.strerror or error}", file=sys.stderr)
            return exit_code(precondition_failed=True)
        print("\n".join(summary_lines(runs, wall, verdict, reason, report_path, comparison)), flush=True)
        message = ceiling_message(verdict, wall, definition["ceiling_seconds"])
        if message is not None:
            print(message, file=sys.stderr, flush=True)
        if units_passed and not coverage_violation and not comparison_failed and signals.received is None \
                and report_dir is None and not arguments.keep:
            shutil.rmtree(run_dir, ignore_errors=True)
        return code
    finally:
        reaper.restore()
        signals.restore()
        lock.release()


def automatic_comparison(definition: dict[str, Any], report: dict[str, Any], selection: str, *,
                         interrupted: bool) -> tuple[dict[str, Any] | None, bool]:
    """Compare a finished full run with the committed coverage baseline, when one exists.

    Returns the report's `coverage_comparison` (null without a comparison) and whether the
    baseline or the tree could not be read, which is reported as an `ERROR:` line.
    """
    path = ROOT / BASELINE
    if selection != "full" or interrupted or not path.exists():
        return None, False
    try:
        baseline = validate_baseline(read_json_file(path, BASELINE), ROOT)
        violations, relaxed = compare_coverage(baseline, report, ROOT, definition)
    except (DefinitionError, InventoryError) as error:
        print(f"ERROR: coverage not compared: {error}", file=sys.stderr, flush=True)
        return None, True
    return {
        "baseline_revision": baseline["revision"], "relaxed_conditions": relaxed,
        "violations": [{"unit": unit_id, "identity": identity, "kind": kind} for unit_id, identity, kind in violations],
    }, False


_BOOTSTRAP: ModuleType | None = None


def load_bootstrap() -> ModuleType:
    """Load the unit bootstrap next to this engine, which shares the record reader.

    No bytecode is written, so a test run leaves the checkout unchanged.
    """
    global _BOOTSTRAP
    if _BOOTSTRAP is None:
        path = Path(__file__).resolve().with_name("run_tests_unit.py")
        spec = importlib.util.spec_from_file_location("run_tests_unit", path)
        if spec is None or spec.loader is None:
            raise ImportError(f"cannot load {path}")
        module = importlib.util.module_from_spec(spec)
        previous = sys.dont_write_bytecode
        sys.dont_write_bytecode = True
        try:
            spec.loader.exec_module(module)
        finally:
            sys.dont_write_bytecode = previous
        _BOOTSTRAP = module
    return _BOOTSTRAP


def compare_command(baseline_value: str, report_value: str, definition: dict[str, Any]) -> int:
    """`--compare-coverage`: print each violation to stdout; exit 0, 1 or 2."""
    try:
        baseline = relabelled(baseline_value, lambda: validate_baseline(
            read_json_file(Path(baseline_value), baseline_value), ROOT))
        report = relabelled(report_value, lambda: validate_report(read_json_file(Path(report_value), report_value)))
        violations, relaxed = compare_coverage(baseline, report, ROOT, definition)
    except (DefinitionError, InventoryError) as error:
        print(f"ERROR: {error}", file=sys.stderr)
        return EXIT_USAGE
    for name in relaxed:
        print(f"relaxed condition: {name}", file=sys.stderr)
    for unit_id, identity, kind in violations:
        print(f"{unit_id} {identity} {kind}")
    return EXIT_UNIT_FAILED if violations else 0


def baseline_refusals(report: dict[str, Any], root: Path) -> list[str]:
    """Return why a report cannot become a baseline of the checkout at root."""
    problems: list[str] = []
    recorded = report.get("revision")
    head_output = git_output(root, "rev-parse", "HEAD")
    head = head_output.decode("ascii", "replace").strip() if head_output else None
    if not isinstance(recorded, dict) or recorded.get("head") is None or recorded.get("head") != head:
        problems.append(f"the report's revision is not HEAD {head}")
    elif recorded.get("dirty_paths"):
        problems.append("the report was taken from a dirty tree: " + ", ".join(map(str, recorded["dirty_paths"])))
    current = revision(root)
    if current["head"] is None:
        problems.append("the checkout has no readable HEAD")
    if current["dirty_paths"]:
        problems.append("the tree is dirty: " + ", ".join(current["dirty_paths"]))
    if report.get("mode") != "sequential":
        problems.append(f"the report's mode is {report.get('mode')!r}, not sequential")
    if report.get("selection") != "full":
        problems.append(f"the report's selection is {report.get('selection')!r}, not full")
    failed = [unit["id"] for unit in report["units"] if unit.get("status") != "pass"]
    if failed:
        problems.append("units did not pass: " + ", ".join(failed))
    conditions = report["host"]["conditions"]
    unknown = sorted(name for name, value in conditions.items() if value == "unknown")
    if unknown:
        problems.append("conditions are unknown: " + ", ".join(unknown))
    missing = [entry["name"] for entry in read_conditions(root) if entry["name"] not in conditions]
    if missing:
        problems.append("conditions are missing from the report: " + ", ".join(missing))
    interpreter = report.get("interpreter")
    if not isinstance(interpreter, dict) or not isinstance(interpreter.get("version"), str) or not interpreter["version"]:
        problems.append("the report names no interpreter version")
    return problems


def write_baseline(report_value: str, output_value: str, previous_value: str | None) -> int:
    """`--write-baseline`: write a coverage baseline from a passing full report of the clean HEAD.

    Refusals exit 2 and write nothing. With `--previous`, the previous approved changes are
    copied and a baseline that loses coverage of the previous one is refused with exit 1.
    """
    output = Path(output_value)
    try:
        if output.exists() or output.is_symlink():
            raise UsageError(f"{output_value} already exists; a baseline is never overwritten")
        report = relabelled(report_value, lambda: validate_report(read_json_file(Path(report_value), report_value)))
        previous = None
        if previous_value is not None:
            previous = relabelled(previous_value, lambda: validate_baseline(
                read_json_file(Path(previous_value), previous_value), ROOT))
        problems = baseline_refusals(report, ROOT)
        if problems:
            raise UsageError(f"{report_value} cannot become a baseline: " + "; ".join(problems))
        baseline = {
            "schema_version": 1, "revision": report["revision"]["head"],
            "interpreter_version": report["interpreter"]["version"],
            "units": [unit["id"] for unit in report["units"]],
            "runtime": [{"unit": record["unit"], "identity": record["identity"], "outcome": record["outcome"]}
                        for record in report["coverage"]],
            "validator_groups": [{"name": group["name"], "inner_ran": group.get("inner_ran"),
                                  "inner_skipped": group.get("inner_skipped")} for group in report["validator_groups"]],
            "static": static_inventory(ROOT),
            "environment": dict(report["host"]["conditions"]),
            "approved_changes": [] if previous is None else list(previous["approved_changes"]),
        }
        relabelled(output_value, lambda: validate_baseline(json.loads(json.dumps(baseline)), ROOT))
    except (UsageError, DefinitionError, InventoryError) as error:
        print(f"ERROR: {error}", file=sys.stderr)
        return EXIT_USAGE
    if previous is not None:
        losses = baseline_losses(previous, baseline, Approvals(baseline["approved_changes"]), compare_skips=True)
        if losses:
            for loss in losses:
                print(f"coverage lost: {loss}", file=sys.stderr)
            print(f"ERROR: the new baseline loses {len(losses)} items of {previous_value} without an approved change",
                  file=sys.stderr)
            return EXIT_UNIT_FAILED
    try:
        with open(output, "x", encoding="utf-8") as handle:
            handle.write(json.dumps(baseline, ensure_ascii=False, indent=2) + "\n")
    except OSError as error:
        print(f"ERROR: cannot write {output_value}: {error.strerror or error}", file=sys.stderr)
        return EXIT_USAGE
    return 0


class UsageParser(argparse.ArgumentParser):
    """Argument parser whose usage errors exit 2 with a stderr message."""

    def error(self, message: str) -> NoReturn:
        self.print_usage(sys.stderr)
        self.exit(EXIT_USAGE, f"ERROR: {message}\n")


def build_parser() -> UsageParser:
    parser = UsageParser(
        prog="run-tests.sh",
        description="Run the repository test set defined in scripts/test-set.json.",
        allow_abbrev=False,
    )
    listing = parser.add_mutually_exclusive_group()
    listing.add_argument(
        "--list", action="store_true",
        help="print `id kind expected_seconds slots shards` per unit and exit",
    )
    listing.add_argument(
        "--static-inventory", action="store_true",
        help="print every test method found by parsing the test sources, as JSON, and exit",
    )
    listing.add_argument(
        "--compare-coverage", nargs=2, metavar=("BASELINE", "REPORT"),
        help="compare a report and the current tree with a coverage baseline and print each violation",
    )
    listing.add_argument(
        "--write-baseline", nargs=2, metavar=("REPORT", "OUTPUT"),
        help="write a coverage baseline from a passing full report of the clean HEAD; never overwrites OUTPUT",
    )
    parser.add_argument("--previous", metavar="BASELINE",
                        help="with --write-baseline: keep the approved changes of BASELINE and refuse to lose its coverage")
    parser.add_argument("--jobs", metavar="N",
                        help="job slots (1-64, larger values count as 64); overrides ORCHESTRAIL_TEST_JOBS, "
                             "default the usable CPUs")
    parser.add_argument("--sequential", action="store_true",
                        help="run the units one at a time in test-set order, without shards")
    parser.add_argument("--only", metavar="ID[,ID...]", help="run only the named units")
    parser.add_argument("--report-dir", metavar="DIR",
                        help="keep the run directory at DIR, which must not exist or be empty")
    parser.add_argument("--keep", action="store_true",
                        help="keep the temporary run directory after a passing run")
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    clock_start = read_clocks()
    parser = build_parser()
    arguments = parser.parse_args(argv)
    if arguments.previous is not None and arguments.write_baseline is None:
        parser.error("--previous requires --write-baseline")
    try:
        definition, _tracked = load_definition(ROOT)
    except DefinitionError as error:
        print(f"ERROR: {error}", file=sys.stderr)
        return EXIT_USAGE
    if arguments.list:
        for line in list_lines(definition):
            print(line)
        return 0
    if arguments.static_inventory:
        try:
            inventory = static_inventory(ROOT)
        except DefinitionError as error:
            print(f"ERROR: {error}", file=sys.stderr)
            return EXIT_USAGE
        except InventoryError as error:
            print(f"ERROR: {error}", file=sys.stderr)
            return EXIT_PRECONDITION
        print(json.dumps(inventory, ensure_ascii=False, indent=2))
        return 0
    if arguments.compare_coverage is not None:
        return compare_command(*arguments.compare_coverage, definition)
    if arguments.write_baseline is not None:
        return write_baseline(*arguments.write_baseline, arguments.previous)
    try:
        return run_units(definition, arguments, clock_start)
    except (UsageError, DefinitionError) as error:
        print(f"ERROR: {error}", file=sys.stderr)
        return exit_code(usage_error=True)


if __name__ == "__main__":
    sys.exit(main())
