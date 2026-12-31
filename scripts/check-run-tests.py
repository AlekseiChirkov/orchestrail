#!/usr/bin/env python3
"""Acceptance suite for the test runner and its test-set definition.

Covers the launcher `scripts/run-tests.sh`, the engine `scripts/run-tests.py`, the unit
bootstrap `scripts/run_tests_unit.py` and the tracked definition `scripts/test-set.json`:
definition validation, the command line, the delivered unit list, the completeness of the
definition against the tracked suites of the repository, the bootstrap's parity with
direct execution, its test records and its shard selection, and the sequential execution
of the units with their preconditions, statuses, coverage records, report, output, exit
codes and lock, and the runner's ownership of the processes it starts: private temporary
and home directories, sessions and the unit marker, stopped and counted leaked processes,
signals, watchdogs and the memory of a unit's process tree; the wall and boot clocks,
the host facts, the test conditions and the ceiling verdict of a run; the static test
inventory, which parses test sources and here-documents without importing or running them;
and the coverage baseline: writing it from a passing report of a clean checkout, comparing
a report against it with approved changes and condition relaxations, the comparison after
every full run, and the history check, which fails when the current baseline loses coverage
that any committed version of it recorded. For the contract validator it covers the opt-in
results file, acceptance group logs and timing lines and the focused flags' indifference to
them, and its acceptance scheduler: the job count and its validation, the default job
count from the usable CPUs and the cgroup CPU quota, the bound on running groups, the
classification gate, the replay of each group's streams and records at its block, a missing
worker record, worker timing, the inline path before bash 5.1, a persistent wait failure,
a worker group reading the terminal, groups registered from their literal result text and
the rejection of any other text, and the containment of group process trees at the end
of the region and on interrupts; and the real acceptance region run over stub test programs:
results in order when groups end in reverse order, the one-job path in the validator's own
shell with the four-job stdout, binary output, failing programs in every wrapper form, the
validator's standard input and the parallel table. For concurrent runs it covers the job
count and its sources, job slots, exclusive units, shared resource tokens, memory
admission, the longest-first start order, shards of a unittest unit, and the concurrent
forms of log separation, process ownership, stop signals and the sequential fallback.
Finally it reads the operating documentation: the runner sections of the runbook, the
scripts index, the operating manual and the golden-run manual must state the all-tests
command, the ceiling and its verdicts, the measurement procedure, the reference host and
interpreters with their pytest provisioning, the sequential fallback, every runner option
and exit code, the coverage baseline, approved-change and review procedures and the two
inventory suites, the runbook must state measured run times and keep its command keys, and
no document may claim the former 34–52 minute runtime.

Concurrent fixtures record the start and end of each unit in a journal file and hold each
other through handshake files, so overlaps are read from the order of journal lines and of
the runner's progress lines, never from measured times.

Ceiling verdicts, host facts and CPU counts are checked on the engine's functions with a
fake /proc and cgroup tree. Runs whose clock, job count or host readings are replaced
start the fixture's engine through a small driver program in a separate process, which
also limits suite-process detection to the fixture's own processes, so other suites on
the host never change a fixture's outcome.

Coverage comparisons read hand-written baselines and reports of a committed fixture
checkout; baseline writing and the comparison after a full run use real fixture runs. The
history check reads committed baseline versions with read-only git: on this checkout it is
one test, and history fixtures run that test from a copy of this suite inside their own
temporary repositories.

Every fixture runs in its own temporary git checkout holding a copy of the runner and a
synthetic definition whose units only write marker files, in an environment from which
every `ORCHESTRAIL_TEST_*` variable is removed. Bootstrap fixtures add small unittest
programs that run once directly and once through the bootstrap with the same interpreter
flags. Units that start background processes use helper programs from the fixture's own
directory and coordinate through handshake files; a teardown guard stops any process a
fixture leaves behind and fails that test. No fixture starts a complete contract validator
run or touches the checkout that runs this suite: validator fixtures run a script assembled from
the validator's prefix through its result helpers, optionally its acceptance scheduler, stub
results or its real acceptance region over stub test programs, and its summary block, or a copy of the validator for its focused flags or its
version-warning fixture, in a temporary directory without its tests.

Usage: python3 -I scripts/check-run-tests.py [-v] [unittest arguments]
Exit 0 = every check passed, 1 = at least one failure.
Standalone; Python 3.11+ standard library and git.
"""

from __future__ import annotations

import builtins
import contextlib
import errno
import fcntl
import functools
import hashlib
import importlib.util
import io
import itertools
import json
import os
from pathlib import Path
import re
import runpy
import shlex
import shutil
import signal
import subprocess
import sys
import tempfile
import termios
import time
from types import ModuleType
from typing import Any, Callable, Iterable, Iterator
import unittest
from unittest import mock
import uuid


SOURCE_ROOT = Path(__file__).resolve().parents[1]
DEFINITION_REL = "scripts/test-set.json"
LAUNCHER_REL = "scripts/run-tests.sh"
ENGINE_REL = "scripts/run-tests.py"
BOOTSTRAP_REL = "scripts/run_tests_unit.py"
# The entry points resolve TMPDIR through this helper before anything else runs.
TMPDIR_HELPER_REL = "scripts/physical-tmpdir.sh"
RUNNER_FILES = (LAUNCHER_REL, ENGINE_REL, BOOTSTRAP_REL, TMPDIR_HELPER_REL)
INTERPRETERS_REL = "scripts/fixture_interpreters.py"
BASH = runpy.run_path(str(SOURCE_ROOT / INTERPRETERS_REL))["BASH"]
GIT = shutil.which("git") or "git"
TEST_VARIABLE_PREFIX = "ORCHESTRAIL_TEST_"
WATCHDOG_SECONDS = 120

EXCLUDED_MATRIX = {
    "path": "scripts/audit-git-matrix/run.sh",
    "reason": "needs Docker and network access; standalone container matrix",
}
EXCLUDED_CODEGRAPH_ACCEPTANCE = {
    "path": "scripts/check-codegraph-acceptance.py",
    "reason": "requires a verified release bundle or captured harness evidence",
}

# The initial units in report order: id, kind, argv, requires and the starting values
# that differ from the defaults (slots 1, shards 1, exclusive false, memory 512 MiB,
# timeout twice the expected seconds with a minimum of 600, expected 300 when unmeasured).
STARTING_UNITS: tuple[tuple[str, str, tuple[str, ...], tuple[str, ...], dict[str, Any]], ...] = (
    ("contract-validator", "validator", ("bash", "scripts/validate-contracts.sh"), (),
     {"slots": 4, "memory_mib": 2048, "expected_seconds": 1500, "timeout_seconds": 3600}),
    ("golden-runs", "unittest", ("{python}", "-I", "tests/golden-runs.py"), ("pytest",),
     {"expected_seconds": 720, "memory_mib": 1024}),
    ("context-tiering", "unittest", ("{python}", "-I", "scripts/check-context-tiering.py"), (),
     {"expected_seconds": 75}),
    ("lint-instructions-suite", "unittest",
     ("{python}", "-I", "scripts/check-lint-instructions.py"), (), {"expected_seconds": 110}),
    ("context-pack", "unittest", ("{python}", "-I", "scripts/check-context-pack.py"), (),
     {"expected_seconds": 35}),
    ("controller-step", "unittest", ("{python}", "-I", "scripts/check-controller-step.py"), (),
     {"expected_seconds": 120}),
    ("inventory-amendment", "unittest",
     ("{python}", "-I", "scripts/check-inventory-amendment.py"), (), {"expected_seconds": 75}),
    ("knowledge-inventory", "unittest",
     ("{python}", "-I", "scripts/check-knowledge-inventory.py"), (), {"expected_seconds": 10}),
    ("repo-set", "unittest", ("{python}", "scripts/check-repo-set.py"), (),
     {"expected_seconds": 5}),
    ("audit-instructions-suite", "unittest",
     ("{python}", "-I", "scripts/check-audit-instructions.py"), (), {}),
    ("deploy-skills", "unittest", ("{python}", "-I", "scripts/check-deploy-skills.py"), (), {}),
    ("finalization-coordinator", "unittest", ("{python}", "scripts/check-phase-finalize.py"), (), {}),
    ("finalization-safety", "unittest", ("{python}", "scripts/check-finalization-safety.py"),
     (), {}),
    ("finalization-workflow", "unittest",
     ("{python}", "scripts/check-finalization-workflow.py"), (), {}),
    ("spec-draft-contract", "check", ("bash", "scripts/check-spec-draft.sh"), (),
     {"expected_seconds": 1}),
    ("lint-instructions", "check", ("{python}", "-I", "scripts/lint-instructions.py"), (),
     {"expected_seconds": 15}),
    ("measure-context", "check",
     ("bash", "scripts/measure-context.sh", "check", "--root", "."), (),
     {"expected_seconds": 1}),
    ("run-tests-suite", "unittest", ("{python}", "-I", "scripts/check-run-tests.py"), (),
     {"expected_seconds": 120}),
    ("capture-output", "unittest", ("{python}", "-I", "scripts/check-capture-output.py"), (),
     {"expected_seconds": 150, "exclusive": True}),
)

# Units added after the initial set, in report order after it: id, kind, argv and requires.
# A new tracked suite is registered with its starting values before measurement.
ADDED_UNITS: tuple[tuple[str, str, tuple[str, ...], tuple[str, ...]], ...] = (
    ("delivery-state", "unittest", ("{python}", "scripts/check-delivery-state.py"), ()),
    ("delivery-git", "unittest", ("{python}", "scripts/check-delivery-git.py"), ()),
    ("delivery-closure", "unittest", ("{python}", "scripts/check-delivery-closure.py"), ()),
    ("delivery-host", "unittest", ("{python}", "scripts/check-delivery-host.py"), ()),
    ("delivery-workflows", "unittest", ("{python}", "scripts/check-delivery-workflows.py"), ()),
    ("delivery-handoffs", "unittest", ("{python}", "scripts/check-delivery-handoffs.py"), ()),
    ("validate-task-contract", "check", ("bash", "scripts/check-validate-task.sh"), ()),
    ("scoped-verification", "unittest", ("{python}", "-I", "scripts/check-scoped-verification.py"), ()),
    ("codegraph-release", "unittest", ("{python}", "-I", "scripts/check-codegraph-release.py"), ()),
    ("codegraph-release-safety", "unittest", ("{python}", "-I", "scripts/check-codegraph-release-safety.py"), ()),
    ("codegraph-scope", "unittest", ("{python}", "-I", "scripts/check-codegraph-scope.py"), ()),
    ("codegraph-cache", "unittest", ("{python}", "-I", "scripts/check-codegraph-cache.py"), ()),
    ("codegraph-navigation", "unittest", ("{python}", "-I", "scripts/check-codegraph-navigation.py"), ()),
    ("codegraph-acceptance-tests", "unittest", ("{python}", "-I", "scripts/check-codegraph-acceptance-tests.py"), ()),
    ("finalization-record", "unittest", ("{python}", "scripts/check-finalization-record.py"), ()),
    ("delivery-locks", "unittest", ("{python}", "scripts/check-delivery-locks.py"), ()),
    ("delivery-workspace", "unittest", ("{python}", "scripts/check-delivery-workspace.py"), ()),
    ("delivery-numbers", "unittest", ("{python}", "scripts/check-delivery-numbers.py"), ()),
    ("delivery-integration", "unittest", ("{python}", "scripts/check-delivery-integration.py"), ()),
    ("delivery-knowledge", "unittest", ("{python}", "scripts/check-delivery-knowledge.py"), ()),
    ("finalization-worktree", "unittest", ("{python}", "scripts/check-finalization-worktree.py"), ()),
    ("delivery-rebuild", "unittest", ("{python}", "scripts/check-delivery-rebuild.py"), ()),
    ("delivery-cleanup", "unittest", ("{python}", "scripts/check-delivery-cleanup.py"), ()),
    ("composite-branch-model", "check", ("bash", "scripts/check-composite-branch-model.sh"), ()),
    ("composite-run", "unittest", ("{python}", "scripts/check-composite-run.py"), ()),
    ("decomposition", "unittest", ("{python}", "scripts/check-decomposition.py"), ()),
    ("delivery-deployment", "unittest", ("{python}", "scripts/check-delivery-deployment.py"), ()),
    ("effort-policy", "check", ("{python}", "scripts/check-effort-policy.py"), ()),
    ("repair-episode", "unittest", ("{python}", "scripts/check-repair-episode.py"), ()),
    ("testing-candidate", "unittest", ("{python}", "scripts/check-testing-candidate.py"), ()),
    ("testing-evidence", "unittest", ("{python}", "scripts/check-testing-evidence.py"), ()),
    ("testing-methods", "unittest", ("{python}", "scripts/check-testing-methods.py"), ()),
    ("testing-pilot", "unittest", ("{python}", "scripts/check-testing-pilot.py"), ()),
    ("testing-policy", "unittest", ("{python}", "scripts/check-testing-policy.py"), ()),
    ("testing-report", "unittest", ("{python}", "scripts/check-testing-report.py"), ()),
    ("testing-validation", "unittest", ("{python}", "scripts/check-testing-validation.py"), ()),
    ("testing-workflows", "unittest", ("{python}", "scripts/check-testing-workflows.py"), ()),
    ("gen-docs", "unittest", ("{python}", "scripts/check-gen-docs.py"), ()),
    ("runtime-qualification", "unittest", ("{python}", "scripts/check-runtime-qualification.py"), ()),
    ("testing-advisory", "unittest", ("{python}", "scripts/check-testing-advisory.py"), ()),
    ("parallel-execution", "unittest", ("{python}", "scripts/check-parallel-execution.py"), ()),
    ("install", "unittest", ("{python}", "scripts/check-install.py"), ()),
    ("dry-run", "unittest", ("{python}", "scripts/check-dry-run.py"), ()),
    ("example", "check", ("{python}", "scripts/check-example.py"), ()),
    ("public-readiness", "check", ("{python}", "scripts/check-public-readiness.py"), ()),
    ("delivery-cost", "unittest", ("{python}", "-I", "scripts/check-delivery-cost.py"), ()),
    ("obligation-coverage", "unittest", ("{python}", "-I", "scripts/check-obligation-coverage.py"), ()),
    ("context-query", "unittest", ("{python}", "-I", "scripts/check-context-query.py"), ()),
    ("context-boundary", "unittest", ("{python}", "-I", "scripts/check-context-boundary.py"), ()),
    ("context-reads", "unittest", ("{python}", "-I", "scripts/check-context-reads.py"), ()),
    ("retro-closure", "unittest", ("{python}", "-I", "scripts/check-retro-closure.py"), ()),
    ("retro-events", "unittest", ("{python}", "-I", "scripts/check-retro-events.py"), ()),
    ("retro-sweep", "unittest", ("{python}", "-I", "scripts/check-retro-sweep.py"), ()),
    ("retro-observer", "unittest", ("{python}", "-I", "scripts/check-retro-observer.py"), ()),
    ("recovery-decision", "unittest", ("{python}", "-I", "scripts/check-recovery-decision.py"), ()),
    ("recovery-runtime", "unittest", ("{python}", "-I", "scripts/check-recovery-runtime.py"), ()),
    ("recovery-records", "unittest", ("{python}", "-I", "scripts/check-recovery-records.py"), ()),
    ("recovery-provider", "unittest", ("{python}", "-I", "scripts/check-recovery-provider.py"), ()),
    ("recovery-resume", "unittest", ("{python}", "-I", "scripts/check-recovery-resume.py"), ()),
    ("recovery", "unittest", ("{python}", "-I", "scripts/check-recovery.py"), ()),
    ("economics-protocol", "unittest", ("{python}", "-I", "scripts/check-economics-protocol.py"), ()),
    ("economics-ledger", "unittest", ("{python}", "-I", "scripts/check-economics-ledger.py"), ()),
    ("economics-statistics", "unittest", ("{python}", "-I", "scripts/check-economics-statistics.py"), ()),
    ("economics-planning", "unittest", ("{python}", "-I", "scripts/check-economics-planning.py"), ()),
    ("economics-decision", "unittest", ("{python}", "-I", "scripts/check-economics-decision.py"), ()),
    ("economics-report", "unittest", ("{python}", "-I", "scripts/check-economics-report.py"), ()),
    ("retro-triage", "unittest", ("{python}", "-I", "scripts/check-retro-triage.py"), ()),
    ("retro-assessment", "unittest", ("{python}", "-I", "scripts/check-retro-assessment.py"), ()),
    ("retro-trials", "unittest", ("{python}", "-I", "scripts/check-retro-trials.py"), ()),
    ("retro-audit", "unittest", ("{python}", "-I", "scripts/check-retro-audit.py"), ()),
    ("retro-summary", "unittest", ("{python}", "-I", "scripts/check-retro-summary.py"), ()),
    ("retro-journal", "unittest", ("{python}", "-I", "scripts/check-retro-journal.py"), ()),
    ("retro-review", "unittest", ("{python}", "-I", "scripts/check-retro-review.py"), ()),
    ("retro-review-command", "unittest", ("{python}", "-I", "scripts/check-retro-review-command.py"), ()),
)
DEFINED_UNITS = tuple((unit_id, kind, argv, requires) for unit_id, kind, argv, requires, _ in STARTING_UNITS) \
    + ADDED_UNITS


def starting_values(overrides: dict[str, Any]) -> dict[str, Any]:
    """Return the complete starting values of one initial unit."""
    expected = overrides.get("expected_seconds", 300)
    values: dict[str, Any] = {
        "slots": 1,
        "shards": 1,
        "exclusive": False,
        "resources": [],
        "isolation": {"home": "inherit"},
        "memory_mib": 512,
        "expected_seconds": expected,
        "timeout_seconds": max(600, 2 * expected),
        "success_exit_codes": [0],
    }
    values.update(overrides)
    return values


def scrubbed_environment(**extra: str) -> dict[str, str]:
    """Return the caller's environment without any test-runner variable."""
    environment = {
        name: value for name, value in os.environ.items()
        if not name.startswith(TEST_VARIABLE_PREFIX)
    }
    environment.update(extra)
    return environment


def git_environment() -> dict[str, str]:
    """Return an environment that keeps fixture git commands away from user settings."""
    return scrubbed_environment(
        GIT_CONFIG_GLOBAL=os.devnull,
        GIT_CONFIG_NOSYSTEM="1",
        GIT_AUTHOR_NAME="Fixture Author",
        GIT_AUTHOR_EMAIL="fixture@example.invalid",
        GIT_COMMITTER_NAME="Fixture Author",
        GIT_COMMITTER_EMAIL="fixture@example.invalid",
    )


def definition_error_pattern(json_path: str, rule: str) -> re.Pattern[str]:
    """Match the one-line diagnostic naming the definition, the JSON path and the rule."""
    return re.compile(
        r"^ERROR: " + re.escape(DEFINITION_REL) + r": " + re.escape(json_path)
        + r": " + re.escape(rule) + r"(?:$|[: ])",
        re.MULTILINE,
    )


class Fixture:
    """A temporary git checkout with a copy of the runner and synthetic units."""

    def __init__(self, test: unittest.TestCase) -> None:
        directory = tempfile.TemporaryDirectory(prefix="run-tests-fixture-")
        test.addCleanup(directory.cleanup)
        base = Path(directory.name)
        self.root = base / "checkout"
        self.markers = base / "markers"
        self.root.mkdir()
        self.markers.mkdir()
        for relative in RUNNER_FILES:
            source = SOURCE_ROOT / relative
            if source.is_file():
                target = self.root / relative
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(source, target)
        self.write("scripts/validate-contracts.sh", self._shell_unit("validator") + "# runs tests/referenced.py\n")
        self.write("scripts/check-sample.py", self._python_unit("sample-suite"))
        self.write("scripts/check-sample.sh", self._shell_unit("sample-check"))
        self.write("tests/referenced.py", "print('referenced')\n")
        self.write("tests/fixtures/nested-helper.py", "print('nested')\n")
        self.write("tools/matrix.sh", "#!/bin/bash\nexit 0\n")
        self.git("init", "-q")
        self.git("add", "-A")
        self.git("commit", "-q", "--no-gpg-sign", "-m", "fixture")
        self.write_definition(base_definition())

    def _shell_unit(self, name: str) -> str:
        return f"#!/bin/bash\n: > '{self.markers / name}.started'\n"

    def _python_unit(self, name: str) -> str:
        return (
            "import pathlib\nimport unittest\n\n"
            f"pathlib.Path({str(self.markers / name)!r} + '.started').touch()\n\n\n"
            "class SampleTest(unittest.TestCase):\n"
            "    def test_sample(self):\n"
            "        self.assertEqual(1, 1)\n\n\n"
            "if __name__ == '__main__':\n"
            "    unittest.main()\n"
        )

    def write(self, relative: str, text: str) -> Path:
        path = self.root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        return path

    def track(self, relative: str, text: str) -> Path:
        path = self.write(relative, text)
        self.git("add", "--", relative)
        return path

    def write_definition(self, definition: Any) -> None:
        self.write(DEFINITION_REL, json.dumps(definition, ensure_ascii=False, indent=2) + "\n")

    def git(self, *arguments: str) -> None:
        subprocess.run(
            [GIT, *arguments], cwd=self.root, env=git_environment(), check=True,
            stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, timeout=WATCHDOG_SECONDS,
        )

    def run(self, *arguments: str, environment: dict[str, str] | None = None) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [BASH, LAUNCHER_REL, *arguments], cwd=self.root,
            env=environment if environment is not None else scrubbed_environment(),
            stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=WATCHDOG_SECONDS,
        )

    def started_units(self) -> list[str]:
        return sorted(path.name for path in self.markers.iterdir())

    def clear_markers(self) -> None:
        for path in self.markers.iterdir():
            path.unlink()


def fixture_unit(unit_id: str, kind: str, source: str, **overrides: Any) -> dict[str, Any]:
    """Return a complete, valid unit object for a fixture definition."""
    argv = ["bash", source] if source.endswith(".sh") else ["{python}", "-I", source]
    unit: dict[str, Any] = {
        "id": unit_id,
        "kind": kind,
        "source": source,
        "argv": argv,
        "requires": [],
        "success_exit_codes": [0],
        "slots": 1,
        "exclusive": False,
        "resources": [],
        "memory_mib": 64,
        "expected_seconds": 5,
        "timeout_seconds": 600,
        "shards": 1,
        "isolation": {"home": "inherit"},
        "provisional": False,
    }
    unit.update(overrides)
    return unit


def base_definition() -> dict[str, Any]:
    """Return a valid fixture definition with a validator, a unittest and a check unit."""
    return {
        "schema_version": 1,
        "ceiling_seconds": 900,
        "warning_seconds": 810,
        "reference_host": {"min_usable_cpus": 8, "min_mem_total_mib": 14336},
        "quiet_host": {"max_loadavg_1m": 1.0, "min_mem_available_mib": 6144},
        "units": [
            fixture_unit("validator", "validator", "scripts/validate-contracts.sh"),
            fixture_unit("sample-suite", "unittest", "scripts/check-sample.py"),
            fixture_unit("sample-check", "check", "scripts/check-sample.sh"),
        ],
        "excluded": [],
    }


def load_engine(test: unittest.TestCase) -> ModuleType:
    """Import the engine of the checkout under test without running its command line."""
    path = SOURCE_ROOT / ENGINE_REL
    if not path.is_file():
        test.fail(f"the engine {ENGINE_REL} does not exist")
    spec = importlib.util.spec_from_file_location("run_tests_engine_under_test", path)
    if spec is None or spec.loader is None:
        test.fail(f"the engine {ENGINE_REL} cannot be imported")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def completeness_violations(test: unittest.TestCase, root: Path) -> list[str]:
    """Return the engine's completeness violations for the checkout at root."""
    engine = load_engine(test)
    check = getattr(engine, "completeness_violations", None)
    if check is None:
        test.fail(f"{ENGINE_REL} does not provide completeness_violations(root)")
    return list(check(root))


def read_real_definition(test: unittest.TestCase) -> dict[str, Any]:
    path = SOURCE_ROOT / DEFINITION_REL
    if not path.is_file():
        test.fail(f"the definition {DEFINITION_REL} does not exist")
    return json.loads(path.read_text(encoding="utf-8"))


class DefinitionValidationTest(unittest.TestCase):
    """An invalid definition stops the runner with exit 2 before any unit starts."""

    def assert_definition_error(self, fixture: Fixture, result: subprocess.CompletedProcess[str],
                                json_path: str, rule: str) -> None:
        self.assertEqual(result.returncode, 2, msg=f"stdout={result.stdout!r} stderr={result.stderr!r}")
        self.assertRegex(result.stderr, definition_error_pattern(json_path, rule))
        self.assertEqual(fixture.started_units(), [])

    def test_missing_definition_is_rejected_before_any_unit_starts(self) -> None:
        fixture = Fixture(self)
        (fixture.root / DEFINITION_REL).unlink()

        result = fixture.run()

        self.assert_definition_error(fixture, result, "$", "file-missing")

    def test_invalid_json_is_rejected_before_any_unit_starts(self) -> None:
        fixture = Fixture(self)
        fixture.write(DEFINITION_REL, '{"schema_version": 1,\n')

        result = fixture.run()

        self.assert_definition_error(fixture, result, "$", "invalid-json")

    def test_a_definition_that_is_an_array_is_rejected(self) -> None:
        fixture = Fixture(self)
        fixture.write_definition([base_definition()])

        result = fixture.run()

        self.assert_definition_error(fixture, result, "$", "type")

    def test_each_schema_violation_names_its_json_path_and_rule(self) -> None:
        fixture = Fixture(self)
        cases: list[tuple[str, Any, str, str]] = []

        def case(name: str, change: Any, json_path: str, rule: str) -> None:
            cases.append((name, change, json_path, rule))

        def set_unit(index: int, **fields: Any) -> Any:
            def change(definition: dict[str, Any]) -> None:
                definition["units"][index].update(fields)
            return change

        def drop_unit_key(index: int, key: str) -> Any:
            def change(definition: dict[str, Any]) -> None:
                del definition["units"][index][key]
            return change

        def add_key(*keys: Any) -> Any:
            def change(definition: dict[str, Any]) -> None:
                target = definition
                for key in keys:
                    target = target[key]
                target["unexpected"] = True
            return change

        def add_exclusion(entry: dict[str, Any]) -> Any:
            def change(definition: dict[str, Any]) -> None:
                definition["excluded"].append(entry)
            return change

        def empty_units(definition: dict[str, Any]) -> None:
            definition["units"] = []

        def second_validator(definition: dict[str, Any]) -> None:
            definition["units"][1]["kind"] = "validator"

        def no_validator(definition: dict[str, Any]) -> None:
            definition["units"][0]["kind"] = "check"

        case("duplicate id", set_unit(2, id="validator"), "$.units[2].id", "duplicate-id")
        case("unknown top-level key", add_key(), "$.unexpected", "unknown-key")
        case("unknown reference-host key", add_key("reference_host"),
             "$.reference_host.unexpected", "unknown-key")
        case("unknown quiet-host key", add_key("quiet_host"),
             "$.quiet_host.unexpected", "unknown-key")
        case("unknown unit key", add_key("units", 1), "$.units[1].unexpected", "unknown-key")
        case("unknown isolation key", add_key("units", 1, "isolation"),
             "$.units[1].isolation.unexpected", "unknown-key")
        case("unknown exclusion key",
             add_exclusion({"path": "tools/matrix.sh", "reason": "manual", "unexpected": 1}),
             "$.excluded[0].unexpected", "unknown-key")
        case("python placeholder not first",
             set_unit(1, argv=["bash", "{python}", "scripts/check-sample.py"]),
             "$.units[1].argv[1]", "python-first-only")
        case("python placeholder repeated",
             set_unit(1, argv=["{python}", "{python}", "scripts/check-sample.py"]),
             "$.units[1].argv[1]", "python-first-only")
        case("program neither bash nor python placeholder",
             set_unit(2, argv=["sh", "scripts/check-sample.sh"]),
             "$.units[2].argv[0]", "argv-program")
        case("id with an upper-case letter", set_unit(1, id="Sample-suite"),
             "$.units[1].id", "id-pattern")
        case("id starting with a hyphen", set_unit(1, id="-sample"),
             "$.units[1].id", "id-pattern")
        case("id of 49 characters", set_unit(1, id="a" * 49), "$.units[1].id", "id-pattern")
        case("empty id", set_unit(1, id=""), "$.units[1].id", "id-pattern")
        case("two validators", second_validator, "$.units[1].kind", "single-validator")
        case("no validator", no_validator, "$.units", "single-validator")
        case("timeout below twice expected", set_unit(1, expected_seconds=300, timeout_seconds=599),
             "$.units[1].timeout_seconds", "timeout-below-twice-expected")
        case("shards above one for a check unit", set_unit(2, shards=2),
             "$.units[2].shards", "shards-unittest-only")
        case("shards above one for the validator", set_unit(0, shards=2),
             "$.units[0].shards", "shards-unittest-only")
        case("empty units", empty_units, "$.units", "non-empty")
        case("slots above 64", set_unit(1, slots=65), "$.units[1].slots", "range")
        case("slots below one", set_unit(1, slots=0), "$.units[1].slots", "range")
        case("boolean where an integer is required", set_unit(1, slots=True),
             "$.units[1].slots", "type")
        case("missing required unit key", drop_unit_key(1, "expected_seconds"),
             "$.units[1].expected_seconds", "required-key")
        case("empty exclusion reason",
             add_exclusion({"path": "tools/matrix.sh", "reason": ""}),
             "$.excluded[0].reason", "non-empty")

        for name, change, json_path, rule in cases:
            with self.subTest(name):
                fixture.clear_markers()
                definition = base_definition()
                change(definition)
                fixture.write_definition(definition)

                result = fixture.run()

                self.assert_definition_error(fixture, result, json_path, rule)

    def test_only_the_first_violation_is_reported(self) -> None:
        fixture = Fixture(self)
        definition = base_definition()
        definition["units"][1]["id"] = "Bad"
        definition["units"][2]["shards"] = 2
        fixture.write_definition(definition)

        result = fixture.run()

        self.assert_definition_error(fixture, result, "$.units[1].id", "id-pattern")
        self.assertNotIn("$.units[2].shards", result.stderr)

    def test_list_rejects_an_invalid_definition_like_a_run(self) -> None:
        fixture = Fixture(self)
        definition = base_definition()
        definition["units"][2]["id"] = "validator"
        fixture.write_definition(definition)

        result = fixture.run("--list")

        self.assert_definition_error(fixture, result, "$.units[2].id", "duplicate-id")
        self.assertEqual(result.stdout, "")


class DefinitionBoundaryTest(unittest.TestCase):
    """Values on the inclusive side of each limit are accepted."""

    def assert_listed(self, fixture: Fixture, expected_line: str) -> None:
        result = fixture.run("--list")
        self.assertEqual(result.returncode, 0, msg=f"stderr={result.stderr!r}")
        self.assertIn(expected_line, result.stdout.splitlines())
        self.assertEqual(fixture.started_units(), [])

    def test_an_id_of_48_characters_is_accepted(self) -> None:
        fixture = Fixture(self)
        long_id = "a" + "-b" * 23 + "c"
        definition = base_definition()
        definition["units"][2]["id"] = long_id
        fixture.write_definition(definition)

        self.assertEqual(len(long_id), 48)
        self.assert_listed(fixture, f"{long_id} check 5 1 1")

    def test_64_slots_are_accepted(self) -> None:
        fixture = Fixture(self)
        definition = base_definition()
        definition["units"][1]["slots"] = 64
        fixture.write_definition(definition)

        self.assert_listed(fixture, "sample-suite unittest 5 64 1")

    def test_a_timeout_of_exactly_twice_the_expected_seconds_is_accepted(self) -> None:
        fixture = Fixture(self)
        definition = base_definition()
        definition["units"][1].update(expected_seconds=300, timeout_seconds=600)
        fixture.write_definition(definition)

        self.assert_listed(fixture, "sample-suite unittest 300 1 1")

    def test_sixteen_shards_are_accepted_for_a_unittest_unit(self) -> None:
        fixture = Fixture(self)
        definition = base_definition()
        definition["units"][1]["shards"] = 16
        fixture.write_definition(definition)

        self.assert_listed(fixture, "sample-suite unittest 5 1 16")

    def test_an_exclusion_reason_with_unicode_is_accepted(self) -> None:
        fixture = Fixture(self)
        definition = base_definition()
        definition["excluded"] = [{"path": "tools/matrix.sh", "reason": "needs Docker — контейнер ✓"}]
        fixture.write_definition(definition)

        self.assert_listed(fixture, "sample-check check 5 1 1")

    def test_omitted_fields_with_defaults_are_accepted(self) -> None:
        fixture = Fixture(self)
        definition = base_definition()
        for name in ("success_exit_codes", "slots", "exclusive", "resources", "shards",
                     "isolation", "provisional"):
            del definition["units"][1][name]
        fixture.write_definition(definition)

        self.assert_listed(fixture, "sample-suite unittest 5 1 1")


class StandaloneCommandTest(unittest.TestCase):
    def setUp(self) -> None:
        self.fixture = Fixture(self)
        self.runner = self.fixture.root / "scripts/run-standalone-suites.sh"
        if (SOURCE_ROOT / "scripts" / self.runner.name).exists():
            shutil.copy2(SOURCE_ROOT / "scripts" / self.runner.name, self.runner)
        self.definition = base_definition()

    def invoke(self, *args: str, **env: str) -> subprocess.CompletedProcess[str]:
        self.fixture.write_definition(self.definition)
        return subprocess.run([BASH, str(self.runner), *args], cwd=self.fixture.markers,
                              env=scrubbed_environment(TMPDIR=str(self.fixture.root.parent), **env),
                              text=True, capture_output=True, timeout=15)

    def test_standalone_git_commands_do_not_emit_to_a_user_trace_sink(self) -> None:
        trace = self.fixture.markers / "external.json"
        self.fixture.write("scripts/check-sample.py", """
import subprocess
subprocess.run(["git", "version"], check=True)
""")
        result = self.invoke("check-sample.py", GIT_TRACE2_EVENT=str(trace))
        self.assertEqual(result.returncode, 0, result)
        self.assertFalse(trace.exists())

    def test_reports_results_and_continues_after_failures(self) -> None:
        for name in ("hung", "missing", "failed"):
            source = f"scripts/check-{name}.py"
            self.definition["units"].insert(0, fixture_unit(name, "unittest", source,
                                                           argv=["{python}", "-I", source]))
        self.fixture.write("scripts/check-failed.py", """
import sys
import unittest

class Example(unittest.TestCase):
    def test_both(self):
        self.assertTrue(sys.flags.isolated)
        with self.subTest(i=1):
            self.fail()
        with self.subTest(i=2):
            raise ValueError()
    def test_optional(self):
        raise unittest.SkipTest("fixture unavailable")

unittest.main(verbosity=2)
""")
        self.fixture.write("scripts/check-hung.py", """
import subprocess, time
from pathlib import Path
child = subprocess.Popen(["sleep", "30"])
Path("../markers/pid").write_text(str(child.pid))
time.sleep(30)
""")
        self.fixture.write("scripts/check-extra.sh", "")
        result = self.invoke("--timeout", "1")
        self.assertEqual(result.returncode, 1, result)
        self.assertIn("check-failed.py failed failures=2 skipped=1", result.stdout)
        self.assertIn("fixture unavailable", result.stdout)
        self.assertIn("check-missing.py unavailable", result.stdout)
        self.assertIn("check-hung.py timeout", result.stdout)
        self.assertIn("check-extra.sh unregistered", result.stdout)
        self.assertIn("check-sample.py passed failures=0 skipped=0", result.stdout)
        self.assertEqual(self.fixture.started_units(), ["pid", "sample-suite.started"])
        pid = int((self.fixture.markers / "pid").read_text())
        await_stopped(self, {"child": pid}, time.monotonic() + 2, result.stdout)

    def test_selected_suite_with_no_summary_and_unregistered_neighbor(self) -> None:
        self.fixture.write("scripts/check-extra.py", "")
        self.fixture.write("scripts/check-sample.py", "print('fixture output')\n")
        before = checkout_status(self.fixture.root)
        result = self.invoke("check-sample.py")
        self.assertEqual(result.returncode, 0, result)
        self.assertIn("check-sample.py passed failures=unknown skipped=unknown", result.stdout)
        self.assertNotIn("check-extra", result.stdout)
        self.assertEqual(checkout_status(self.fixture.root), before)

    def test_invalid_arguments_and_missing_python_start_nothing(self) -> None:
        for bad in ("check-unknown.py", "--bad-option"):
            result = self.invoke("check-sample.py", bad)
            self.assertEqual(result.returncode, 2, result)
            self.assertIn(bad, result.stderr)
        result = self.invoke(PATH=str(self.fixture.markers))
        self.assertEqual(result.returncode, 3, result)
        self.assertIn("Python", result.stderr)
        self.assertEqual(self.fixture.started_units(), [])


class TeardownTest(unittest.TestCase):
    def test_guard_stops_and_reports_processes_in_the_fixture(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            base = Path(directory).resolve()
            sleeper = [sys.executable, "-I", "-c", "import time; time.sleep(30)"]
            for source, arguments, options in (
                ("cwd", sleeper, {"cwd": base}),
                ("command", [*sleeper, str(base / "marker")], {}),
                ("environment", sleeper, {"env": {**os.environ, "TMPDIR": str(base / "tmp")}}),
            ):
                with self.subTest(source=source), subprocess.Popen(arguments, **options) as process:
                    try:
                        with self.assertRaisesRegex(AssertionError, str(process.pid)):
                            stop_leftover_processes(self, base)
                        self.assertEqual(process.wait(timeout=2), -signal.SIGKILL)
                    finally:
                        process.kill()


class CommandLineTest(unittest.TestCase):
    """The launcher, help and usage errors."""

    def test_help_prints_usage_and_exits_zero(self) -> None:
        fixture = Fixture(self)
        (fixture.root / DEFINITION_REL).unlink()
        for option in ("-h", "--help"):
            with self.subTest(option):
                result = fixture.run(option)

                self.assertEqual(result.returncode, 0, msg=f"stderr={result.stderr!r}")
                self.assertRegex(result.stdout, r"(?i)\busage:")
                self.assertIn("--list", result.stdout)
                self.assertEqual(fixture.started_units(), [])

    def test_an_unknown_option_is_a_usage_error(self) -> None:
        fixture = Fixture(self)

        result = fixture.run("--no-such-option")

        self.assertEqual(result.returncode, 2, msg=f"stderr={result.stderr!r}")
        self.assertIn("--no-such-option", result.stderr)
        self.assertEqual(result.stdout, "")
        self.assertEqual(fixture.started_units(), [])

    def test_an_unexpected_argument_is_a_usage_error(self) -> None:
        fixture = Fixture(self)

        result = fixture.run("extra")

        self.assertEqual(result.returncode, 2, msg=f"stderr={result.stderr!r}")
        self.assertIn("extra", result.stderr)
        self.assertEqual(fixture.started_units(), [])

    def test_list_prints_each_unit_in_definition_order(self) -> None:
        fixture = Fixture(self)
        definition = base_definition()
        definition["units"][1].update(expected_seconds=40, slots=2, shards=3)
        fixture.write_definition(definition)

        result = fixture.run("--list")

        self.assertEqual(result.returncode, 0, msg=f"stderr={result.stderr!r}")
        self.assertEqual(result.stdout.splitlines(), [
            "validator validator 5 1 1",
            "sample-suite unittest 40 2 3",
            "sample-check check 5 1 1",
        ])
        self.assertEqual(fixture.started_units(), [])

    def test_launcher_requires_python_3_11(self) -> None:
        fixture = Fixture(self)
        tools = fixture.root.parent / "old-python"
        tools.mkdir()
        stub = tools / "python3"
        stub.write_text("#!/bin/sh\nexit 1\n", encoding="utf-8")
        stub.chmod(0o755)
        environment = scrubbed_environment(PATH=f"{tools}{os.pathsep}{os.environ.get('PATH', '')}")

        result = fixture.run("--list", environment=environment)

        self.assertEqual(result.returncode, 3, msg=f"stderr={result.stderr!r}")
        self.assertRegex(result.stderr, r"(?m)^ERROR: .*Python 3\.11")
        self.assertEqual(result.stdout, "")

    def test_launcher_reports_a_missing_python(self) -> None:
        fixture = Fixture(self)
        tools = fixture.root.parent / "no-python"
        tools.mkdir()
        for program in ("dirname",):
            located = shutil.which(program)
            self.assertIsNotNone(located, msg=f"{program} is required by this fixture")
            (tools / program).symlink_to(located)
        environment = scrubbed_environment(PATH=str(tools))

        result = fixture.run("--list", environment=environment)

        self.assertEqual(result.returncode, 3, msg=f"stderr={result.stderr!r}")
        self.assertRegex(result.stderr, r"(?m)^ERROR: .*Python 3\.11")


class DeliveredDefinitionTest(unittest.TestCase):
    """The tracked definition holds the initial units and the one exclusion."""

    def test_list_prints_the_initial_units_in_order(self) -> None:
        definition = read_real_definition(self)
        by_id = {unit["id"]: unit for unit in definition["units"]}

        result = subprocess.run(
            [BASH, LAUNCHER_REL, "--list"], cwd=SOURCE_ROOT, env=scrubbed_environment(),
            stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=WATCHDOG_SECONDS,
        )

        self.assertEqual(result.returncode, 0, msg=f"stderr={result.stderr!r}")
        lines = result.stdout.splitlines()
        self.assertEqual([line.split(" ")[0] for line in lines],
                         [unit_id for unit_id, *_ in DEFINED_UNITS])
        for line, (unit_id, kind, *_rest) in zip(lines, DEFINED_UNITS):
            unit = by_id[unit_id]
            self.assertEqual(line, " ".join((
                unit_id, kind, str(unit["expected_seconds"]),
                str(unit.get("slots", 1)), str(unit.get("shards", 1)),
            )))

    def test_units_match_the_initial_commands(self) -> None:
        definition = read_real_definition(self)

        self.assertEqual([unit["id"] for unit in definition["units"]],
                         [unit_id for unit_id, *_ in DEFINED_UNITS])
        for unit, (unit_id, kind, argv, requires) in zip(definition["units"], DEFINED_UNITS):
            with self.subTest(unit_id):
                self.assertEqual(unit["kind"], kind)
                self.assertEqual(unit["argv"], list(argv))
                self.assertEqual(unit["requires"], list(requires))
                self.assertIn(unit["source"], argv)
                self.assertTrue((SOURCE_ROOT / unit["source"]).is_file())

    def test_provisional_units_hold_the_starting_values(self) -> None:
        definition = read_real_definition(self)

        starting_overrides = {unit_id: overrides for unit_id, _, _, _, overrides in STARTING_UNITS}
        for unit_id in ("scoped-verification", "codegraph-release", "codegraph-release-safety",
                        "codegraph-scope", "codegraph-cache", "codegraph-navigation", "codegraph-acceptance-tests",
                        "delivery-locks", "delivery-workspace", "delivery-numbers", "delivery-integration",
                        "delivery-knowledge", "delivery-cost", "obligation-coverage",
                        "context-query", "context-boundary", "context-reads"):
            starting_overrides[unit_id] = {"memory_mib": 96, "expected_seconds": 5}
        for unit_id, seconds in (("retro-closure", 40), ("retro-events", 5), ("retro-sweep", 5), ("retro-observer", 45)):
            starting_overrides[unit_id] = {"memory_mib": 96, "expected_seconds": seconds}
        for unit_id, seconds in (("economics-protocol", 2), ("economics-ledger", 6),
                                 ("economics-statistics", 2), ("economics-planning", 5),
                                 ("economics-decision", 21), ("economics-report", 127)):
            starting_overrides[unit_id] = {"memory_mib": 96, "expected_seconds": seconds}
        for unit_id, seconds in (("retro-triage", 1), ("retro-assessment", 1), ("retro-trials", 3),
                                 ("retro-audit", 1), ("retro-summary", 2), ("retro-journal", 7),
                                 ("retro-review", 25), ("retro-review-command", 11)):
            starting_overrides[unit_id] = {"memory_mib": 96, "expected_seconds": seconds}
        starting_overrides["finalization-worktree"] = {"memory_mib": 96, "expected_seconds": 60}
        starting_overrides["delivery-rebuild"] = {"memory_mib": 96, "expected_seconds": 900}
        starting_overrides["delivery-cleanup"] = {"memory_mib": 96, "expected_seconds": 240}
        for unit_id, seconds in (("recovery-decision", 5), ("recovery-runtime", 30), ("recovery-records", 90),
                                 ("recovery-provider", 60), ("recovery-resume", 30), ("recovery", 60)):
            starting_overrides[unit_id] = {"memory_mib": 96, "expected_seconds": seconds}
        starting_overrides["public-readiness"] = {}
        starting_overrides["dry-run"] = {}
        starting_overrides["example"] = {}
        starting_overrides["install"] = {}
        starting_overrides["parallel-execution"] = {}
        starting_overrides["testing-advisory"] = {}
        starting_overrides["gen-docs"] = {}
        starting_overrides["runtime-qualification"] = {}
        starting_overrides["composite-branch-model"] = {}
        starting_overrides["composite-run"] = {}
        starting_overrides["decomposition"] = {}
        starting_overrides["delivery-deployment"] = {}
        starting_overrides["effort-policy"] = {}
        starting_overrides["repair-episode"] = {}
        starting_overrides["testing-candidate"] = {}
        starting_overrides["testing-evidence"] = {}
        starting_overrides["testing-methods"] = {}
        starting_overrides["testing-pilot"] = {}
        starting_overrides["testing-policy"] = {}
        starting_overrides["testing-report"] = {}
        starting_overrides["testing-validation"] = {}
        starting_overrides["testing-workflows"] = {}
        for unit in definition["units"]:
            if not unit.get("provisional", False):
                continue
            unit_id = unit["id"]
            with self.subTest(unit_id):
                expected = starting_values(starting_overrides[unit_id])
                actual = {
                    "slots": unit.get("slots", 1),
                    "shards": unit.get("shards", 1),
                    "exclusive": unit.get("exclusive", False),
                    "resources": unit.get("resources", []),
                    "isolation": unit.get("isolation", {"home": "inherit"}),
                    "memory_mib": unit["memory_mib"],
                    "expected_seconds": unit["expected_seconds"],
                    "timeout_seconds": unit["timeout_seconds"],
                    "success_exit_codes": unit.get("success_exit_codes", [0]),
                }
                self.assertEqual(actual, expected)

    def test_units_stay_provisional_until_a_coverage_baseline_exists(self) -> None:
        definition = read_real_definition(self)

        measured = [unit["id"] for unit in definition["units"] if unit.get("provisional") is not True]

        baseline = (SOURCE_ROOT / "scripts/test-coverage-baseline.json").is_file()
        self.assertTrue(baseline or not measured,
                        msg=f"units without starting values before a coverage baseline: {measured}")

    def test_only_the_container_matrix_is_excluded(self) -> None:
        definition = read_real_definition(self)

        self.assertEqual(definition["excluded"], [EXCLUDED_MATRIX, EXCLUDED_CODEGRAPH_ACCEPTANCE])


class CompletenessTest(unittest.TestCase):
    """Every tracked suite is a unit, an exclusion or reachable from the validator."""

    def assert_violations_name(self, fixture: Fixture, paths: list[str]) -> None:
        violations = completeness_violations(self, fixture.root)
        self.assertEqual(len(violations), len(paths), msg=f"violations={violations!r}")
        for path in paths:
            self.assertTrue(any(path in violation for violation in violations),
                            msg=f"{path} not named in {violations!r}")

    def add_unit(self, fixture: Fixture, unit_id: str, kind: str, source: str) -> None:
        definition = base_definition()
        definition["units"].append(fixture_unit(unit_id, kind, source))
        fixture.write_definition(definition)

    def add_exclusion(self, fixture: Fixture, path: str) -> None:
        definition = base_definition()
        definition["excluded"].append({"path": path, "reason": "kept outside the runner"})
        fixture.write_definition(definition)

    def test_a_complete_fixture_has_no_violation(self) -> None:
        fixture = Fixture(self)

        self.assert_violations_name(fixture, [])

    def test_the_repository_is_complete(self) -> None:
        violations = completeness_violations(self, SOURCE_ROOT)

        self.assertEqual(violations, [])

    def test_an_extra_check_script_is_named_until_it_is_a_unit_or_excluded(self) -> None:
        for extra in ("scripts/check-extra.py", "scripts/check-extra.sh"):
            for remedy in ("unit", "exclusion"):
                with self.subTest(extra=extra, remedy=remedy):
                    fixture = Fixture(self)
                    fixture.track(extra, "print('extra')\n")

                    self.assert_violations_name(fixture, [extra])

                    if remedy == "unit":
                        self.add_unit(fixture, "extra", "check", extra)
                    else:
                        self.add_exclusion(fixture, extra)
                    self.assert_violations_name(fixture, [])

    def test_a_reference_does_not_account_for_a_check_script(self) -> None:
        fixture = Fixture(self)
        fixture.track("scripts/check-extra.py", "print('extra')\n")
        fixture.track("scripts/validate-contracts.sh",
                      (fixture.root / "scripts/validate-contracts.sh").read_text(encoding="utf-8")
                      + "# also runs check-extra.py\n")

        self.assert_violations_name(fixture, ["scripts/check-extra.py"])

    def test_the_golden_suite_must_be_a_unit_or_excluded(self) -> None:
        fixture = Fixture(self)
        fixture.track("tests/golden-runs.py", "print('golden')\n")
        fixture.track("scripts/validate-contracts.sh",
                      (fixture.root / "scripts/validate-contracts.sh").read_text(encoding="utf-8")
                      + "# see tests/golden-runs.py\n")

        self.assert_violations_name(fixture, ["tests/golden-runs.py"])

        self.add_unit(fixture, "golden", "unittest", "tests/golden-runs.py")
        self.assert_violations_name(fixture, [])

    def test_an_untracked_check_script_is_ignored(self) -> None:
        fixture = Fixture(self)
        fixture.write("scripts/check-untracked.py", "print('untracked')\n")

        self.assert_violations_name(fixture, [])

    def test_an_orphan_test_file_is_named_until_accounted_for(self) -> None:
        for orphan in ("tests/orphan.py", "tests/orphan.sh"):
            for remedy in ("unit", "exclusion", "validator reference"):
                with self.subTest(orphan=orphan, remedy=remedy):
                    fixture = Fixture(self)
                    fixture.track(orphan, "print('orphan')\n")

                    self.assert_violations_name(fixture, [orphan])

                    if remedy == "unit":
                        kind = "check" if orphan.endswith(".sh") else "unittest"
                        self.add_unit(fixture, "orphan", kind, orphan)
                    elif remedy == "exclusion":
                        self.add_exclusion(fixture, orphan)
                    else:
                        validator = fixture.root / "scripts/validate-contracts.sh"
                        fixture.track("scripts/validate-contracts.sh",
                                      validator.read_text(encoding="utf-8")
                                      + f"# runs {Path(orphan).name}\n")
                    self.assert_violations_name(fixture, [])

    def test_a_reference_chain_from_the_validator_reaches_a_test_file(self) -> None:
        fixture = Fixture(self)
        fixture.track("tests/helper.sh", "#!/bin/bash\n# delegates to orphan.py\n")
        fixture.track("tests/orphan.py", "print('orphan')\n")
        fixture.track("scripts/validate-contracts.sh",
                      (fixture.root / "scripts/validate-contracts.sh").read_text(encoding="utf-8")
                      + "bash tests/helper.sh\n")

        self.assert_violations_name(fixture, [])

    def test_a_reference_from_a_unit_source_reaches_a_test_file(self) -> None:
        fixture = Fixture(self)
        fixture.track("tests/orphan.py", "print('orphan')\n")
        fixture.track("scripts/check-sample.sh",
                      (fixture.root / "scripts/check-sample.sh").read_text(encoding="utf-8")
                      + "# uses tests/orphan.py\n")

        self.assert_violations_name(fixture, [])

    def test_a_reference_from_an_unreachable_file_does_not_count(self) -> None:
        fixture = Fixture(self)
        fixture.track("tests/island.py", "# imports orphan.py\n")
        fixture.track("tests/orphan.py", "print('orphan')\n")

        self.assert_violations_name(fixture, ["tests/island.py", "tests/orphan.py"])

    def test_a_longer_name_containing_the_basename_is_not_a_reference(self) -> None:
        fixture = Fixture(self)
        fixture.track("tests/orphan.py", "print('orphan')\n")
        fixture.track("scripts/validate-contracts.sh",
                      (fixture.root / "scripts/validate-contracts.sh").read_text(encoding="utf-8")
                      + "# runs tests/big-orphan.py\n")

        self.assert_violations_name(fixture, ["tests/orphan.py"])

    def test_nested_test_files_are_outside_the_scan(self) -> None:
        fixture = Fixture(self)
        fixture.track("tests/fixtures/unreferenced.py", "print('nested')\n")

        self.assert_violations_name(fixture, [])

    def test_every_unaccounted_path_is_named(self) -> None:
        fixture = Fixture(self)
        fixture.track("scripts/check-extra.py", "print('extra')\n")
        fixture.track("tests/orphan.py", "print('orphan')\n")

        self.assert_violations_name(fixture, ["scripts/check-extra.py", "tests/orphan.py"])


# Bootstrap fixture programs. Each first writes what its execution observes (argv, import
# path, module name and resolved file) to the file named by the observation variable, before
# any import that can fail, so a direct run and a bootstrap run can be compared.
OBSERVATION_VARIABLE = "FIXTURE_OBSERVATION"
OBSERVE = '''import json
import os
import sys
import unittest
from pathlib import Path

_observation = os.environ.get("FIXTURE_OBSERVATION")
if _observation:
    Path(_observation).write_text(json.dumps({
        "argv": sys.argv, "path": sys.path, "name": __name__,
        "file": str(Path(__file__).resolve()),
    }), encoding="utf-8")
'''

MAIN_FORM = OBSERVE + '''

class Outcomes(unittest.TestCase):
    def test_error(self):
        raise RuntimeError("an error, not a failure")

    @unittest.expectedFailure
    def test_expected_failure(self):
        self.assertEqual(1, 2)

    def test_fail(self):
        self.assertEqual(1, 2)

    def test_pass(self):
        self.assertEqual(1, 1)

    def test_skip(self):
        self.skipTest("not on this host")

    @unittest.expectedFailure
    def test_unexpected_success(self):
        self.assertEqual(1, 1)


if __name__ == "__main__":
    unittest.main()
'''

EXIT_FALSE_FORM = OBSERVE + '''

class Passing(unittest.TestCase):
    def test_first(self):
        self.assertTrue(True)

    def test_second(self):
        self.assertTrue(True)


if __name__ == "__main__":
    unittest.main(exit=False)
    sys.exit(3)
'''

CUSTOM_RUNNER_FORM = OBSERVE + '''

class Alpha(unittest.TestCase):
    def test_one(self):
        self.assertTrue(True)


class Beta(unittest.TestCase):
    def test_one(self):
        self.assertTrue(True)

    def test_two(self):
        self.assertEqual(1, 2)


if __name__ == "__main__":
    suite = unittest.TestSuite()
    selected = sys.argv[1:]
    for case in (Alpha, Beta):
        for name in sorted(case.__dict__):
            if name.startswith("test_") and (not selected or name in selected or case.__name__ in selected):
                suite.addTest(case(name))
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    raise SystemExit(not result.wasSuccessful())
'''

SUBTEST_FORM = OBSERVE + '''

class Cases(unittest.TestCase):
    def test_subtest_error(self):
        for value in (1, 2):
            with self.subTest(value=value):
                if value == 2:
                    raise RuntimeError("an error inside one subtest")

    def test_subtest_failure(self):
        for value in (1, 2, 3):
            with self.subTest(value=value):
                self.assertNotEqual(value, 2)

    def test_subtest_pass(self):
        for value in (1, 2):
            with self.subTest(value=value):
                self.assertTrue(value)


if __name__ == "__main__":
    unittest.main()
'''

NESTED_FORM = OBSERVE + '''
import io

NESTED = []


class Outer(unittest.TestCase):
    def test_runs_nested(self):
        suite = unittest.TestSuite([Sibling("test_one"), Sibling("test_two")])
        NESTED.append(True)
        try:
            result = unittest.TextTestRunner(stream=io.StringIO(), buffer=True).run(suite)
        finally:
            NESTED.pop()
        self.assertEqual(result.testsRun, 2)


class Sibling(unittest.TestCase):
    def test_one(self):
        self.assertTrue(True)

    def test_two(self):
        self.assertFalse(NESTED, "fails only inside the nested run")


if __name__ == "__main__":
    unittest.main()
'''

DUPLICATE_FORM = OBSERVE + '''
RUNS = []


class Twice(unittest.TestCase):
    def test_once(self):
        self.assertTrue(True)

    def test_twice(self):
        RUNS.append(True)
        self.assertEqual(len(RUNS), 1, "the second run of the same test fails")


def load_tests(loader, tests, pattern):
    suite = unittest.TestSuite()
    suite.addTest(Twice("test_once"))
    suite.addTest(Twice("test_twice"))
    suite.addTest(Twice("test_twice"))
    return suite


if __name__ == "__main__":
    unittest.main()
'''

SIBLING_FORM = OBSERVE + '''
import sibling_helper


class UsesSibling(unittest.TestCase):
    def test_value(self):
        self.assertEqual(sibling_helper.VALUE, 7)


if __name__ == "__main__":
    unittest.main()
'''

# Records the program file exactly as the interpreter set it, then resolves a sibling of that
# file after leaving the start directory, as suites that locate helpers from `__file__` do.
FILE_FORM = '''import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

_observation = os.environ.get("FIXTURE_OBSERVATION")
if _observation:
    Path(_observation).write_text(json.dumps({
        "argv": sys.argv, "file": __file__, "cwd": os.getcwd(),
    }), encoding="utf-8")

HELPER = Path(__file__).with_name("sibling_helper.py")


class FileAfterDirectoryChange(unittest.TestCase):
    def test_sibling_resolves_after_a_directory_change(self):
        start = os.getcwd()
        with tempfile.TemporaryDirectory() as elsewhere:
            os.chdir(elsewhere)
            try:
                self.assertTrue(HELPER.is_file(), f"{HELPER} is not a file outside {start}")
            finally:
                os.chdir(start)


if __name__ == "__main__":
    unittest.main()
'''

UNICODE_FORM = OBSERVE + '''

class Dotted(unittest.TestCase):
    def id(self):
        return super().id() + "[v1.2-ß]"

    def test_case(self):
        self.assertTrue(True)


class Ünicode(unittest.TestCase):
    def test_ä(self):
        self.assertTrue(True)


if __name__ == "__main__":
    unittest.main()
'''

EMPTY_FORM = OBSERVE + '''

if __name__ == "__main__":
    unittest.main()
'''

NON_INTEGER_EXIT_FORM = OBSERVE + '''

class Passing(unittest.TestCase):
    def test_pass(self):
        self.assertTrue(True)


if __name__ == "__main__":
    unittest.main(exit=False)
    sys.exit("fatal: stopped after the tests")
'''

CRASH_FORM = OBSERVE + '''

class Crash(unittest.TestCase):
    def test_a_first(self):
        self.assertTrue(True)

    def test_b_crash(self):
        os._exit(7)

    def test_c_never(self):
        self.assertTrue(True)


if __name__ == "__main__":
    unittest.main()
'''

SHARD_TEN_FORM = OBSERVE + "\n\nclass Ten(unittest.TestCase):\n" + "".join(
    f"    def test_case_{index:02d}(self):\n        self.assertTrue(True)\n\n" for index in range(10)
) + '''
if __name__ == "__main__":
    unittest.main()
'''

SHARD_TWO_FORM = OBSERVE + '''

class Two(unittest.TestCase):
    def test_alpha(self):
        self.assertTrue(True)

    def test_beta(self):
        self.assertTrue(True)


if __name__ == "__main__":
    unittest.main()
'''

# Interpreter flags each form runs under: none (the script directory is sys.path[0]),
# isolated mode and safe-path mode (no script directory on the import path).
FLAG_FORMS: tuple[tuple[str, ...], ...] = ((), ("-I",), ("-P",))
RECORD_FIELDS = {"id", "outcome", "duration_seconds"}
OUTCOMES = {"pass", "fail", "error", "skip"}


def coverage_identity_of(source: str, test_id: str) -> str:
    """Return the coverage identity of one test id, computed independently of the bootstrap."""
    return f"{source}::{test_id.removeprefix('__main__.')}"


def expected_shard(identity: str, count: int) -> int:
    """Return the shard that the first eight hex digits of the identity's SHA-256 select."""
    return int(hashlib.sha256(identity.encode("utf-8")).hexdigest()[:8], 16) % count


def load_bootstrap(test: unittest.TestCase) -> ModuleType:
    """Import the bootstrap of the checkout under test without running its command line."""
    path = SOURCE_ROOT / BOOTSTRAP_REL
    if not path.is_file():
        test.fail(f"the bootstrap {BOOTSTRAP_REL} does not exist")
    spec = importlib.util.spec_from_file_location("run_tests_unit_under_test", path)
    if spec is None or spec.loader is None:
        test.fail(f"the bootstrap {BOOTSTRAP_REL} cannot be imported")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class Execution:
    """One finished run of a fixture program, direct or through the bootstrap."""

    def __init__(self, completed: subprocess.CompletedProcess[str], observation: Path,
                 records: Path | None) -> None:
        self.returncode = completed.returncode
        self.stdout = completed.stdout
        self.stderr = completed.stderr
        self.observation = observation
        self.records = records

    def observed(self) -> Any:
        if not self.observation.is_file():
            return None
        return json.loads(self.observation.read_text(encoding="utf-8"))

    def ran(self) -> int | None:
        """Return the test count of the first `Ran N tests` line on stderr, if any."""
        match = re.search(r"^Ran (\d+) tests? in ", self.stderr, re.MULTILINE)
        return int(match.group(1)) if match else None

    def describe(self) -> str:
        return f"exit {self.returncode}\nstdout:\n{self.stdout[-2000:]}\nstderr:\n{self.stderr[-2000:]}"


class BootstrapFixture:
    """A fixture checkout whose unittest programs run directly and through the bootstrap."""

    def __init__(self, test: unittest.TestCase) -> None:
        self.test = test
        self.fixture = Fixture(test)
        self.root = self.fixture.root
        self.outputs = self.root.parent / "outputs"
        self.outputs.mkdir()
        self.count = 0
        self.fixture.write("suites/sibling_helper.py", "VALUE = 7\n")

    def program(self, relative: str, text: str) -> str:
        self.fixture.write(relative, text)
        return relative

    def _next(self, suffix: str) -> Path:
        self.count += 1
        return self.outputs / f"{self.count:03d}{suffix}"

    def _execute(self, command: list[str], observation: Path) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            command, cwd=self.root,
            env=scrubbed_environment(**{OBSERVATION_VARIABLE: str(observation)}),
            stdin=subprocess.DEVNULL, capture_output=True, text=True, encoding="utf-8",
            errors="replace", timeout=WATCHDOG_SECONDS,
        )

    def direct(self, source: str, flags: tuple[str, ...] = (), argv: tuple[str, ...] = ()) -> Execution:
        observation = self._next(".direct.json")
        completed = self._execute([sys.executable, *flags, source, *argv], observation)
        return Execution(completed, observation, None)

    def bootstrap(self, source: str, flags: tuple[str, ...] = (), argv: tuple[str, ...] = (),
                  shard: str | None = None, options: list[str] | None = None) -> Execution:
        if not (self.root / BOOTSTRAP_REL).is_file():
            self.test.fail(f"the bootstrap {BOOTSTRAP_REL} does not exist")
        observation = self._next(".bootstrap.json")
        records = self._next(".records.jsonl")
        if options is None:
            options = ["--records", str(records)]
            if shard is not None:
                options += ["--shard", shard]
            options += ["--", source, *argv]
        completed = self._execute([sys.executable, *flags, BOOTSTRAP_REL, *options], observation)
        return Execution(completed, observation, records)


class BootstrapAssertions(unittest.TestCase):
    """Comparison of bootstrap runs with direct execution and reading of their records."""

    def compare(self, fixture: BootstrapFixture, source: str, flags: tuple[str, ...],
                argv: tuple[str, ...] = ()) -> tuple[Execution, Execution]:
        """Run a program directly and through the bootstrap and assert equal observations."""
        direct = fixture.direct(source, flags, argv)
        booted = fixture.bootstrap(source, flags, argv)
        self.assertEqual(direct.returncode, booted.returncode,
                         f"direct:\n{direct.describe()}\nbootstrap:\n{booted.describe()}")
        self.assertIsNotNone(direct.observed(), direct.describe())
        self.assertEqual(direct.observed(), booted.observed(),
                         "argv, import path, module name and file must equal direct execution")
        self.assertEqual(direct.ran(), booted.ran(), booted.describe())
        return direct, booted

    def raw_records(self, execution: Execution) -> list[dict[str, Any]]:
        """Return every line of a record file as a parsed object, asserting complete lines."""
        assert execution.records is not None
        self.assertTrue(execution.records.is_file(),
                        f"the bootstrap wrote no record file\n{execution.describe()}")
        text = execution.records.read_text(encoding="utf-8")
        if text:
            self.assertTrue(text.endswith("\n"), "every record line ends with a newline")
        return [json.loads(line) for line in text.splitlines()]

    def recorded(self, execution: Execution) -> list[tuple[str, str]]:
        """Return the merged (id, outcome) records that the bootstrap's reader yields."""
        assert execution.records is not None
        self.assertTrue(execution.records.is_file(),
                        f"the bootstrap wrote no record file\n{execution.describe()}")
        records, complete = load_bootstrap(self).read_records(execution.records)
        self.assertTrue(complete, "the record file holds only complete lines")
        return [(record["id"], record["outcome"]) for record in records]


class BootstrapParityTest(BootstrapAssertions):
    """The bootstrap matches direct execution and records the outermost run's tests."""

    def test_unittest_main_matches_direct_execution(self) -> None:
        fixture = BootstrapFixture(self)
        source = fixture.program("suites/main_form.py", MAIN_FORM)
        expected = [f"__main__.Outcomes.test_{name}" for name in (
            "error", "expected_failure", "fail", "pass", "skip", "unexpected_success")]
        for flags in FLAG_FORMS:
            with self.subTest(flags=flags):
                direct, booted = self.compare(fixture, source, flags)
                self.assertEqual(direct.returncode, 1)
                self.assertEqual([test_id for test_id, _ in self.recorded(booted)], expected)
                self.assertEqual(len(self.raw_records(booted)), direct.ran())

    def test_expected_failures_are_pass_and_unexpected_successes_are_fail(self) -> None:
        fixture = BootstrapFixture(self)
        source = fixture.program("suites/main_form.py", MAIN_FORM)
        _, booted = self.compare(fixture, source, ("-I",))
        self.assertEqual(self.recorded(booted), [
            ("__main__.Outcomes.test_error", "error"),
            ("__main__.Outcomes.test_expected_failure", "pass"),
            ("__main__.Outcomes.test_fail", "fail"),
            ("__main__.Outcomes.test_pass", "pass"),
            ("__main__.Outcomes.test_skip", "skip"),
            ("__main__.Outcomes.test_unexpected_success", "fail"),
        ])

    def test_main_without_exit_keeps_the_program_exit_status(self) -> None:
        fixture = BootstrapFixture(self)
        source = fixture.program("suites/exit_false_form.py", EXIT_FALSE_FORM)
        for flags in FLAG_FORMS:
            with self.subTest(flags=flags):
                direct, booted = self.compare(fixture, source, flags)
                self.assertEqual(direct.returncode, 3)
                self.assertEqual(self.recorded(booted), [
                    ("__main__.Passing.test_first", "pass"),
                    ("__main__.Passing.test_second", "pass"),
                ])

    def test_a_custom_runner_receives_the_argv_and_runs_its_selection(self) -> None:
        fixture = BootstrapFixture(self)
        source = fixture.program("suites/custom_runner_form.py", CUSTOM_RUNNER_FORM)
        for flags in FLAG_FORMS:
            with self.subTest(flags=flags):
                direct, booted = self.compare(fixture, source, flags, ("Beta",))
                self.assertEqual(direct.returncode, 1)
                self.assertEqual(booted.observed()["argv"], [source, "Beta"])
                self.assertEqual(self.recorded(booted), [
                    ("__main__.Beta.test_one", "pass"),
                    ("__main__.Beta.test_two", "fail"),
                ])

    def test_a_failing_subtest_is_fail_and_an_erroring_subtest_is_error(self) -> None:
        fixture = BootstrapFixture(self)
        source = fixture.program("suites/subtest_form.py", SUBTEST_FORM)
        for flags in FLAG_FORMS:
            with self.subTest(flags=flags):
                direct, booted = self.compare(fixture, source, flags)
                self.assertEqual(direct.returncode, 1)
                self.assertEqual(self.recorded(booted), [
                    ("__main__.Cases.test_subtest_error", "error"),
                    ("__main__.Cases.test_subtest_failure", "fail"),
                    ("__main__.Cases.test_subtest_pass", "pass"),
                ])

    def test_a_nested_runner_is_neither_recorded_nor_filtered(self) -> None:
        fixture = BootstrapFixture(self)
        source = fixture.program("suites/nested_form.py", NESTED_FORM)
        for flags in FLAG_FORMS:
            with self.subTest(flags=flags):
                direct, booted = self.compare(fixture, source, flags)
                self.assertEqual(direct.returncode, 0, direct.describe())
                self.assertEqual(self.recorded(booted), [
                    ("__main__.Outer.test_runs_nested", "pass"),
                    ("__main__.Sibling.test_one", "pass"),
                    ("__main__.Sibling.test_two", "pass"),
                ])
                self.assertEqual(len(self.raw_records(booted)), direct.ran())

    def test_a_test_added_twice_yields_one_record_with_the_worst_outcome(self) -> None:
        fixture = BootstrapFixture(self)
        source = fixture.program("suites/duplicate_form.py", DUPLICATE_FORM)
        for flags in FLAG_FORMS:
            with self.subTest(flags=flags):
                direct, booted = self.compare(fixture, source, flags)
                self.assertEqual(direct.returncode, 1)
                self.assertEqual(direct.ran(), 3)
                self.assertEqual(self.recorded(booted), [
                    ("__main__.Twice.test_once", "pass"),
                    ("__main__.Twice.test_twice", "fail"),
                ])

    def test_a_sibling_import_succeeds_only_where_direct_execution_succeeds(self) -> None:
        fixture = BootstrapFixture(self)
        source = fixture.program("suites/sibling_form.py", SIBLING_FORM)
        for flags in FLAG_FORMS:
            with self.subTest(flags=flags):
                direct, booted = self.compare(fixture, source, flags)
                if flags:
                    self.assertEqual(direct.returncode, 1)
                    for execution in (direct, booted):
                        self.assertIn("No module named 'sibling_helper'", execution.stderr)
                    self.assertEqual(self.recorded(booted), [])
                else:
                    self.assertEqual(direct.returncode, 0, direct.describe())
                    self.assertEqual(self.recorded(booted), [("__main__.UsesSibling.test_value", "pass")])

    def test_the_program_file_is_absolute_as_under_direct_execution(self) -> None:
        fixture = BootstrapFixture(self)
        written = fixture.program("suites/file_form.py", FILE_FORM)
        for source in (written, f"./{written}"):
            for flags in FLAG_FORMS:
                with self.subTest(source=source, flags=flags):
                    direct = fixture.direct(source, flags)
                    booted = fixture.bootstrap(source, flags)
                    expected = direct.observed()
                    self.assertIsNotNone(expected, direct.describe())
                    self.assertEqual(direct.returncode, 0, direct.describe())
                    self.assertEqual(expected["file"], os.path.join(expected["cwd"], source))
                    self.assertEqual(booted.observed(), expected,
                                     "the program file must equal direct execution's absolute "
                                     "path while argv keeps the source as written")
                    self.assertEqual(booted.returncode, 0, booted.describe())
                    self.assertEqual(self.recorded(booted), [(
                        "__main__.FileAfterDirectoryChange."
                        "test_sibling_resolves_after_a_directory_change", "pass")])


class BootstrapEdgeCaseTest(BootstrapAssertions):
    """Record format, unusual ids, empty suites, non-integer exits and crashes."""

    def test_each_record_is_one_json_line_with_the_documented_fields(self) -> None:
        fixture = BootstrapFixture(self)
        source = fixture.program("suites/main_form.py", MAIN_FORM)
        _, booted = self.compare(fixture, source, ("-I",))
        records = self.raw_records(booted)
        self.assertEqual(len(records), 6)
        for record in records:
            with self.subTest(record=record):
                self.assertIsInstance(record, dict)
                self.assertEqual(set(record), RECORD_FIELDS)
                self.assertIsInstance(record["id"], str)
                self.assertIn(record["outcome"], OUTCOMES)
                duration = record["duration_seconds"]
                self.assertIsInstance(duration, (int, float))
                self.assertNotIsInstance(duration, bool)
                self.assertGreaterEqual(duration, 0)

    def test_ids_with_dots_and_unicode_are_recorded_exactly(self) -> None:
        fixture = BootstrapFixture(self)
        source = fixture.program("suites/unicode_form.py", UNICODE_FORM)
        direct, booted = self.compare(fixture, source, ("-I",))
        self.assertEqual(direct.returncode, 0, direct.describe())
        self.assertEqual(self.recorded(booted), [
            ("__main__.Dotted.test_case[v1.2-ß]", "pass"),
            ("__main__.Ünicode.test_ä", "pass"),
        ])

    def test_a_suite_without_tests_matches_direct_execution_with_an_empty_record_file(self) -> None:
        fixture = BootstrapFixture(self)
        source = fixture.program("suites/empty_form.py", EMPTY_FORM)
        for flags in (("-I",), ()):
            with self.subTest(flags=flags):
                _, booted = self.compare(fixture, source, flags)
                self.assertEqual(self.raw_records(booted), [])

    def test_a_non_integer_exit_code_matches_direct_execution(self) -> None:
        fixture = BootstrapFixture(self)
        source = fixture.program("suites/non_integer_exit_form.py", NON_INTEGER_EXIT_FORM)
        direct, booted = self.compare(fixture, source, ("-I",))
        self.assertEqual(direct.returncode, 1)
        self.assertIn("fatal: stopped after the tests", booted.stderr)
        self.assertEqual(self.recorded(booted), [("__main__.Passing.test_pass", "pass")])

    def test_records_written_before_a_crash_are_kept(self) -> None:
        fixture = BootstrapFixture(self)
        source = fixture.program("suites/crash_form.py", CRASH_FORM)
        direct, booted = self.compare(fixture, source, ("-I",))
        self.assertEqual(direct.returncode, 7)
        self.assertEqual(self.recorded(booted), [("__main__.Crash.test_a_first", "pass")])

    def test_invalid_command_lines_are_usage_errors(self) -> None:
        fixture = BootstrapFixture(self)
        source = fixture.program("suites/main_form.py", MAIN_FORM)
        records = str(fixture.outputs / "usage.records.jsonl")
        cases = {
            "missing records option": ["--", source],
            "shard index equal to the count": ["--records", records, "--shard", "3/3", "--", source],
            "zero shards": ["--records", records, "--shard", "0/0", "--", source],
            "negative shard index": ["--records", records, "--shard", "-1/3", "--", source],
            "non-numeric shard": ["--records", records, "--shard", "x/3", "--", source],
            "shard without a count": ["--records", records, "--shard", "1", "--", source],
            "missing source": ["--records", records, "--"],
        }
        for name, options in cases.items():
            with self.subTest(case=name):
                booted = fixture.bootstrap(source, ("-I",), options=options)
                self.assertEqual(booted.returncode, 2, booted.describe())
                self.assertIsNone(booted.observed(), "the source must not run")


class BootstrapRecordReaderTest(unittest.TestCase):
    """The record reader and identity helper the engine shares with the bootstrap."""

    def write_records(self, text: str) -> Path:
        directory = tempfile.TemporaryDirectory(prefix="bootstrap-records-")
        self.addCleanup(directory.cleanup)
        path = Path(directory.name) / "records.jsonl"
        path.write_text(text, encoding="utf-8")
        return path

    @staticmethod
    def line(test_id: str, outcome: str) -> str:
        return json.dumps({"id": test_id, "outcome": outcome, "duration_seconds": 0.01}) + "\n"

    def test_duplicate_ids_merge_to_the_worst_outcome_in_first_seen_order(self) -> None:
        bootstrap = load_bootstrap(self)
        path = self.write_records("".join([
            self.line("a", "pass"), self.line("b", "fail"), self.line("a", "skip"),
            self.line("c", "skip"), self.line("a", "fail"), self.line("b", "error"),
            self.line("c", "pass"), self.line("a", "pass"), self.line("d", "pass"),
        ]))
        records, complete = bootstrap.read_records(path)
        self.assertTrue(complete)
        self.assertEqual([(record["id"], record["outcome"]) for record in records],
                         [("a", "fail"), ("b", "error"), ("c", "skip"), ("d", "pass")])

    def test_a_truncated_last_line_keeps_the_complete_lines(self) -> None:
        bootstrap = load_bootstrap(self)
        path = self.write_records(self.line("a", "pass") + self.line("b", "fail") + '{"id": "c", "outc')
        records, complete = bootstrap.read_records(path)
        self.assertFalse(complete)
        self.assertEqual([(record["id"], record["outcome"]) for record in records],
                         [("a", "pass"), ("b", "fail")])

    def test_an_empty_record_file_holds_no_record(self) -> None:
        bootstrap = load_bootstrap(self)
        self.assertEqual(bootstrap.read_records(self.write_records("")), ([], True))

    def test_coverage_identity_strips_only_a_leading_main_prefix(self) -> None:
        bootstrap = load_bootstrap(self)
        cases = {
            ("scripts/check-x.py", "__main__.Case.test_one"): "scripts/check-x.py::Case.test_one",
            ("scripts/check-x.py", "module.Case.test_one"): "scripts/check-x.py::module.Case.test_one",
            ("scripts/check-x.py", "pkg.__main__.Case.test_one"):
                "scripts/check-x.py::pkg.__main__.Case.test_one",
            ("tests/golden-runs.py", "__main__.Ünicode.test_case[v1.2-ß]"):
                "tests/golden-runs.py::Ünicode.test_case[v1.2-ß]",
        }
        for (source, test_id), identity in cases.items():
            with self.subTest(test_id=test_id):
                self.assertEqual(bootstrap.coverage_identity(source, test_id), identity)


class BootstrapShardTest(BootstrapAssertions):
    """A shard runs, at the outermost level only, the tests its identity digest selects."""

    def test_each_test_is_recorded_only_in_the_shard_its_digest_selects(self) -> None:
        fixture = BootstrapFixture(self)
        source = fixture.program("suites/shard_ten.py", SHARD_TEN_FORM)
        unsharded = fixture.bootstrap(source, ("-I",))
        self.assertEqual(unsharded.returncode, 0, unsharded.describe())
        everything = self.recorded(unsharded)
        self.assertEqual(len(everything), 10)
        selected = {
            index: [record for record in everything
                    if expected_shard(coverage_identity_of(source, record[0]), 3) == index]
            for index in range(3)
        }
        self.assertTrue(all(selected.values()), "the fixture names place tests in every shard")
        union: list[tuple[str, str]] = []
        for index in range(3):
            with self.subTest(shard=index):
                sharded = fixture.bootstrap(source, ("-I",), shard=f"{index}/3")
                self.assertEqual(sharded.returncode, 0, sharded.describe())
                records = self.recorded(sharded)
                self.assertEqual(records, selected[index])
                union += records
        self.assertEqual(sorted(union), sorted(everything))

    def test_a_shard_selecting_no_test_exits_zero_with_an_empty_record_file(self) -> None:
        fixture = BootstrapFixture(self)
        source = fixture.program("suites/shard_two.py", SHARD_TWO_FORM)
        tests = ["__main__.Two.test_alpha", "__main__.Two.test_beta"]
        shards = {test_id: expected_shard(coverage_identity_of(source, test_id), 3) for test_id in tests}
        empty = [index for index in range(3) if index not in shards.values()]
        self.assertTrue(empty, "two tests over three shards leave a shard without a test")
        for index in range(3):
            with self.subTest(shard=index):
                sharded = fixture.bootstrap(source, ("-I",), shard=f"{index}/3")
                self.assertEqual(sharded.returncode, 0, sharded.describe())
                if index in empty:
                    self.assertEqual(self.raw_records(sharded), [])
                else:
                    self.assertEqual(self.recorded(sharded),
                                     [(test_id, "pass") for test_id in tests if shards[test_id] == index])

    def test_a_nested_runner_runs_unfiltered_in_every_shard(self) -> None:
        fixture = BootstrapFixture(self)
        source = fixture.program("suites/nested_form.py", NESTED_FORM)
        unsharded = fixture.bootstrap(source, ("-I",))
        self.assertEqual(unsharded.returncode, 0, unsharded.describe())
        everything = self.recorded(unsharded)
        union: list[tuple[str, str]] = []
        for index in range(3):
            with self.subTest(shard=index):
                sharded = fixture.bootstrap(source, ("-I",), shard=f"{index}/3")
                self.assertEqual(sharded.returncode, 0, sharded.describe())
                union += self.recorded(sharded)
        self.assertEqual(sorted(union), sorted(everything))


# Sequential execution and reporting. Fixture runs start the launcher in a committed
# temporary checkout whose units append to counter and journal files outside the checkout;
# the validator unit is a stub that writes results records like the contract validator.

UNIT_STATUSES = ("pass", "fail", "timeout", "missing-dependency", "empty", "error", "interrupted", "not-run")
VERDICTS = ("within", "within-margin-warning", "exceeded", "exceeded-busy", "not-applicable", "not-enforced")
COVERAGE_OUTCOMES = ("pass", "fail", "error", "skip")
LOCK_NAME = "orchestrail-run-tests.lock"
RESULTS_NAME = "validator-results.bin"
RUN_LAYOUT = {"report.json", "logs", "records", "tmp", "bin", RESULTS_NAME, RESULTS_NAME + ".groups"}
VALIDATOR_ID = "contract-validator"
VALIDATOR_VARIABLES = ("ORCHESTRAIL_TEST_JOBS", "ORCHESTRAIL_TEST_TIMINGS", "ORCHESTRAIL_TEST_RESULTS")
FAKE_PYTEST_VERSION = "0.0.0+fixture"

PASS_LINE = re.compile(r"\[PASS\] (?P<id>\S+) (?P<duration>\d+\.\d)s")
FAIL_LINE = re.compile(r"\[FAIL\] (?P<id>\S+) (?P<duration>\d+\.\d)s (?P<status>\S+) exit=(?P<exit>\d+|none)")
EXCERPT_HEADER = re.compile(r"--- (?P<id>\S+): last 60 lines ---")
COVERAGE_LINE = re.compile(r"COVERAGE \S+ .+ \S+")
SUMMARY_LINES = (
    re.compile(r"=== All tests ==="),
    re.compile(r"  Units: (?P<passed>\d+) passed, (?P<not_passed>\d+) not passed"),
    re.compile(r"  Coverage: (?:(?P<violations>\d+) violations|(?P<not_compared>not compared))"),
    re.compile(r"  Wall: \d+\.\d{3}s; ceiling 900s: [a-z-]+(?: \([a-z-]+\))?"),
    re.compile(r"  Report: (?P<report>/.+)"),
)
START_LINE = re.compile(r"start (?P<id>\S+)")
DONE_LINE = re.compile(r"done (?P<id>\S+) (?P<status>\S+) \d+\.\ds")
UTC_MILLISECONDS = re.compile(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}\.\d{3}(?:Z|\+00:00)")
HEX_REVISION = re.compile(r"[0-9a-f]{40}")

REPORT_KEYS = {
    "schema_version", "run_id", "mode", "selection", "jobs", "jobs_source", "revision", "host",
    "interpreter", "tools", "started_at", "ended_at", "wall_seconds", "boottime_seconds",
    "ceiling", "units", "validator_groups", "coverage", "coverage_comparison",
    "leaked_processes", "exit_code",
}
UNIT_REPORT_KEYS = {
    "id", "status", "exit_code", "start_offset_seconds", "duration_seconds", "user_seconds",
    "system_seconds", "effective_slots", "logs", "peak_tree_rss_mib", "counts", "shards",
}
SHARD_REPORT_KEYS = {
    "index", "status", "exit_code", "start_offset_seconds", "duration_seconds", "user_seconds",
    "system_seconds", "peak_tree_rss_mib", "logs",
}
HOST_KEYS = {
    "cpu_model", "usable_cpus", "affinity_cpus", "cgroup_cpu_limit", "mem_total_mib",
    "mem_available_mib", "loadavg_1m", "kernel", "other_suite_processes",
    "other_suite_processes_during_run", "reference", "quiet", "cold_start", "conditions",
}
CEILING_REASONS = ("interrupted", "sequential-fallback", "partial-selection", "jobs-override",
                   "host-below-reference", "suspended")
COUNT_KEYS = {"ran", "skipped", "failures", "errors"}
GROUP_KEYS = {"ordinal", "name", "time_ms", "inner_ran", "inner_skipped"}
COVERAGE_KEYS = {"unit", "identity", "outcome", "duration_seconds"}

# A stand-in interpreter forwards every invocation to the real one; for `-c` code it first
# runs a prelude, so the runner's interpreter probe observes another version or no pytest.
STUB_DRIVER = '''import os
import sys

REAL = {real!r}
PRELUDE = {prelude!r}
arguments = sys.argv[1:]
if "-c" in arguments:
    index = arguments.index("-c")
    arguments[index + 1] = PRELUDE + arguments[index + 1]
os.execv(REAL, [REAL, *arguments])
'''
PYTHON_3_10_PRELUDE = '''import sys
class _Version(tuple):
    major, minor, micro, releaselevel, serial = 3, 10, 14, "final", 0
sys.version_info = _Version((3, 10, 14, "final", 0))
sys.hexversion = 0x030A0EF0
sys.version = "3.10.14 (fixture stand-in)"
'''
NO_PYTEST_PRELUDE = '''import sys
sys.modules["pytest"] = None
'''

MIXED_SUITE = '''import unittest


class Mixed(unittest.TestCase):
    def test_error(self):
        raise RuntimeError("an error")

    def test_fail(self):
        self.fail("a failure")

    def test_pass(self):
        pass

    @unittest.skip("skipped on purpose")
    def test_skip(self):
        pass


if __name__ == "__main__":
    unittest.main()
'''


def is_number(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def is_integer(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def has_three_decimals(value: Any) -> bool:
    return is_number(value) and round(value, 3) == value


def host_violations(host: dict[str, Any], keys: set[str] = HOST_KEYS) -> list[str]:
    """Return every way a host object departs from its types and the reference and quiet rules."""
    problems: list[str] = []

    def need(condition: bool, message: str) -> None:
        if not condition:
            problems.append(message)

    missing = sorted(keys - set(host))
    if missing:
        return [f"host lacks {missing}"]
    need(host["cpu_model"] is None or isinstance(host["cpu_model"], str), f"host.cpu_model {host['cpu_model']!r}")
    for key in ("usable_cpus", "affinity_cpus"):
        need(is_integer(host[key]) and host[key] >= 1, f"host.{key} {host[key]!r}")
    limit = host["cgroup_cpu_limit"]
    need(limit is None or (is_number(limit) and limit > 0), f"host.cgroup_cpu_limit {limit!r}")
    for key in ("mem_total_mib", "mem_available_mib", "loadavg_1m"):
        need(is_number(host[key]) and host[key] >= 0, f"host.{key} {host[key]!r}")
    need(isinstance(host["kernel"], str) and bool(host["kernel"]), f"host.kernel {host['kernel']!r}")
    for key in ("other_suite_processes", "other_suite_processes_during_run"):
        need(is_integer(host[key]) and host[key] >= 0, f"host.{key} {host[key]!r}")
    for key in ("reference", "quiet", "cold_start"):
        need(isinstance(host[key], bool), f"host.{key} {host[key]!r} is not a boolean")
    if "conditions" in keys:
        conditions = host["conditions"]
        need(isinstance(conditions, dict) and all(
            isinstance(name, str) and (value is True or value is False or value == "unknown")
            for name, value in conditions.items()), f"host.conditions {conditions!r}")
    if problems:
        return problems
    reference = host["usable_cpus"] >= 8 and host["mem_total_mib"] >= 14336
    need(host["reference"] is reference, "host.reference does not follow the usable CPUs and MemTotal")
    quiet = (host["loadavg_1m"] <= 1.0 and host["mem_available_mib"] >= 6144
             and host["other_suite_processes"] == 0 and host["other_suite_processes_during_run"] == 0)
    need(host["quiet"] is quiet, "host.quiet does not follow the load, MemAvailable and the foreign suite processes")
    return problems


def dm3_violations(report: Any) -> list[str]:
    """Return every way the report departs from the report schema, version 1."""
    problems: list[str] = []

    def need(condition: bool, message: str) -> None:
        if not condition:
            problems.append(message)

    def exact_keys(value: Any, keys: set[str], where: str) -> bool:
        if not isinstance(value, dict):
            problems.append(f"{where} is not an object")
            return False
        need(set(value) == keys, f"{where} keys differ: {sorted(set(value) ^ keys)}")
        return set(value) == keys

    def number_or_null(value: Any) -> bool:
        return value is None or is_number(value)

    if not exact_keys(report, REPORT_KEYS, "report"):
        return problems
    need(report["schema_version"] == 1 and is_integer(report["schema_version"]), "schema_version is not 1")
    try:
        need(uuid.UUID(str(report["run_id"])).version == 4 and isinstance(report["run_id"], str),
             "run_id is not a UUID4 string")
    except ValueError:
        problems.append("run_id is not a UUID")
    need(report["mode"] in ("parallel", "sequential"), f"mode {report['mode']!r}")
    need(report["selection"] in ("full", "partial"), f"selection {report['selection']!r}")
    need(is_integer(report["jobs"]) and report["jobs"] >= 1, f"jobs {report['jobs']!r}")
    need(report["jobs_source"] in ("default", "option", "environment"), f"jobs_source {report['jobs_source']!r}")
    revision = report["revision"]
    if exact_keys(revision, {"head", "dirty_paths"}, "revision"):
        need(revision["head"] is None or (isinstance(revision["head"], str)
                                          and HEX_REVISION.fullmatch(revision["head"]) is not None),
             f"revision.head {revision['head']!r}")
        need(isinstance(revision["dirty_paths"], list)
             and all(isinstance(path, str) for path in revision["dirty_paths"]), "revision.dirty_paths")
    if exact_keys(report["host"], HOST_KEYS, "host"):
        problems.extend(host_violations(report["host"]))
    interpreter = report["interpreter"]
    if exact_keys(interpreter, {"path", "version", "pytest_version"}, "interpreter"):
        need(isinstance(interpreter["path"], str) and os.path.isabs(interpreter["path"]), "interpreter.path")
        need(isinstance(interpreter["version"], str) and bool(interpreter["version"]), "interpreter.version")
        need(interpreter["pytest_version"] is None or isinstance(interpreter["pytest_version"], str),
             "interpreter.pytest_version")
    tools = report["tools"]
    if exact_keys(tools, {"bash", "git"}, "tools"):
        need(all(value is None or isinstance(value, str) for value in tools.values()), "tools values")
    for key in ("started_at", "ended_at"):
        need(isinstance(report[key], str) and UTC_MILLISECONDS.fullmatch(report[key]) is not None,
             f"{key} {report[key]!r} is not UTC ISO-8601 with milliseconds")
    for key in ("wall_seconds", "boottime_seconds"):
        need(is_number(report[key]), f"{key} is not a number")
        need(has_three_decimals(report[key]) and report[key] >= 0,
             f"{key} {report[key]!r} is not a number of seconds with three decimals")
    ceiling = report["ceiling"]
    if exact_keys(ceiling, {"limit_seconds", "warning_seconds", "verdict", "reason"}, "ceiling"):
        need(ceiling["verdict"] in VERDICTS, f"ceiling.verdict {ceiling['verdict']!r}")
        need(ceiling["reason"] is None or isinstance(ceiling["reason"], str), "ceiling.reason")
        need((ceiling["limit_seconds"], ceiling["warning_seconds"]) == (900, 810), "ceiling limits")
        if ceiling["verdict"] == "not-enforced":
            need(ceiling["reason"] == "sequential-fallback", f"ceiling.reason {ceiling['reason']!r} for not-enforced")
        elif ceiling["verdict"] == "not-applicable":
            need(ceiling["reason"] in CEILING_REASONS and ceiling["reason"] != "sequential-fallback",
                 f"ceiling.reason {ceiling['reason']!r} for not-applicable")
        else:
            need(ceiling["reason"] is None, f"ceiling.reason {ceiling['reason']!r} for {ceiling['verdict']}")
    units = report["units"]
    need(isinstance(units, list), "units is not an array")
    for index, unit in enumerate(units if isinstance(units, list) else []):
        where = f"units[{index}]"
        if not exact_keys(unit, UNIT_REPORT_KEYS, where):
            continue
        need(isinstance(unit["id"], str), f"{where}.id")
        need(unit["status"] in UNIT_STATUSES, f"{where}.status {unit['status']!r}")
        need(unit["exit_code"] is None or is_integer(unit["exit_code"]), f"{where}.exit_code")
        for key in ("start_offset_seconds", "duration_seconds"):
            need(is_number(unit[key]) and unit[key] >= 0, f"{where}.{key}")
        for key in ("user_seconds", "system_seconds"):
            if unit["exit_code"] is None:
                need(number_or_null(unit[key]), f"{where}.{key}")
            else:
                need(is_number(unit[key]) and unit[key] >= 0, f"{where}.{key} of a started unit")
        need(is_integer(unit["effective_slots"]) and unit["effective_slots"] >= 1, f"{where}.effective_slots")
        need(isinstance(unit["logs"], list) and all(isinstance(path, str) for path in unit["logs"]),
             f"{where}.logs")
        need(number_or_null(unit["peak_tree_rss_mib"]), f"{where}.peak_tree_rss_mib")
        if exact_keys(unit["counts"], COUNT_KEYS, f"{where}.counts"):
            need(all(value is None or is_integer(value) for value in unit["counts"].values()), f"{where}.counts values")
        need(isinstance(unit["shards"], list), f"{where}.shards")
        for shard_index, shard in enumerate(unit["shards"] if isinstance(unit["shards"], list) else []):
            shard_where = f"{where}.shards[{shard_index}]"
            if exact_keys(shard, SHARD_REPORT_KEYS, shard_where):
                need(shard["status"] in UNIT_STATUSES, f"{shard_where}.status")
    groups = report["validator_groups"]
    need(isinstance(groups, list), "validator_groups is not an array")
    for index, group in enumerate(groups if isinstance(groups, list) else []):
        where = f"validator_groups[{index}]"
        if exact_keys(group, GROUP_KEYS, where):
            need(is_integer(group["ordinal"]) and isinstance(group["name"], str), f"{where} ordinal or name")
            need(all(group[key] is None or is_integer(group[key]) for key in ("time_ms", "inner_ran", "inner_skipped")),
                 f"{where} counts")
    coverage = report["coverage"]
    need(isinstance(coverage, list), "coverage is not an array")
    for index, record in enumerate(coverage if isinstance(coverage, list) else []):
        where = f"coverage[{index}]"
        if exact_keys(record, COVERAGE_KEYS, where):
            need(isinstance(record["unit"], str) and isinstance(record["identity"], str), f"{where} names")
            need(record["outcome"] in COVERAGE_OUTCOMES, f"{where}.outcome {record['outcome']!r}")
            need(number_or_null(record["duration_seconds"]), f"{where}.duration_seconds")
    comparison = report["coverage_comparison"]
    if comparison is not None:
        exact_keys(comparison, {"baseline_revision", "relaxed_conditions", "violations"}, "coverage_comparison")
    need(is_integer(report["leaked_processes"]) and report["leaked_processes"] >= 0, "leaked_processes")
    need(is_integer(report["exit_code"]), "exit_code")
    return problems


class RunOutput:
    """The parsed stdout block of one test run."""

    def __init__(self, results: list[tuple[str, str, str | None]], excerpts: dict[str, list[str]],
                 coverage: list[str], summary: dict[str, str]) -> None:
        self.results = results
        self.excerpts = excerpts
        self.excerpt_order = list(excerpts)
        self.coverage = coverage
        self.summary = summary


def parse_output(test: unittest.TestCase, stdout: str, context: str) -> RunOutput:
    """Parse stdout against the output grammar: results, excerpts, coverage lines, summary."""
    lines = stdout.splitlines()
    test.assertGreaterEqual(len(lines), len(SUMMARY_LINES), f"stdout ends without the summary block\n{context}")
    summary: dict[str, str] = {}
    for pattern, line in zip(SUMMARY_LINES, lines[-len(SUMMARY_LINES):]):
        match = pattern.fullmatch(line)
        test.assertIsNotNone(match, f"summary line {line!r} does not match {pattern.pattern!r}\n{context}")
        assert match is not None
        summary.update({key: value for key, value in match.groupdict().items() if value is not None})
    body = lines[:-len(SUMMARY_LINES)]
    results: list[tuple[str, str, str | None]] = []
    index = 0
    while index < len(body):
        passed = PASS_LINE.fullmatch(body[index])
        failed = FAIL_LINE.fullmatch(body[index])
        if passed:
            results.append((passed["id"], "pass", None))
        elif failed:
            results.append((failed["id"], failed["status"], failed["exit"]))
        else:
            break
        index += 1
    excerpts: dict[str, list[str]] = {}
    coverage: list[str] = []
    current: str | None = None
    for line in body[index:]:
        header = EXCERPT_HEADER.fullmatch(line)
        if header:
            current = header["id"]
            test.assertNotIn(current, excerpts, f"two excerpts for {current}\n{context}")
            excerpts[current] = []
        elif current is not None:
            excerpts[current].append(line)
        elif COVERAGE_LINE.fullmatch(line):
            coverage.append(line)
        else:
            test.fail(f"unexpected stdout line {line!r}\n{context}")
    for line in lines:
        test.assertIsNone(START_LINE.fullmatch(line), f"progress line on stdout: {line!r}")
        test.assertIsNone(DONE_LINE.fullmatch(line), f"progress line on stdout: {line!r}")
    return RunOutput(results, excerpts, coverage, summary)


class RunResult:
    """One finished launcher run of a fixture checkout."""

    def __init__(self, test: unittest.TestCase, returncode: int, stdout: str, stderr: str,
                 clocks_stubbed: bool = False) -> None:
        self.test = test
        self.returncode = returncode
        self.stdout = stdout
        self.stderr = stderr
        self.clocks_stubbed = clocks_stubbed

    def describe(self) -> str:
        return f"exit {self.returncode}\nstdout:\n{self.stdout[-4000:]}\nstderr:\n{self.stderr[-4000:]}"

    def output(self) -> RunOutput:
        return parse_output(self.test, self.stdout, self.describe())

    def report_path(self) -> Path:
        value = self.output().summary["report"]
        self.test.assertTrue(os.path.isabs(value), f"Report: {value!r} is not absolute")
        return Path(value)

    def report(self) -> dict[str, Any]:
        path = self.report_path()
        self.test.assertTrue(path.is_file(), f"{path} does not exist\n{self.describe()}")
        report = json.loads(path.read_text(encoding="utf-8"))
        self.test.assertEqual(dm3_violations(report), [], f"the report departs from its schema\n{self.describe()}")
        self.test.assertEqual(report["exit_code"], self.returncode, "the report records the exit code")
        if not self.clocks_stubbed:
            gap = round(report["boottime_seconds"] - report["wall_seconds"], 3)
            self.test.assertTrue(0 <= gap <= 1.0, f"boottime_seconds - wall_seconds is {gap}, not between 0 and 1.000")
        return report

    def progress(self) -> list[str]:
        return [line for line in self.stderr.splitlines()
                if START_LINE.fullmatch(line) or DONE_LINE.fullmatch(line)]

    def error_lines(self) -> list[str]:
        return [line for line in self.stderr.splitlines() if line.startswith("ERROR: ")]


def unit_report(test: unittest.TestCase, report: dict[str, Any], unit_id: str) -> dict[str, Any]:
    for unit in report["units"]:
        if unit["id"] == unit_id:
            return unit
    test.fail(f"the report holds no unit {unit_id}")


def coverage_of(report: dict[str, Any]) -> list[tuple[str, str, str]]:
    return [(record["unit"], record["identity"], record["outcome"]) for record in report["coverage"]]


def validator_program(markers: Path, records: str = r"PASS\tstub result\0",
                      stdout: str = "[PASS] stub result", groups: dict[str, str] | None = None,
                      index: str | None = None, status: int = 0) -> str:
    """Return a validator stub that writes results records like the contract validator.

    It saves the test variables it received, counts its runs, appends the records (a printf
    format) to the results file, optionally writes acceptance group logs and their index,
    prints the given stdout and exits with the given status.
    """
    lines = [
        "#!/bin/bash",
        "for name in " + " ".join(VALIDATOR_VARIABLES) + "; do",
        '    printf \'%s=%s\\n\' "$name" "${!name-<unset>}"',
        f"done > '{markers}/{VALIDATOR_ID}.env'",
        f"printf '%s\\n' \"$PWD\" >> '{markers}/{VALIDATOR_ID}.count'",
        f"printf '{records}' >> \"${{ORCHESTRAIL_TEST_RESULTS:?}}\"",
    ]
    if groups is not None or index is not None:
        lines.append('mkdir -p "$ORCHESTRAIL_TEST_RESULTS.groups"')
    if index is not None:
        lines.append(f"printf '{index}' > \"$ORCHESTRAIL_TEST_RESULTS.groups/index.tsv\"")
    for name, text in (groups or {}).items():
        lines.append(f"printf '%s' {shlex.quote(text)} > \"$ORCHESTRAIL_TEST_RESULTS.groups/{name}\"")
    lines.append(f"printf '%s' {shlex.quote(stdout + chr(10))}")
    lines.append(f"exit {status}")
    return "\n".join(lines) + "\n"


def counting_unit(markers: Path, unit_id: str, status: int = 0, extra: str = "") -> str:
    """Return a shell unit body that appends one line to its counter and exits with status."""
    return f"printf '%s\\n' run >> '{markers}/{unit_id}.count'\n{extra}exit {status}\n"


def wait_for(test: unittest.TestCase, path: Path, process: subprocess.Popen[str]) -> None:
    """Wait for a handshake file, failing when the process ends first or the watchdog expires."""
    deadline = time.monotonic() + WATCHDOG_SECONDS
    while not path.exists():
        if process.poll() is not None:
            stdout, stderr = process.communicate()
            test.fail(f"the run ended with {process.returncode} before {path.name} appeared\n"
                      f"stdout:\n{stdout[-3000:]}\nstderr:\n{stderr[-3000:]}")
        if time.monotonic() > deadline:
            test.fail(f"watchdog: {path.name} did not appear")
        time.sleep(0.02)


def make_pytest_environment(directory: Path) -> Path:
    """Create a virtual environment whose site-packages holds a stand-in pytest module."""
    subprocess.run([sys.executable, "-m", "venv", "--without-pip", str(directory)], check=True,
                   capture_output=True, env=scrubbed_environment(), timeout=WATCHDOG_SECONDS)
    python = directory / "bin" / "python"
    purelib = subprocess.run(
        [str(python), "-I", "-c", "import sysconfig; print(sysconfig.get_path('purelib'))"],
        check=True, capture_output=True, text=True, env=scrubbed_environment(), timeout=WATCHDOG_SECONDS,
    ).stdout.strip()
    Path(purelib, "pytest.py").write_text(f"__version__ = {FAKE_PYTEST_VERSION!r}\n", encoding="utf-8")
    return python


def interpreter_stub(directory: Path, name: str, prelude: str) -> Path:
    """Return an executable stand-in interpreter that runs `prelude` before `-c` code."""
    directory.mkdir(parents=True, exist_ok=True)
    driver = directory / f"{name}-driver.py"
    driver.write_text(STUB_DRIVER.format(real=sys.executable, prelude=prelude), encoding="utf-8")
    stub = directory / name
    stub.write_text(f"#!/bin/sh\nexec {shlex.quote(sys.executable)} -I {shlex.quote(str(driver))} \"$@\"\n",
                    encoding="utf-8")
    stub.chmod(0o755)
    return stub


@contextlib.contextmanager
def without_attribute(target: Any, name: str) -> Iterator[None]:
    """Remove `name` from `target` for the duration of the block, then restore it if it existed."""
    missing = object()
    original = getattr(target, name, missing)
    if original is not missing:
        delattr(target, name)
    try:
        yield
    finally:
        if original is not missing:
            setattr(target, name, original)


class RunFixture:
    """A committed temporary checkout whose definition lists the units a test adds."""

    def __init__(self, test: unittest.TestCase) -> None:
        self.test = test
        self.fixture = Fixture(test)
        self.root = self.fixture.root
        self.markers = self.fixture.markers
        self.base = self.root.parent
        self.tmp = self.base / "tmp"
        self.tmp.mkdir()
        self.units: list[dict[str, Any]] = []
        test.addCleanup(stop_leftover_processes, test, self.base)

    def program(self, name: str, text: str) -> Path:
        """Write a helper program into the fixture directory, outside the checkout."""
        path = self.base / name
        if not path.exists():
            path.write_text(text, encoding="utf-8")
        return path

    def script(self, body: str) -> str:
        """Return a shell unit body with the handshake helpers and the fixture paths filled in."""
        replacements = {
            "@PY@": shlex.quote(sys.executable),
            "@SLEEPER@": shlex.quote(str(self.program("sleeper.py", SLEEPER_PROGRAM))),
            "@HOG@": shlex.quote(str(self.program("hog.py", HOG_PROGRAM))),
            "@MARK@": shlex.quote(str(self.markers)),
        }
        for placeholder, value in replacements.items():
            body = body.replace(placeholder, value)
        return SHELL_HELPERS + body

    def pid(self, name: str) -> int:
        """Return the process id a helper program wrote into its handshake file."""
        return int((self.markers / name).read_text(encoding="utf-8"))

    def add(self, unit_id: str, kind: str, source: str, text: str, argv: list[str] | None = None,
            **overrides: Any) -> str:
        self.fixture.write(source, text)
        unit = fixture_unit(unit_id, kind, source, **overrides)
        if argv is not None:
            unit["argv"] = argv
        self.units.append(unit)
        return source

    def shell(self, unit_id: str, body: str, kind: str = "check", **overrides: Any) -> str:
        return self.add(unit_id, kind, f"scripts/check-{unit_id}.sh", "#!/bin/bash\n" + body, **overrides)

    def python(self, unit_id: str, text: str, kind: str = "unittest", flags: tuple[str, ...] = ("-I",),
               **overrides: Any) -> str:
        source = f"scripts/check-{unit_id}.py"
        return self.add(unit_id, kind, source, text, argv=["{python}", *flags, source], **overrides)

    def counter(self, unit_id: str, status: int = 0, extra: str = "", **overrides: Any) -> str:
        return self.shell(unit_id, counting_unit(self.markers, unit_id, status, extra), **overrides)

    def validator(self, program: str | None = None) -> None:
        text = program if program is not None else validator_program(self.markers)
        self.add(VALIDATOR_ID, "validator", "scripts/validate-contracts.sh", text)

    def python_validator(self) -> None:
        text = (
            "import os\n\n"
            "with open(os.environ['ORCHESTRAIL_TEST_RESULTS'], 'ab') as handle:\n"
            "    handle.write(b'PASS\\tstub result\\0')\n"
            "print('[PASS] stub result')\n"
        )
        source = "scripts/validate-contracts.py"
        self.add(VALIDATOR_ID, "validator", source, text, argv=["{python}", "-I", source])

    def commit(self) -> None:
        definition = base_definition()
        definition["units"] = self.units
        self.fixture.write_definition(definition)
        self.fixture.git("add", "-A")
        self.fixture.git("commit", "-q", "--no-gpg-sign", "-m", "units")

    def environment(self, **extra: str) -> dict[str, str]:
        """Return the caller environment of a fixture run: one job unless a test names another count.

        Tests of the default job count use `default_jobs_environment` instead.
        """
        return scrubbed_environment(**{"TMPDIR": str(self.tmp), "ORCHESTRAIL_TEST_JOBS": "1", **extra})

    def run(self, *arguments: str, environment: dict[str, str] | None = None,
            cwd: Path | None = None) -> RunResult:
        completed = subprocess.run(
            [BASH, LAUNCHER_REL, *arguments], cwd=cwd or self.root,
            env=environment if environment is not None else self.environment(),
            stdin=subprocess.DEVNULL, capture_output=True, text=True, encoding="utf-8",
            errors="replace", timeout=WATCHDOG_SECONDS,
        )
        return RunResult(self.test, completed.returncode, completed.stdout, completed.stderr)

    def run_in_process(self, *arguments: str, patches: tuple[Any, ...] = (),
                       engine_patches: Callable[[ModuleType], Iterable[Any]] | None = None) -> RunResult:
        """Run the fixture's engine in this process, with the given patches applied.

        `engine_patches` receives the loaded engine module and returns further patches.
        """
        path = self.root / ENGINE_REL
        spec = importlib.util.spec_from_file_location(f"run_tests_engine_{uuid.uuid4().hex}", path)
        assert spec is not None and spec.loader is not None
        engine = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(engine)
        if engine_patches is not None:
            patches = (*patches, *engine_patches(engine))
        stdout, stderr = io.StringIO(), io.StringIO()
        with contextlib.ExitStack() as stack:
            stack.enter_context(mock.patch.dict(os.environ, self.environment(), clear=True))
            stack.enter_context(contextlib.redirect_stdout(stdout))
            stack.enter_context(contextlib.redirect_stderr(stderr))
            for patch in patches:
                stack.enter_context(patch)
            try:
                code = engine.main(list(arguments))
            except SystemExit as exit_request:
                code = exit_request.code if isinstance(exit_request.code, int) else 1
        return RunResult(self.test, code, stdout.getvalue(), stderr.getvalue())

    def lines(self, name: str) -> list[str]:
        path = self.markers / name
        return path.read_text(encoding="utf-8").splitlines() if path.exists() else []

    def counts(self, *unit_ids: str) -> dict[str, int]:
        return {unit_id: len(self.lines(f"{unit_id}.count")) for unit_id in unit_ids}

    def head(self) -> str:
        return subprocess.run(
            [GIT, "rev-parse", "HEAD"], cwd=self.root, env=git_environment(), check=True,
            capture_output=True, text=True, timeout=WATCHDOG_SECONDS,
        ).stdout.strip()


class PytestEnvironmentTestCase(unittest.TestCase):
    """Provides one virtual environment with a stand-in pytest per test class."""

    pytest_python: Path

    @classmethod
    def setUpClass(cls) -> None:
        super().setUpClass()
        directory = tempfile.TemporaryDirectory(prefix="run-tests-venv-")
        cls.addClassCleanup(directory.cleanup)
        cls.pytest_python = make_pytest_environment(Path(directory.name) / "venv")


@functools.cache
def runner_refuses_host() -> bool:
    """Run a single disposable counter once per suite to observe the real preflight."""
    probe = unittest.TestCase()
    try:
        fixture = RunFixture(probe)
        fixture.validator()
        fixture.counter("probe", 0)
        fixture.commit()
        result = fixture.run()
        return result.returncode == 3 and result.stderr.splitlines() == ["ERROR: Linux is required"]
    finally:
        probe.doCleanups()


class SequentialRunTest(unittest.TestCase):
    """Units run once each, one at a time in test-set order, with their output kept apart."""

    def test_each_unit_runs_exactly_once_when_one_unit_fails(self) -> None:
        if runner_refuses_host():
            self.skipTest("All-tests runner refuses execution (exit 3, Linux is required)")
        fixture = RunFixture(self)
        fixture.validator()
        for unit_id, status in (("first", 0), ("second", 1), ("third", 0)):
            fixture.counter(unit_id, status)
        fixture.commit()
        result = fixture.run()
        self.assertEqual(result.returncode, 1, result.describe())
        self.assertEqual(fixture.counts(VALIDATOR_ID, "first", "second", "third"),
                         {VALIDATOR_ID: 1, "first": 1, "second": 1, "third": 1})

    def test_units_run_one_at_a_time_in_test_set_order(self) -> None:
        if runner_refuses_host():
            self.skipTest("All-tests runner refuses execution (exit 3, Linux is required)")
        for arguments in ((), ("--sequential",)):
            with self.subTest(arguments=arguments):
                fixture = RunFixture(self)
                journal = fixture.markers / "journal"
                fixture.validator()
                order = ["zeta", "alpha", "middle"]
                for unit_id in order:
                    fixture.shell(unit_id, f"printf 'start {unit_id}\\n' >> '{journal}'\n"
                                           f"printf 'end {unit_id}\\n' >> '{journal}'\n")
                fixture.commit()
                result = fixture.run(*arguments, "--keep")
                self.assertEqual(result.returncode, 0, result.describe())
                self.assertEqual(fixture.lines("journal"),
                                 [f"{event} {unit_id}" for unit_id in order for event in ("start", "end")])
                started = [START_LINE.fullmatch(line)["id"] for line in result.progress()
                           if START_LINE.fullmatch(line)]
                self.assertEqual(started, [VALIDATOR_ID, *order])
                report = result.report()
                self.assertEqual(report["mode"], "sequential")
                self.assertEqual(report["jobs"], 1)
                self.assertEqual([unit["id"] for unit in report["units"]], [VALIDATOR_ID, *order])
                self.assertEqual({unit["effective_slots"] for unit in report["units"]}, {1})

    def test_the_validator_receives_one_job_its_results_file_and_timings(self) -> None:
        if runner_refuses_host():
            self.skipTest("All-tests runner refuses execution (exit 3, Linux is required)")
        fixture = RunFixture(self)
        fixture.validator()
        dump = "".join(
            f"printf '%s=%s\\n' {name} \"${{{name}-<unset>}}\" >> '{fixture.markers}/other.env'\n"
            for name in VALIDATOR_VARIABLES
        )
        fixture.shell("other", dump)
        fixture.commit()
        report_dir = fixture.base / "report"
        result = fixture.run("--report-dir", str(report_dir), environment=default_jobs_environment(fixture))
        self.assertEqual(result.returncode, 0, result.describe())
        received = dict(line.split("=", 1) for line in fixture.lines(f"{VALIDATOR_ID}.env"))
        self.assertEqual(received["ORCHESTRAIL_TEST_JOBS"], "1")
        self.assertEqual(received["ORCHESTRAIL_TEST_TIMINGS"], "1")
        self.assertEqual(os.path.realpath(received["ORCHESTRAIL_TEST_RESULTS"]),
                         os.path.realpath(report_dir / RESULTS_NAME))
        self.assertEqual(fixture.lines("other.env"), [f"{name}=<unset>" for name in VALIDATOR_VARIABLES])

    def test_stdout_holds_only_the_summary_block_and_stderr_the_progress(self) -> None:
        if runner_refuses_host():
            self.skipTest("All-tests runner refuses execution (exit 3, Linux is required)")
        fixture = RunFixture(self)
        fixture.validator()
        fixture.counter("passing", 0)
        fixture.counter("failing", 4)
        fixture.commit()
        result = fixture.run()
        self.assertEqual(result.returncode, 1, result.describe())
        output = result.output()
        self.assertEqual(output.results, [(VALIDATOR_ID, "pass", None), ("passing", "pass", None),
                                          ("failing", "fail", "4")])
        self.assertEqual(output.summary["passed"], "2")
        self.assertEqual(output.summary["not_passed"], "1")
        progress = [(match.group(0).split()[0], match["id"], match.groupdict().get("status"))
                    for line in result.progress()
                    for match in (START_LINE.fullmatch(line) or DONE_LINE.fullmatch(line),) if match]
        self.assertEqual(progress, [
            ("start", VALIDATOR_ID, None), ("done", VALIDATOR_ID, "pass"),
            ("start", "passing", None), ("done", "passing", "pass"),
            ("start", "failing", None), ("done", "failing", "fail"),
        ])

    def test_unit_output_stays_in_its_own_log_files(self) -> None:
        if runner_refuses_host():
            self.skipTest("All-tests runner refuses execution (exit 3, Linux is required)")
        fixture = RunFixture(self)
        fixture.validator()
        fixture.shell("chatty", "printf 'chatty-stdout-line\\n'\nprintf 'chatty-stderr-line\\n' >&2\n")
        fixture.python("suite", "import unittest\n\n\nclass Quiet(unittest.TestCase):\n"
                                "    def test_quiet(self):\n        print('suite-stdout-line')\n\n\n"
                                "if __name__ == '__main__':\n    unittest.main()\n")
        fixture.commit()
        report_dir = fixture.base / "report"
        result = fixture.run("--report-dir", str(report_dir))
        self.assertEqual(result.returncode, 0, result.describe())
        for marker in ("chatty-stdout-line", "chatty-stderr-line", "suite-stdout-line", "Ran 1 test"):
            self.assertNotIn(marker, result.stdout)
            self.assertNotIn(marker, result.stderr)
        report = result.report()
        logs = {Path(path).name: Path(path) for path in unit_report(self, report, "chatty")["logs"]}
        self.assertEqual(set(logs), {"chatty.out", "chatty.err"})
        for path in logs.values():
            self.assertEqual(os.path.realpath(path.parent), os.path.realpath(report_dir / "logs"))
        self.assertEqual(logs["chatty.out"].read_text(encoding="utf-8"), "chatty-stdout-line\n")
        self.assertEqual(logs["chatty.err"].read_text(encoding="utf-8"), "chatty-stderr-line\n")
        suite_logs = {Path(path).name: Path(path) for path in unit_report(self, report, "suite")["logs"]}
        self.assertIn("suite-stdout-line", suite_logs["suite.out"].read_text(encoding="utf-8"))
        self.assertIn("Ran 1 test", suite_logs["suite.err"].read_text(encoding="utf-8"))

    def test_a_unit_runs_from_the_repository_root_with_its_source_as_written(self) -> None:
        if runner_refuses_host():
            self.skipTest("All-tests runner refuses execution (exit 3, Linux is required)")
        fixture = RunFixture(self)
        fixture.validator()
        observation = fixture.markers / "where.json"
        source = fixture.python("where", (
            "import json\nimport os\nimport sys\nimport unittest\n\n\n"
            "class Where(unittest.TestCase):\n    def test_where(self):\n        pass\n\n\n"
            "if __name__ == '__main__':\n"
            f"    with open({str(observation)!r}, 'w', encoding='utf-8') as handle:\n"
            "        json.dump({'cwd': os.getcwd(), 'argv0': sys.argv[0], 'file': __file__,\n"
            "                   'resolved': os.path.realpath(__file__)}, handle)\n"
            "    unittest.main()\n"
        ), flags=())
        fixture.commit()
        result = fixture.run()
        self.assertEqual(result.returncode, 0, result.describe())
        observed = json.loads(observation.read_text(encoding="utf-8"))
        self.assertEqual(os.path.realpath(observed["cwd"]), os.path.realpath(fixture.root))
        self.assertEqual(observed["argv0"], source)
        self.assertEqual(observed["file"], os.path.join(observed["cwd"], source))
        self.assertEqual(observed["resolved"], os.path.realpath(fixture.root / source))

    def test_a_sharded_unit_runs_once_without_shards(self) -> None:
        if runner_refuses_host():
            self.skipTest("All-tests runner refuses execution (exit 3, Linux is required)")
        fixture = RunFixture(self)
        fixture.validator()
        counter = fixture.markers / "sharded.count"
        tests = "".join(f"    def test_{name}(self):\n        pass\n\n" for name in ("a", "b", "c", "d"))
        source = fixture.python("sharded", (
            "import unittest\n\n"
            f"with open({str(counter)!r}, 'a', encoding='utf-8') as handle:\n    handle.write('run\\n')\n\n\n"
            f"class Many(unittest.TestCase):\n{tests}\n"
            "if __name__ == '__main__':\n    unittest.main()\n"
        ), shards=3)
        fixture.commit()
        result = fixture.run("--keep")
        self.assertEqual(result.returncode, 0, result.describe())
        self.assertEqual(fixture.lines("sharded.count"), ["run"])
        report = result.report()
        self.assertEqual(unit_report(self, report, "sharded")["shards"], [])
        self.assertEqual([identity for unit, identity, _ in coverage_of(report) if unit == "sharded"],
                         [f"{source}::Many.test_{name}" for name in ("a", "b", "c", "d")])

    def test_only_runs_the_named_units_in_test_set_order(self) -> None:
        if runner_refuses_host():
            self.skipTest("All-tests runner refuses execution (exit 3, Linux is required)")
        fixture = RunFixture(self)
        fixture.validator()
        for unit_id in ("first", "second", "third"):
            fixture.counter(unit_id)
        fixture.commit()
        result = fixture.run("--only", "third,first", "--keep")
        self.assertEqual(result.returncode, 0, result.describe())
        self.assertEqual(fixture.counts(VALIDATOR_ID, "first", "second", "third"),
                         {VALIDATOR_ID: 0, "first": 1, "second": 0, "third": 1})
        output = result.output()
        self.assertEqual([unit_id for unit_id, _, _ in output.results], ["first", "third"])
        self.assertIn("not_compared", output.summary)
        report = result.report()
        self.assertEqual(report["selection"], "partial")
        self.assertEqual([unit["id"] for unit in report["units"]], ["first", "third"])
        self.assertIsNone(report["coverage_comparison"])

    def test_only_with_an_unknown_id_is_a_usage_error(self) -> None:
        fixture = RunFixture(self)
        fixture.validator()
        fixture.counter("first")
        fixture.commit()
        result = fixture.run("--only", "first,nope")
        self.assertEqual(result.returncode, 2, result.describe())
        self.assertNotIn("unrecognized arguments", result.stderr)
        self.assertTrue(any(re.search(r"\bnope\b", line) for line in result.error_lines()), result.describe())
        self.assertEqual(fixture.counts(VALIDATOR_ID, "first"), {VALIDATOR_ID: 0, "first": 0})

    def test_a_unit_that_prints_nothing_passes_on_its_exit_code(self) -> None:
        if runner_refuses_host():
            self.skipTest("All-tests runner refuses execution (exit 3, Linux is required)")
        fixture = RunFixture(self)
        fixture.validator()
        fixture.shell("silent", "exit 0\n")
        fixture.commit()
        result = fixture.run("--report-dir", str(fixture.base / "report"))
        self.assertEqual(result.returncode, 0, result.describe())
        silent = unit_report(self, result.report(), "silent")
        self.assertEqual(silent["status"], "pass")
        self.assertEqual(sorted(Path(path).read_text(encoding="utf-8") for path in silent["logs"]), ["", ""])


class PreconditionTest(PytestEnvironmentTestCase):
    """The platform, the run interpreter, pytest and every unit source are checked first."""

    def fixture_with_counters(self, *unit_ids: str, requires_pytest: bool = False) -> RunFixture:
        fixture = RunFixture(self)
        fixture.validator()
        for unit_id in unit_ids:
            fixture.counter(unit_id, requires=["pytest"] if requires_pytest else [])
        fixture.commit()
        return fixture

    def assert_nothing_ran(self, fixture: RunFixture, *unit_ids: str) -> None:
        self.assertEqual(set(fixture.counts(VALIDATOR_ID, *unit_ids).values()), {0}, "no unit may start")

    def test_a_missing_unit_source_stops_the_run_before_any_unit(self) -> None:
        if runner_refuses_host():
            self.skipTest("All-tests runner refuses execution (exit 3, Linux is required)")
        cases = {"one source": ("gone",), "two sources": ("gone", "lost")}
        for name, missing in cases.items():
            with self.subTest(case=name):
                fixture = self.fixture_with_counters("present", *missing)
                for unit_id in missing:
                    (fixture.root / f"scripts/check-{unit_id}.sh").unlink()
                result = fixture.run()
                self.assertEqual(result.returncode, 3, result.describe())
                for unit_id in missing:
                    self.assertTrue(any(f"scripts/check-{unit_id}.sh" in line for line in result.error_lines()),
                                    result.describe())
                self.assertEqual(len(result.error_lines()), len(missing), result.describe())
                self.assert_nothing_ran(fixture, "present")

    def test_an_interpreter_older_than_3_11_stops_the_run(self) -> None:
        if runner_refuses_host():
            self.skipTest("All-tests runner refuses execution (exit 3, Linux is required)")
        fixture = self.fixture_with_counters("present")
        stub = interpreter_stub(fixture.base / "interpreters", "python3.10", PYTHON_3_10_PRELUDE)
        result = fixture.run(environment=fixture.environment(ORCHESTRAIL_TEST_PYTHON=str(stub)))
        self.assertEqual(result.returncode, 3, result.describe())
        self.assertTrue(any("3.10" in line and "3.11" in line for line in result.error_lines()), result.describe())
        self.assert_nothing_ran(fixture, "present")

    def test_a_missing_pytest_stops_the_run_with_the_provisioning_line(self) -> None:
        if runner_refuses_host():
            self.skipTest("All-tests runner refuses execution (exit 3, Linux is required)")
        fixture = self.fixture_with_counters("golden", requires_pytest=True)
        stub = interpreter_stub(fixture.base / "interpreters", "python-without-pytest", NO_PYTEST_PRELUDE)
        result = fixture.run(environment=fixture.environment(ORCHESTRAIL_TEST_PYTHON=str(stub)))
        self.assertEqual(result.returncode, 3, result.describe())
        lines = result.stderr.splitlines()
        positions = [index for index, line in enumerate(lines) if line.startswith("ERROR: ") and "pytest" in line]
        self.assertEqual(len(positions), 1, result.describe())
        provisioning = lines[positions[0] + 1] if positions[0] + 1 < len(lines) else ""
        self.assertIn("-m venv", provisioning)
        self.assertIn("pip install pytest", provisioning)
        self.assert_nothing_ran(fixture, "golden")

    def test_pytest_is_not_required_when_no_unit_lists_it(self) -> None:
        if runner_refuses_host():
            self.skipTest("All-tests runner refuses execution (exit 3, Linux is required)")
        fixture = self.fixture_with_counters("plain")
        stub = interpreter_stub(fixture.base / "interpreters", "python-without-pytest", NO_PYTEST_PRELUDE)
        result = fixture.run(environment=fixture.environment(ORCHESTRAIL_TEST_PYTHON=str(stub)))
        self.assertEqual(result.returncode, 0, result.describe())
        self.assertEqual(fixture.counts("plain"), {"plain": 1})

    def test_a_missing_or_non_executable_interpreter_stops_the_run(self) -> None:
        if runner_refuses_host():
            self.skipTest("All-tests runner refuses execution (exit 3, Linux is required)")
        fixture = self.fixture_with_counters("present")
        not_executable = fixture.base / "not-executable-python"
        not_executable.write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")
        not_executable.chmod(0o644)
        for path in (fixture.base / "no-such-python", not_executable):
            with self.subTest(interpreter=path.name):
                result = fixture.run(environment=fixture.environment(ORCHESTRAIL_TEST_PYTHON=str(path)))
                self.assertEqual(result.returncode, 3, result.describe())
                self.assertTrue(any(str(path) in line for line in result.error_lines()), result.describe())
                self.assert_nothing_ran(fixture, "present")

    def test_a_relative_interpreter_path_is_a_usage_error(self) -> None:
        fixture = self.fixture_with_counters("present")
        for value in ("python3", "venv/bin/python"):
            with self.subTest(value=value):
                result = fixture.run(environment=fixture.environment(ORCHESTRAIL_TEST_PYTHON=value))
                self.assertEqual(result.returncode, 2, result.describe())
                self.assertTrue(any("ORCHESTRAIL_TEST_PYTHON" in line for line in result.error_lines()),
                                result.describe())
                self.assert_nothing_ran(fixture, "present")

    def test_units_see_the_virtual_environment_of_the_run_interpreter(self) -> None:
        if runner_refuses_host():
            self.skipTest("All-tests runner refuses execution (exit 3, Linux is required)")
        fixture = RunFixture(self)
        fixture.validator()
        fixture.shell("prefix-shell", "python3 -c 'import pytest, sys; print(sys.prefix)'\n")
        fixture.python("prefix-python", "import pytest\nimport sys\n\nprint(sys.prefix)\n", kind="check")
        fixture.commit()
        report_dir = fixture.base / "report"
        interpreter = str(self.pytest_python)
        result = fixture.run("--report-dir", str(report_dir),
                             environment=fixture.environment(ORCHESTRAIL_TEST_PYTHON=interpreter))
        self.assertEqual(result.returncode, 0, result.describe())
        report = result.report()
        self.assertEqual(report["interpreter"]["path"], interpreter)
        self.assertEqual(report["interpreter"]["pytest_version"], FAKE_PYTEST_VERSION)
        prefix = os.path.realpath(self.pytest_python.parent.parent)
        for unit_id in ("prefix-shell", "prefix-python"):
            with self.subTest(unit=unit_id):
                out = (report_dir / "logs" / f"{unit_id}.out").read_text(encoding="utf-8").strip()
                self.assertEqual(os.path.realpath(out), prefix)
        wrapper = report_dir / "bin" / "python3"
        self.assertFalse(wrapper.is_symlink(), "bin/python3 is a script, not a symlink")
        self.assertTrue(wrapper.is_file() and os.access(wrapper, os.X_OK))

    def test_without_the_variable_the_interpreter_is_python3_on_the_path(self) -> None:
        if runner_refuses_host():
            self.skipTest("All-tests runner refuses execution (exit 3, Linux is required)")
        fixture = self.fixture_with_counters("present")
        environment = fixture.environment()
        expected = subprocess.run(
            ["python3", "-c", "import sys; print(sys.executable); print(sys.version)"], env=environment,
            check=True, capture_output=True, text=True, timeout=WATCHDOG_SECONDS,
        ).stdout.splitlines()
        result = fixture.run("--report-dir", str(fixture.base / "report"), environment=environment)
        self.assertEqual(result.returncode, 0, result.describe())
        interpreter = result.report()["interpreter"]
        self.assertEqual(interpreter["path"], expected[0])
        self.assertEqual(interpreter["version"], "\n".join(expected[1:]))

    def test_a_platform_other_than_linux_stops_the_engine(self) -> None:
        fixture = self.fixture_with_counters("present")
        result = fixture.run_in_process(patches=(mock.patch.object(sys, "platform", "darwin"),))
        self.assertEqual(result.returncode, 3, result.describe())
        self.assertIn("ERROR: Linux is required", result.stderr.splitlines(), result.describe())
        self.assert_nothing_ran(fixture, "present")

    def test_a_host_without_a_boot_clock_still_reports_the_platform(self) -> None:
        fixture = self.fixture_with_counters("present")
        result = fixture.run_in_process(patches=(
            mock.patch.object(sys, "platform", "darwin"),
            without_attribute(time, "CLOCK_BOOTTIME"),
        ))
        self.assertEqual(result.returncode, 3, result.describe())
        self.assertIn("ERROR: Linux is required", result.stderr.splitlines(), result.describe())
        self.assertNotIn("Traceback", result.stderr, result.describe())
        self.assert_nothing_ran(fixture, "present")


class UnitStatusTest(PytestEnvironmentTestCase):
    """Each unit ends with exactly one status derived from its exit, records and logs."""

    def test_each_unit_outcome_maps_to_its_status(self) -> None:
        if runner_refuses_host():
            self.skipTest("All-tests runner refuses execution (exit 3, Linux is required)")
        fixture = RunFixture(self)
        fixture.validator()
        fixture.counter("passes", 0)
        fixture.counter("fails", 1)
        fixture.counter("needs-pytest", 3, requires=["pytest"])
        fixture.counter("exits-three", 3)
        fixture.python("hollow", "print('no tests here')\n")
        fixture.commit()
        result = fixture.run(environment=fixture.environment(ORCHESTRAIL_TEST_PYTHON=str(self.pytest_python)))
        self.assertEqual(result.returncode, 1, result.describe())
        statuses = {unit["id"]: unit["status"] for unit in result.report()["units"]}
        self.assertEqual(statuses, {
            VALIDATOR_ID: "pass", "passes": "pass", "fails": "fail",
            "needs-pytest": "missing-dependency", "exits-three": "fail", "hollow": "empty",
        })
        self.assertEqual(result.output().results, [
            (VALIDATOR_ID, "pass", None), ("passes", "pass", None), ("fails", "fail", "1"),
            ("needs-pytest", "missing-dependency", "3"), ("exits-three", "fail", "3"), ("hollow", "empty", "0"),
        ])

    def test_a_unit_that_cannot_be_launched_is_an_error(self) -> None:
        if runner_refuses_host():
            self.skipTest("All-tests runner refuses execution (exit 3, Linux is required)")
        fixture = RunFixture(self)
        fixture.python_validator()
        fixture.counter("shell")
        fixture.commit()
        tools = fixture.base / "tools-without-bash"
        tools.mkdir()
        for name in ("git", "dirname"):
            found = shutil.which(name)
            self.assertIsNotNone(found, f"{name} is required by this fixture")
            (tools / name).symlink_to(str(found))
        python = tools / "python3"
        python.write_text(f"#!/bin/sh\nexec {shlex.quote(sys.executable)} \"$@\"\n", encoding="utf-8")
        python.chmod(0o755)
        result = fixture.run(environment=fixture.environment(PATH=str(tools)))
        self.assertEqual(result.returncode, 1, result.describe())
        report = result.report()
        shell = unit_report(self, report, "shell")
        self.assertEqual((shell["status"], shell["exit_code"]), ("error", None))
        self.assertEqual(unit_report(self, report, VALIDATOR_ID)["status"], "pass")
        self.assertIn(("shell", "error", "none"), result.output().results)

    def test_a_record_file_ending_mid_line_is_an_error_that_keeps_complete_records(self) -> None:
        if runner_refuses_host():
            self.skipTest("All-tests runner refuses execution (exit 3, Linux is required)")
        fixture = RunFixture(self)
        fixture.validator()
        source = fixture.python("partial", (
            "import atexit\nimport os\nimport pathlib\nimport unittest\n\n\n"
            "def cut_the_last_record():\n"
            "    run_directory = pathlib.Path(os.environ['PATH'].split(os.pathsep)[0]).parent\n"
            "    with open(run_directory / 'records' / 'partial.jsonl', 'a', encoding='utf-8') as handle:\n"
            "        handle.write('{\"id\": \"__main__.Partial.test_cut\", \"outc')\n\n\n"
            "atexit.register(cut_the_last_record)\n\n\n"
            "class Partial(unittest.TestCase):\n    def test_kept(self):\n        pass\n\n\n"
            "if __name__ == '__main__':\n    unittest.main()\n"
        ))
        fixture.commit()
        result = fixture.run()
        self.assertEqual(result.returncode, 1, result.describe())
        report = result.report()
        self.assertEqual(unit_report(self, report, "partial")["status"], "error")
        self.assertEqual([entry for entry in coverage_of(report) if entry[0] == "partial"],
                         [("partial", f"{source}::Partial.test_kept", "pass")])

    def test_a_log_that_cannot_be_written_is_an_error(self) -> None:
        if runner_refuses_host():
            self.skipTest("All-tests runner refuses execution (exit 3, Linux is required)")
        fixture = RunFixture(self)
        fixture.validator()
        fixture.shell("full", "printf 'output\\n'\n")
        fixture.counter("after")
        fixture.commit()
        target = f"{os.sep}logs{os.sep}full.out"
        real_open, real_os_open = builtins.open, os.open

        def refuse(path: Any) -> None:
            if isinstance(path, (str, bytes, os.PathLike)) and os.fsdecode(path).endswith(target):
                raise OSError(errno.ENOSPC, os.strerror(errno.ENOSPC), os.fsdecode(path))

        def full_open(file: Any, *arguments: Any, **keywords: Any) -> Any:
            refuse(file)
            return real_open(file, *arguments, **keywords)

        def full_os_open(path: Any, *arguments: Any, **keywords: Any) -> int:
            refuse(path)
            return real_os_open(path, *arguments, **keywords)

        report_dir = fixture.base / "report"
        result = fixture.run_in_process("--report-dir", str(report_dir), patches=(
            mock.patch("builtins.open", full_open), mock.patch("io.open", full_open),
            mock.patch("os.open", full_os_open),
        ))
        self.assertEqual(result.returncode, 1, result.describe())
        report = result.report()
        self.assertEqual(unit_report(self, report, "full")["status"], "error")
        self.assertEqual(unit_report(self, report, "after")["status"], "pass")
        self.assertEqual(fixture.counts("after"), {"after": 1})


class ReportTest(unittest.TestCase):
    """The report follows its schema, excerpts show failures and the run directory is kept or removed as specified."""

    def test_the_report_validates_and_its_path_is_the_summary_report_value(self) -> None:
        if runner_refuses_host():
            self.skipTest("All-tests runner refuses execution (exit 3, Linux is required)")
        fixture = RunFixture(self)
        fixture.validator()
        source = fixture.python("suite", MIXED_SUITE.replace("raise RuntimeError(\"an error\")", "pass")
                                .replace("self.fail(\"a failure\")", "pass"))
        fixture.counter("check")
        fixture.commit()
        (fixture.root / "notes.txt").write_text("untracked\n", encoding="utf-8")
        report_dir = fixture.base / "report"
        result = fixture.run("--report-dir", str(report_dir))
        self.assertEqual(result.returncode, 0, result.describe())
        self.assertEqual(os.path.realpath(result.report_path()), os.path.realpath(report_dir / "report.json"))
        report = result.report()
        self.assertEqual(report["selection"], "full")
        self.assertEqual(report["revision"]["head"], fixture.head())
        self.assertIn("notes.txt", report["revision"]["dirty_paths"])
        self.assertEqual([(unit["id"], unit["status"]) for unit in report["units"]],
                         [(VALIDATOR_ID, "pass"), ("suite", "pass"), ("check", "pass")])
        self.assertTrue(set(path.name for path in report_dir.iterdir()) <= RUN_LAYOUT,
                        sorted(path.name for path in report_dir.iterdir()))
        self.assertTrue((report_dir / "records" / "suite.jsonl").is_file())
        self.assertTrue((report_dir / RESULTS_NAME).is_file())
        for unit in report["units"]:
            for path in unit["logs"]:
                self.assertTrue(Path(path).is_file(), path)
        self.assertIn(f"{source}::Mixed.test_pass", [identity for _, identity, _ in coverage_of(report)])

    def test_a_failing_unit_shows_its_last_60_lines_and_keeps_the_run_directory(self) -> None:
        if runner_refuses_host():
            self.skipTest("All-tests runner refuses execution (exit 3, Linux is required)")
        fixture = RunFixture(self)
        fixture.validator()
        fixture.shell("noisy", "for number in $(seq 1 100); do printf '%s\\n' \"$number\"; done\nexit 1\n")
        fixture.counter("quiet")
        fixture.commit()
        result = fixture.run()
        self.assertEqual(result.returncode, 1, result.describe())
        output = result.output()
        self.assertEqual(output.excerpt_order, ["noisy"])
        self.assertEqual(output.excerpts["noisy"], [str(number) for number in range(41, 101)])
        self.assertTrue(result.report_path().parent.is_dir(), "the run directory remains")
        self.assertEqual(os.path.realpath(result.report_path().parent.parent), os.path.realpath(fixture.tmp))
        result.report()

    def test_a_passing_run_removes_its_temporary_run_directory_unless_kept(self) -> None:
        if runner_refuses_host():
            self.skipTest("All-tests runner refuses execution (exit 3, Linux is required)")
        fixture = RunFixture(self)
        fixture.validator()
        fixture.counter("only")
        fixture.commit()
        removed = fixture.run()
        self.assertEqual(removed.returncode, 0, removed.describe())
        self.assertEqual(os.path.realpath(removed.report_path().parent.parent), os.path.realpath(fixture.tmp))
        self.assertRegex(removed.report_path().parent.name, r"^orchestrail-tests\.")
        self.assertFalse(removed.report_path().parent.exists(), "a passing run removes its run directory")
        kept = fixture.run("--keep")
        self.assertEqual(kept.returncode, 0, kept.describe())
        self.assertTrue(kept.report_path().parent.is_dir(), "--keep keeps the run directory")
        kept.report()

    def test_an_empty_existing_report_directory_is_used(self) -> None:
        if runner_refuses_host():
            self.skipTest("All-tests runner refuses execution (exit 3, Linux is required)")
        fixture = RunFixture(self)
        fixture.validator()
        fixture.counter("only")
        fixture.commit()
        report_dir = fixture.base / "empty-report"
        report_dir.mkdir()
        result = fixture.run("--report-dir", str(report_dir))
        self.assertEqual(result.returncode, 0, result.describe())
        self.assertEqual(os.path.realpath(result.report_path()), os.path.realpath(report_dir / "report.json"))
        result.report()

    def test_an_unusable_report_directory_is_a_usage_error(self) -> None:
        fixture = RunFixture(self)
        fixture.validator()
        fixture.counter("only")
        fixture.commit()
        non_empty = fixture.base / "non-empty"
        non_empty.mkdir()
        (non_empty / "keep.txt").write_text("keep\n", encoding="utf-8")
        a_file = fixture.base / "a-file"
        a_file.write_text("file\n", encoding="utf-8")
        cases = {"non-empty directory": non_empty, "file": a_file}
        if os.geteuid() != 0:
            unwritable = fixture.base / "unwritable"
            unwritable.mkdir()
            unwritable.chmod(0o555)
            self.addCleanup(unwritable.chmod, 0o755)
            cases["unwritable directory"] = unwritable
        for name, path in cases.items():
            with self.subTest(case=name):
                result = fixture.run("--report-dir", str(path))
                # An empty directory passes parsing. Creation follows platform preflight.
                if name == "unwritable directory" and not sys.platform.startswith("linux"):
                    self.assertEqual(result.returncode, 3, result.describe())
                    self.assertEqual(result.stderr.splitlines(), ["ERROR: Linux is required"])
                    self.assertEqual(list(path.iterdir()), [])
                else:
                    self.assertEqual(result.returncode, 2, result.describe())
                    self.assertNotIn("unrecognized arguments", result.stderr)
                    self.assertTrue(any(str(path) in line for line in result.error_lines()), result.describe())
                self.assertEqual(fixture.counts(VALIDATOR_ID, "only"), {VALIDATOR_ID: 0, "only": 0})
        self.assertEqual(sorted(entry.name for entry in non_empty.iterdir()), ["keep.txt"])


def expected_exit_code(case: dict[str, Any]) -> int:
    """The exit code table and its precedence, written independently of the engine."""
    if case.get("usage_error"):
        return 2
    if case.get("precondition_failed"):
        return 3
    if case.get("lock_held"):
        return 5
    if case.get("interrupted_by") == signal.SIGINT:
        return 130
    if case.get("interrupted_by") == signal.SIGTERM:
        return 143
    if not case.get("units_passed", True):
        return 1
    if case.get("coverage_violation"):
        return 6
    if case.get("verdict") == "exceeded":
        return 4
    return 0


class ExitCodeTest(unittest.TestCase):
    """Every outcome of a test run maps to one exit code with a fixed precedence."""

    def test_the_exit_code_follows_every_outcome_and_its_precedence(self) -> None:
        engine = load_engine(self)
        exit_code: Callable[..., int] | None = getattr(engine, "exit_code", None)
        if exit_code is None:
            self.fail(f"{ENGINE_REL} does not provide exit_code(**outcome)")
        cases: list[dict[str, Any]] = [{"usage_error": True}, {"precondition_failed": True}, {"lock_held": True}]
        for interrupted_by, units_passed, coverage_violation, verdict in itertools.product(
                (None, signal.SIGINT, signal.SIGTERM), (True, False), (False, True), VERDICTS):
            cases.append({"interrupted_by": interrupted_by, "units_passed": units_passed,
                          "coverage_violation": coverage_violation, "verdict": verdict})
        for case in cases:
            with self.subTest(**{key: str(value) for key, value in case.items()}):
                self.assertEqual(exit_code(**case), expected_exit_code(case))

    def test_a_run_exits_0_when_every_unit_passes_and_1_otherwise(self) -> None:
        if runner_refuses_host():
            self.skipTest("All-tests runner refuses execution (exit 3, Linux is required)")
        for failing, expected in ((False, 0), (True, 1)):
            with self.subTest(failing=failing):
                fixture = RunFixture(self)
                fixture.validator()
                fixture.counter("first")
                fixture.counter("second", 1 if failing else 0)
                fixture.commit()
                result = fixture.run("--report-dir", str(fixture.base / "report"))
                self.assertEqual(result.returncode, expected, result.describe())
                self.assertEqual(result.report()["exit_code"], expected)


class LockTest(unittest.TestCase):
    """One test run per checkout holds the lock; other worktrees and read-only commands run."""

    def test_a_second_run_of_the_same_checkout_exits_5_naming_the_holder(self) -> None:
        if runner_refuses_host():
            self.skipTest("All-tests runner refuses execution (exit 3, Linux is required)")
        fixture = RunFixture(self)
        fixture.validator()
        held, release = fixture.markers / "held", fixture.markers / "release"
        fixture.shell("holder", (
            f"printf '%s\\n' \"$PWD\" >> '{fixture.markers}/holder.count'\n"
            "if [ -e hold ]; then\n"
            f"    : > '{held}'\n"
            f"    while [ ! -e '{release}' ]; do sleep 0.05; done\n"
            "fi\n"
        ))
        fixture.commit()
        (fixture.root / "hold").write_text("", encoding="utf-8")
        first = subprocess.Popen(
            [BASH, LAUNCHER_REL], cwd=fixture.root, env=fixture.environment(), stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, encoding="utf-8", errors="replace",
        )

        def stop_first() -> None:
            release.touch()
            try:
                first.communicate(timeout=WATCHDOG_SECONDS)
            except subprocess.TimeoutExpired:
                first.kill()
                first.communicate()

        self.addCleanup(stop_first)
        wait_for(self, held, first)
        git_dir = subprocess.run(
            [GIT, "rev-parse", "--absolute-git-dir"], cwd=fixture.root, env=git_environment(), check=True,
            capture_output=True, text=True, timeout=WATCHDOG_SECONDS,
        ).stdout.strip()
        self.assertTrue((Path(git_dir) / LOCK_NAME).exists(), "the lock file lives in the git directory")

        second = fixture.run()
        self.assertEqual(second.returncode, 5, second.describe())
        self.assertRegex(second.stderr, rf"\b{first.pid}\b")
        listed = fixture.run("--list")
        self.assertEqual(listed.returncode, 0, listed.describe())

        worktree = fixture.base / "second-worktree"
        fixture.fixture.git("worktree", "add", "-q", "--detach", str(worktree))
        other = fixture.run(cwd=worktree)
        self.assertEqual(other.returncode, 0, other.describe())

        release.touch()
        stdout, stderr = first.communicate(timeout=WATCHDOG_SECONDS)
        self.assertEqual(first.returncode, 0, f"stdout:\n{stdout}\nstderr:\n{stderr}")
        self.assertEqual([os.path.realpath(line) for line in fixture.lines("holder.count")],
                         [os.path.realpath(fixture.root), os.path.realpath(worktree)])
        self.assertEqual(len(fixture.lines(f"{VALIDATOR_ID}.count")), 2)


class CoverageRecordTest(unittest.TestCase):
    """Coverage records come from bootstrap records, results records and check units."""

    def test_coverage_holds_unittest_check_and_validator_records(self) -> None:
        if runner_refuses_host():
            self.skipTest("All-tests runner refuses execution (exit 3, Linux is required)")
        fixture = RunFixture(self)
        fixture.validator(validator_program(
            fixture.markers,
            records=r"PASS\tfirst check\0PASS\tgroup one\0SKIP\tlast check\0",
            stdout="[PASS] first check\n  time_ms=4\n[PASS] group one\n  time_ms=120\n"
                   "[SKIP] last check: not applicable\n  time_ms=1",
            index=r"01\tgroup one\n",
            groups={"01.log": "Ran 7 tests in 0.010s\n\nOK (skipped=2)\n"},
        ))
        source = fixture.python("mixed", MIXED_SUITE)
        fixture.counter("plain")
        fixture.commit()
        result = fixture.run()
        self.assertEqual(result.returncode, 1, result.describe())
        report = result.report()
        self.assertEqual(coverage_of(report), [
            (VALIDATOR_ID, "first check#1", "pass"),
            (VALIDATOR_ID, "group one#1", "pass"),
            (VALIDATOR_ID, "last check#1", "skip"),
            ("mixed", f"{source}::Mixed.test_error", "error"),
            ("mixed", f"{source}::Mixed.test_fail", "fail"),
            ("mixed", f"{source}::Mixed.test_pass", "pass"),
            ("mixed", f"{source}::Mixed.test_skip", "skip"),
            ("plain", "plain", "pass"),
        ])
        self.assertEqual(report["validator_groups"], [
            {"ordinal": 1, "name": "group one", "time_ms": 120, "inner_ran": 7, "inner_skipped": 2},
        ])
        mixed = unit_report(self, report, "mixed")
        self.assertEqual(mixed["status"], "fail")
        self.assertEqual(mixed["counts"], {"ran": 4, "skipped": 1, "failures": 1, "errors": 1})

    def test_validator_identities_number_repeated_descriptions_and_keep_colons(self) -> None:
        if runner_refuses_host():
            self.skipTest("All-tests runner refuses execution (exit 3, Linux is required)")
        fixture = RunFixture(self)
        fixture.validator(validator_program(
            fixture.markers,
            records=r"FAIL\talpha: beta\0PASS\tsame\0FAIL\tsame\0PASS\tother\0SKIP\tsame\0",
            stdout="[FAIL] alpha: beta: gamma\n[PASS] same\n[FAIL] same: reason\n[PASS] other\n[SKIP] same: skipped",
            status=1,
        ))
        fixture.commit()
        result = fixture.run()
        self.assertEqual(result.returncode, 1, result.describe())
        self.assertEqual(coverage_of(result.report()), [
            (VALIDATOR_ID, "alpha: beta#1", "fail"),
            (VALIDATOR_ID, "same#1", "pass"),
            (VALIDATOR_ID, "same#2", "fail"),
            (VALIDATOR_ID, "other#1", "pass"),
            (VALIDATOR_ID, "same#3", "skip"),
        ])

    def test_a_truncated_results_file_is_an_error_that_keeps_complete_records(self) -> None:
        if runner_refuses_host():
            self.skipTest("All-tests runner refuses execution (exit 3, Linux is required)")
        fixture = RunFixture(self)
        fixture.validator(validator_program(fixture.markers, records=r"PASS\tkept\0FAIL\tcut"))
        fixture.commit()
        result = fixture.run()
        self.assertEqual(result.returncode, 1, result.describe())
        report = result.report()
        self.assertEqual(unit_report(self, report, VALIDATOR_ID)["status"], "error")
        self.assertEqual(coverage_of(report), [(VALIDATOR_ID, "kept#1", "pass")])

    def test_a_validator_that_exits_zero_without_its_results_file_is_an_error(self) -> None:
        if runner_refuses_host():
            self.skipTest("All-tests runner refuses execution (exit 3, Linux is required)")
        fixture = RunFixture(self)
        fixture.validator("#!/bin/bash\nprintf '%s\\n' '[PASS] stub result'\n")
        fixture.commit()
        result = fixture.run()
        self.assertEqual(result.returncode, 1, result.describe())
        report = result.report()
        self.assertEqual(unit_report(self, report, VALIDATOR_ID)["status"], "error")
        self.assertEqual(coverage_of(report), [])

    def test_validator_groups_take_names_from_the_index_and_times_from_the_validator_log(self) -> None:
        if runner_refuses_host():
            self.skipTest("All-tests runner refuses execution (exit 3, Linux is required)")
        fixture = RunFixture(self)
        fixture.validator(validator_program(
            fixture.markers,
            records=r"PASS\tgroup one\0FAIL\tgroup two\0PASS\tgroup three\0",
            stdout="[PASS] group one\n  time_ms=15\n[FAIL] group two: broken\n  time_ms=30\n[PASS] group three",
            index=r"01\tgroup one\n02\tgroup two\n03\tgroup three\n",
            groups={
                "01.log": "Ran 1 test in 0.001s\n\nOK\nRan 2 tests in 0.002s\n\nFAILED (failures=1, skipped=1)\n",
                "02.log": "no unittest summary here\n",
                "03.log": "Ran 4 tests in 0.100s\n\nOK (skipped=3)\n",
            },
        ))
        fixture.commit()
        result = fixture.run("--keep")
        self.assertEqual(result.returncode, 0, result.describe())
        self.assertEqual(result.report()["validator_groups"], [
            {"ordinal": 1, "name": "group one", "time_ms": 15, "inner_ran": 3, "inner_skipped": 1},
            {"ordinal": 2, "name": "group two", "time_ms": 30, "inner_ran": None, "inner_skipped": None},
            {"ordinal": 3, "name": "group three", "time_ms": None, "inner_ran": 4, "inner_skipped": 3},
        ])


# Process ownership. Units start helper programs that live in the fixture directory, so
# every process a fixture starts carries that directory in its command line, environment
# or working directory. Each helper writes its process id into a handshake file once it
# runs; units wait for those files instead of for time.

# Sleeps for the given seconds; `ignore-term` ignores SIGTERM, `log-signals` records
# SIGTERM, SIGINT and SIGHUP in `<handshake>.signals` and keeps running.
SLEEPER_PROGRAM = '''import os
import signal
import sys
import time
from pathlib import Path

ready = Path(sys.argv[1])
seconds = float(sys.argv[2])
mode = sys.argv[3] if len(sys.argv) > 3 else ""
if mode == "ignore-term":
    signal.signal(signal.SIGTERM, signal.SIG_IGN)
elif mode == "log-signals":
    log = Path(str(ready) + ".signals")

    def record(number, frame):
        with open(log, "a", encoding="utf-8") as handle:
            handle.write(signal.Signals(number).name + "\\n")

    for number in (signal.SIGTERM, signal.SIGINT, signal.SIGHUP):
        signal.signal(number, record)
partial = Path(str(ready) + ".partial")
partial.write_text(str(os.getpid()), encoding="utf-8")
os.replace(partial, ready)
deadline = time.monotonic() + seconds
while time.monotonic() < deadline:
    time.sleep(min(0.2, max(0.0, deadline - time.monotonic())))
'''

# Holds 100 MiB of written memory until the stop file appears.
HOG_PROGRAM = '''import os
import sys
import time
from pathlib import Path

ready, stop = Path(sys.argv[1]), Path(sys.argv[2])
data = b"\\x01" * (100 * 1024 * 1024)
partial = Path(str(ready) + ".partial")
partial.write_text(str(os.getpid()), encoding="utf-8")
os.replace(partial, ready)
deadline = time.monotonic() + 120
while not stop.exists() and time.monotonic() < deadline:
    time.sleep(0.05)
print(len(data))
'''

# Records every catchable signal it receives and writes `survived` when told to stop.
SENTINEL_PROGRAM = '''import signal
import sys
import time
from pathlib import Path

files = Path(sys.argv[1])
log = files / "sentinel.log"


def record(number, frame):
    with open(log, "a", encoding="utf-8") as handle:
        handle.write(signal.Signals(number).name + "\\n")


for number in (signal.SIGTERM, signal.SIGINT, signal.SIGHUP, signal.SIGQUIT, signal.SIGUSR1,
               signal.SIGUSR2, signal.SIGALRM):
    signal.signal(number, record)
(files / "sentinel.ready").touch()
deadline = time.monotonic() + 600
while not (files / "sentinel.stop").exists() and time.monotonic() < deadline:
    time.sleep(0.02)
with open(log, "a", encoding="utf-8") as handle:
    handle.write("survived\\n")
'''

# Starts the sentinel in its own process group, then the given command in the same group,
# and saves the command's exit code and output.
CALLER_PROGRAM = '''import subprocess
import sys
import time
from pathlib import Path

sentinel_program, files = sys.argv[1], Path(sys.argv[2])
command = sys.argv[3:]
sentinel = subprocess.Popen([sys.executable, "-I", sentinel_program, str(files)], stdin=subprocess.DEVNULL)
deadline = time.monotonic() + 60
while not (files / "sentinel.ready").exists():
    if sentinel.poll() is not None or time.monotonic() > deadline:
        sys.exit("the sentinel did not start")
    time.sleep(0.02)
with open(files / "out", "wb") as out, open(files / "err", "wb") as err:
    code = subprocess.run(command, stdin=subprocess.DEVNULL, stdout=out, stderr=err).returncode
(files / "exit").write_text(str(code), encoding="utf-8")
(files / "sentinel.stop").touch()
sentinel.wait()
'''

SHELL_HELPERS = r'''wait_file() {
    local tries=0
    while [ ! -e "$1" ]; do
        tries=$((tries + 1))
        [ "$tries" -le 3000 ] || exit 97
        sleep 0.02
    done
}
state() {
    local line rest
    if { read -r line < "/proc/$1/stat"; } 2>/dev/null; then
        rest=${line##*") "}
        printf '%s\n' "${rest%% *}"
    else
        printf 'absent\n'
    fi
}
'''

# Writes the isolation-related variables a unit sees, whether its directories exist and
# the size of its git global file into the file named by @OUT@.
ENVIRONMENT_DUMP = r'''{
    for name in TMPDIR TMP TEMP HOME XDG_CONFIG_HOME XDG_CACHE_HOME XDG_DATA_HOME XDG_STATE_HOME \
                GIT_CONFIG_GLOBAL GIT_CONFIG_NOSYSTEM ORCHESTRAIL_HYGIENE_DENYLIST ORCHESTRAIL_TEST_UNIT; do
        printf '%s=%s\n' "$name" "${!name-<unset>}"
    done
    printf 'PWD=%s\n' "$PWD"
    for name in TMPDIR HOME XDG_CONFIG_HOME XDG_CACHE_HOME XDG_DATA_HOME XDG_STATE_HOME; do
        if [ -n "${!name-}" ] && [ -d "${!name}" ]; then printf '%s.dir=yes\n' "$name"; fi
    done
    if [ -n "${GIT_CONFIG_GLOBAL-}" ] && [ -f "$GIT_CONFIG_GLOBAL" ]; then
        printf 'GIT_CONFIG_GLOBAL.size=%s\n' "$(wc -c < "$GIT_CONFIG_GLOBAL")"
    fi
    if [ -n "${TMPDIR-}" ] && : > "$TMPDIR/probe"; then printf 'TMPDIR.writable=yes\n'; fi
} > @OUT@
'''

SESSION_DUMP = r'''read -r line < "/proc/$$/stat"
rest=${line##*") "}
set -- $rest
printf 'pid=%s\npgrp=%s\nsession=%s\nmarker=%s\n' "$$" "$3" "$4" "${ORCHESTRAIL_TEST_UNIT-<unset>}" > @OUT@
'''

PASSING_SUITE = '''import unittest


class Passing(unittest.TestCase):
    def test_pass(self):
        self.assertTrue(True)


if __name__ == "__main__":
    unittest.main()
'''

STOPPED_STATES = ("absent", "Z")
OTHER_RUN_ID = "00000000-0000-4000-8000-000000000000"
PRIVATE_DIRECTORIES = ("HOME", "XDG_CONFIG_HOME", "XDG_CACHE_HOME", "XDG_DATA_HOME", "XDG_STATE_HOME")
ISOLATION_VARIABLES = (*PRIVATE_DIRECTORIES, "GIT_CONFIG_GLOBAL", "GIT_CONFIG_NOSYSTEM",
                       "ORCHESTRAIL_HYGIENE_DENYLIST")
HYGIENE_FILE = ("orchestrail", "hygiene-patterns.txt")
INTERRUPT_SECONDS = 5.0


def process_state(pid: int) -> str:
    """Return the state letter of a process, or `absent` when it no longer exists."""
    if not Path("/proc/self/stat").exists():
        result = subprocess.run(["ps", "-p", str(pid), "-o", "stat="], capture_output=True, text=True)
        if result.returncode == 1 and not result.stderr:
            return "absent"
        result.check_returncode()
        return result.stdout.strip()[0]
    try:
        text = Path(f"/proc/{pid}/stat").read_text(encoding="utf-8", errors="replace")
    except OSError:
        return "absent"
    fields = text.rpartition(")")[2].split()
    return fields[0] if fields else "absent"


def fixture_processes_without_proc(base: Path) -> list[tuple[int, str]]:
    """Find references in cwd, arguments and environment, never printing environment data."""
    marker = os.fsencode(base.resolve()) + b"/"
    directories = subprocess.check_output(
        ["/usr/sbin/lsof", "-nP", "-a", "-u", str(os.getuid()), "-d", "cwd", "-F0pn"],
        timeout=30,
    )
    in_directory = set()
    pid = None
    for field in directories.split(b"\0"):
        field = field.lstrip(b"\n")
        if field.startswith(b"p"):
            pid = int(field[1:])
        elif field.startswith(b"n") and (field[1:] + b"/").startswith(marker):
            in_directory.add(pid)
    listing = subprocess.check_output(
        ["ps", "-ww", "-E", "-U", str(os.getuid()), "-o", "pid=,stat=,command="], timeout=30,
    )
    found = []
    for line in listing.splitlines():
        fields = line.split(maxsplit=2)
        if len(fields) != 3 or not fields[0].isdigit():
            continue
        pid = int(fields[0])
        if pid != os.getpid() and not fields[1].startswith(b"Z") and (
                pid in in_directory or marker in fields[2]):
            found.append((pid, "fixture process"))
    return found


def fixture_processes(base: Path) -> list[tuple[int, str]]:
    """Return the live processes of this user that refer to the fixture directory."""
    if not Path("/proc/self/stat").exists():
        return fixture_processes_without_proc(base)
    marker = os.fsencode(str(base) + os.sep)
    found: list[tuple[int, str]] = []
    for entry in os.listdir("/proc"):
        if not entry.isdigit() or int(entry) == os.getpid():
            continue
        pid = int(entry)
        try:
            if os.stat(f"/proc/{pid}").st_uid != os.getuid() or process_state(pid) in STOPPED_STATES:
                continue
            command = Path(f"/proc/{pid}/cmdline").read_bytes()
            environment = Path(f"/proc/{pid}/environ").read_bytes()
        except OSError:
            continue
        try:
            directory = os.fsencode(os.readlink(f"/proc/{pid}/cwd")) + os.fsencode(os.sep)
        except OSError:
            directory = b""
        if marker in command or marker in environment or directory.startswith(marker):
            found.append((pid, command.replace(b"\0", b" ").decode("utf-8", "replace").strip()))
    return found


def stop_leftover_processes(test: unittest.TestCase, base: Path) -> None:
    """Teardown guard: kill every process the fixture left running and fail the test."""
    leftovers = fixture_processes(base)
    for pid, _ in leftovers:
        with contextlib.suppress(OSError):
            os.kill(pid, signal.SIGKILL)
    if leftovers:
        test.fail("the fixture left processes running: "
                  + "; ".join(f"{pid} {command}" for pid, command in leftovers))


def await_stopped(test: unittest.TestCase, pids: dict[str, int], deadline: float, context: str) -> None:
    """Wait until every named process has ended, failing once the deadline passes."""
    while True:
        states = {name: process_state(pid) for name, pid in pids.items()}
        if all(state in STOPPED_STATES for state in states.values()):
            return
        if time.monotonic() > deadline:
            test.fail(f"processes still running: {states}\n{context}")
        time.sleep(0.02)


def wait_for_handshake(test: unittest.TestCase, path: Path, process: subprocess.Popen[Any]) -> None:
    """Wait for a helper's handshake file, failing when it ends first or the watchdog expires."""
    deadline = time.monotonic() + WATCHDOG_SECONDS
    while not path.exists():
        if process.poll() is not None:
            test.fail(f"the process ended with {process.returncode} before {path.name} appeared")
        if time.monotonic() > deadline:
            test.fail(f"watchdog: {path.name} did not appear")
        time.sleep(0.02)


def read_assignments(path: Path) -> dict[str, str]:
    """Read `NAME=value` lines written by a unit."""
    values: dict[str, str] = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        name, _, value = line.partition("=")
        values[name] = value
    return values


def git_dir_of(root: Path) -> Path:
    return Path(subprocess.run(
        [GIT, "rev-parse", "--absolute-git-dir"], cwd=root, env=git_environment(), check=True,
        capture_output=True, text=True, timeout=WATCHDOG_SECONDS,
    ).stdout.strip())


def is_inside(path: str, directory: Path) -> bool:
    return os.path.realpath(path).startswith(os.path.realpath(directory) + os.sep)


def caller_environment(fixture: RunFixture, home: Path, **extra: str) -> dict[str, str]:
    """Return a caller environment with the given home and no isolation variables.

    A `python3` script that runs this suite's interpreter comes first on PATH, so that the
    launcher finds Python whatever the home directory holds.
    """
    bin_dir = fixture.base / "caller-bin"
    if not bin_dir.exists():
        bin_dir.mkdir()
        wrapper = bin_dir / "python3"
        wrapper.write_text(f"#!/bin/sh\nexec {shlex.quote(sys.executable)} \"$@\"\n", encoding="utf-8")
        wrapper.chmod(0o755)
    environment = {name: value for name, value in fixture.environment().items()
                   if name not in ISOLATION_VARIABLES}
    environment["PATH"] = f"{bin_dir}{os.pathsep}{environment.get('PATH', '')}"
    environment["HOME"] = str(home)
    environment.update(extra)
    return environment


def patterns_file(directory: Path) -> Path:
    path = directory.joinpath(*HYGIENE_FILE)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("private-pattern\n", encoding="utf-8")
    return path


class IsolationTest(unittest.TestCase):
    """Each unit gets private temporary directories and, when declared, a private home."""

    def test_each_unit_gets_its_own_temporary_directory_removed_at_its_end(self) -> None:
        if runner_refuses_host():
            self.skipTest("All-tests runner refuses execution (exit 3, Linux is required)")
        fixture = RunFixture(self)
        fixture.validator()
        unit_ids = ("one", "two")
        for unit_id in unit_ids:
            fixture.shell(unit_id, fixture.script(ENVIRONMENT_DUMP.replace(
                "@OUT@", shlex.quote(str(fixture.markers / f"{unit_id}.env")))))
        fixture.commit()
        report_dir = fixture.base / "report"
        result = fixture.run("--report-dir", str(report_dir))
        self.assertEqual(result.returncode, 0, result.describe())
        seen: list[str] = []
        for unit_id in unit_ids:
            with self.subTest(unit=unit_id):
                values = read_assignments(fixture.markers / f"{unit_id}.env")
                temporary = values["TMPDIR"]
                self.assertEqual(os.path.realpath(temporary), os.path.realpath(report_dir / "tmp" / unit_id),
                                 values)
                self.assertEqual((values["TMP"], values["TEMP"]), (temporary, temporary))
                self.assertEqual(values.get("TMPDIR.dir"), "yes", "the directory exists while the unit runs")
                self.assertEqual(values.get("TMPDIR.writable"), "yes")
                self.assertEqual(os.path.realpath(values["PWD"]), os.path.realpath(fixture.root))
                self.assertFalse(os.path.lexists(temporary), "the directory is removed when the unit ends")
                seen.append(os.path.realpath(temporary))
        self.assertEqual(len(set(seen)), len(unit_ids), "each unit has its own directory")

    def test_a_private_home_unit_gets_private_directories_and_the_callers_hygiene_path(self) -> None:
        if runner_refuses_host():
            self.skipTest("All-tests runner refuses execution (exit 3, Linux is required)")
        fixture = RunFixture(self)
        fixture.validator()
        for unit_id, home_mode in (("private", "private"), ("inherit", "inherit")):
            fixture.shell(unit_id, fixture.script(ENVIRONMENT_DUMP.replace(
                "@OUT@", shlex.quote(str(fixture.markers / f"{unit_id}.env")))),
                isolation={"home": home_mode})
        fixture.commit()
        home = fixture.base / "caller-home"
        pattern = patterns_file(home / ".config")
        report_dir = fixture.base / "report"
        result = fixture.run("--report-dir", str(report_dir), environment=caller_environment(fixture, home))
        self.assertEqual(result.returncode, 0, result.describe())

        private = read_assignments(fixture.markers / "private.env")
        for name in PRIVATE_DIRECTORIES:
            with self.subTest(variable=name):
                self.assertNotEqual(private[name], "<unset>", private)
                self.assertTrue(is_inside(private[name], report_dir), f"{name}={private[name]} is in the run directory")
                self.assertEqual(private.get(f"{name}.dir"), "yes", f"{name} exists while the unit runs")
        self.assertNotEqual(os.path.realpath(private["HOME"]), os.path.realpath(home))
        self.assertEqual(len({os.path.realpath(private[name]) for name in PRIVATE_DIRECTORIES}),
                         len(PRIVATE_DIRECTORIES), "each private directory is distinct")
        self.assertEqual(private["GIT_CONFIG_NOSYSTEM"], "1")
        self.assertTrue(is_inside(private["GIT_CONFIG_GLOBAL"], report_dir), private)
        self.assertEqual(int(private.get("GIT_CONFIG_GLOBAL.size", "-1").strip()), 0,
                         "the git global file exists and is empty")
        self.assertEqual(os.path.realpath(private["ORCHESTRAIL_HYGIENE_DENYLIST"]), os.path.realpath(pattern))

        inherit = read_assignments(fixture.markers / "inherit.env")
        self.assertEqual(inherit["HOME"], str(home))
        for name in ISOLATION_VARIABLES[1:]:
            self.assertEqual(inherit[name], "<unset>", f"{name} of the caller is passed unchanged")

    def test_the_hygiene_pattern_path_is_resolved_from_the_caller(self) -> None:
        if runner_refuses_host():
            self.skipTest("All-tests runner refuses execution (exit 3, Linux is required)")
        fixture = RunFixture(self)
        fixture.validator()
        fixture.shell("private", fixture.script(ENVIRONMENT_DUMP.replace(
            "@OUT@", shlex.quote(str(fixture.markers / "private.env")))), isolation={"home": "private"})
        fixture.commit()
        home = fixture.base / "caller-home"
        home.mkdir()
        bare_home = fixture.base / "bare-home"
        bare_home.mkdir()
        home_pattern = patterns_file(home / ".config")
        xdg = fixture.base / "caller-config"
        xdg_pattern = patterns_file(xdg)
        explicit = fixture.base / "explicit-patterns.txt"
        explicit.write_text("explicit-pattern\n", encoding="utf-8")
        cases = {
            "variable": (home, {"ORCHESTRAIL_HYGIENE_DENYLIST": str(explicit), "XDG_CONFIG_HOME": str(xdg)},
                         str(explicit)),
            "config home": (home, {"XDG_CONFIG_HOME": str(xdg)}, str(xdg_pattern)),
            "home": (home, {}, str(home_pattern)),
            "no pattern file": (bare_home, {}, None),
            "variable naming a missing file": (
                home, {"ORCHESTRAIL_HYGIENE_DENYLIST": str(fixture.base / "missing.txt")}, None),
        }
        for index, (name, (caller_home, extra, expected)) in enumerate(cases.items()):
            with self.subTest(case=name):
                report_dir = fixture.base / f"report-{index}"
                result = fixture.run("--report-dir", str(report_dir),
                                     environment=caller_environment(fixture, caller_home, **extra))
                self.assertEqual(result.returncode, 0, result.describe())
                values = read_assignments(fixture.markers / "private.env")
                self.assertTrue(is_inside(values["HOME"], report_dir), f"the unit's home is private: {values}")
                seen = values["ORCHESTRAIL_HYGIENE_DENYLIST"]
                if expected is None:
                    self.assertEqual(seen, "<unset>")
                else:
                    self.assertNotEqual(seen, "<unset>")
                    self.assertEqual(os.path.realpath(seen), os.path.realpath(expected))


class ProcessOwnershipTest(unittest.TestCase):
    """Units run in their own sessions; leaked processes are stopped, counted and reported."""

    def run_in_caller_group(self, fixture: RunFixture, *arguments: str) -> tuple[RunResult, list[str]]:
        """Run the launcher from a caller whose process group also holds a signal sentinel."""
        caller = fixture.program("caller.py", CALLER_PROGRAM)
        sentinel = fixture.program("sentinel.py", SENTINEL_PROGRAM)
        files = fixture.base / "caller"
        files.mkdir()
        process = subprocess.Popen(
            [sys.executable, "-I", str(caller), str(sentinel), str(files), BASH, LAUNCHER_REL, *arguments],
            cwd=fixture.root, env=fixture.environment(), stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, start_new_session=True,
        )

        def stop_caller() -> None:
            if process.poll() is None:
                with contextlib.suppress(OSError):
                    os.killpg(process.pid, signal.SIGKILL)
            process.communicate()

        self.addCleanup(stop_caller)
        try:
            _, caller_errors = process.communicate(timeout=WATCHDOG_SECONDS)
        except subprocess.TimeoutExpired:
            self.fail("watchdog: the caller did not finish")
        log = files / "sentinel.log"
        sentinel_lines = log.read_text(encoding="utf-8").splitlines() if log.exists() else []
        if not (files / "exit").exists():
            self.fail(f"the caller ended with {process.returncode} before the run ended; "
                      f"sentinel {sentinel_lines}\n{caller_errors.decode('utf-8', 'replace')}")
        read = lambda name: (files / name).read_text(encoding="utf-8", errors="replace")
        return RunResult(self, int(read("exit")), read("out"), read("err")), sentinel_lines

    def test_each_unit_runs_as_a_session_leader_with_its_marker(self) -> None:
        if runner_refuses_host():
            self.skipTest("All-tests runner refuses execution (exit 3, Linux is required)")
        fixture = RunFixture(self)
        fixture.validator()
        unit_ids = ("leader", "second")
        for unit_id in unit_ids:
            fixture.shell(unit_id, SESSION_DUMP.replace(
                "@OUT@", shlex.quote(str(fixture.markers / f"{unit_id}.session"))))
        fixture.commit()
        result = fixture.run("--report-dir", str(fixture.base / "report"))
        self.assertEqual(result.returncode, 0, result.describe())
        report = result.report()
        for unit_id in unit_ids:
            with self.subTest(unit=unit_id):
                values = read_assignments(fixture.markers / f"{unit_id}.session")
                self.assertEqual(values["pgrp"], values["pid"], f"the unit leads its process group: {values}")
                self.assertEqual(values["session"], values["pid"], f"the unit leads its session: {values}")
                self.assertEqual(values["marker"], f"{report['run_id']}/{unit_id}")
        self.assertEqual(report["leaked_processes"], 0)
        self.assertFalse([line for line in result.stderr.splitlines() if "leaked processes" in line],
                         result.describe())

    def test_leaked_processes_are_stopped_counted_and_reported(self) -> None:
        if runner_refuses_host():
            self.skipTest("All-tests runner refuses execution (exit 3, Linux is required)")
        fixture = RunFixture(self)
        fixture.validator()
        fixture.shell("alpha", fixture.script(
            "setsid @PY@ -I @SLEEPER@ @MARK@/alpha.ready 60 &\n"
            "wait_file @MARK@/alpha.ready\n"
        ))
        fixture.shell("beta", fixture.script(
            "printf 'alpha=%s\\n' \"$(state \"$(cat @MARK@/alpha.ready)\")\" > @MARK@/beta.observed\n"
            "setsid env -i @PY@ -I @SLEEPER@ @MARK@/beta.ready 60 &\n"
            "wait_file @MARK@/beta.ready\n"
        ))
        fixture.shell("gamma", fixture.script(
            "printf 'alpha=%s\\n' \"$(state \"$(cat @MARK@/alpha.ready)\")\" > @MARK@/gamma.observed\n"
            "printf 'beta=%s\\n' \"$(state \"$(cat @MARK@/beta.ready)\")\" >> @MARK@/gamma.observed\n"
        ))
        fixture.commit()
        result, sentinel = self.run_in_caller_group(fixture, "--report-dir", str(fixture.base / "report"))
        self.assertEqual(result.returncode, 0, result.describe())
        report = result.report()
        self.assertEqual({unit["id"]: unit["status"] for unit in report["units"]},
                         {VALIDATOR_ID: "pass", "alpha": "pass", "beta": "pass", "gamma": "pass"})
        before_beta = read_assignments(fixture.markers / "beta.observed")
        self.assertIn(before_beta["alpha"], STOPPED_STATES, "the marked child is stopped when its unit ends")
        during_gamma = read_assignments(fixture.markers / "gamma.observed")
        self.assertIn(during_gamma["alpha"], STOPPED_STATES)
        self.assertNotIn(during_gamma["beta"], STOPPED_STATES, "the unmarked child survives until the last unit ends")
        await_stopped(self, {"beta child": fixture.pid("beta.ready")}, time.monotonic() + WATCHDOG_SECONDS,
                      result.describe())
        self.assertEqual(report["leaked_processes"], 2)
        self.assertIn("WARNING: 2 leaked processes stopped", result.stderr.splitlines(), result.describe())
        self.assertEqual(sentinel, ["survived"], "the caller's process group receives no signal")

    def test_a_leaked_child_that_ignores_term_is_killed_before_the_next_unit(self) -> None:
        if runner_refuses_host():
            self.skipTest("All-tests runner refuses execution (exit 3, Linux is required)")
        fixture = RunFixture(self)
        fixture.validator()
        fixture.shell("leaky", fixture.script(
            "@PY@ -I @SLEEPER@ @MARK@/leaky.ready 60 ignore-term &\n"
            "wait_file @MARK@/leaky.ready\n"
        ))
        fixture.shell("observer", fixture.script(
            "printf 'leaky=%s\\n' \"$(state \"$(cat @MARK@/leaky.ready)\")\" > @MARK@/observer.observed\n"
        ))
        fixture.commit()
        result = fixture.run("--report-dir", str(fixture.base / "report"))
        self.assertEqual(result.returncode, 0, result.describe())
        self.assertIn(read_assignments(fixture.markers / "observer.observed")["leaky"], STOPPED_STATES)
        self.assertEqual(result.report()["leaked_processes"], 1)
        self.assertIn("WARNING: 1 leaked processes stopped", result.stderr.splitlines(), result.describe())

    def test_a_descendant_that_exits_before_the_scan_is_not_counted(self) -> None:
        if runner_refuses_host():
            self.skipTest("All-tests runner refuses execution (exit 3, Linux is required)")
        fixture = RunFixture(self)
        fixture.validator()
        fixture.shell("tidy", fixture.script(
            "@PY@ -I -c pass &\n"
            "child=$!\n"
            "tries=0\n"
            "while [ \"$(state \"$child\")\" != absent ] && [ \"$(state \"$child\")\" != Z ]; do\n"
            "    tries=$((tries + 1)); [ \"$tries\" -le 3000 ] || exit 97; sleep 0.02\n"
            "done\n"
        ))
        fixture.shell("leaky", fixture.script(
            "@PY@ -I @SLEEPER@ @MARK@/leaky.ready 60 &\n"
            "wait_file @MARK@/leaky.ready\n"
        ))
        fixture.commit()
        result = fixture.run("--report-dir", str(fixture.base / "report"))
        self.assertEqual(result.returncode, 0, result.describe())
        self.assertEqual(result.report()["leaked_processes"], 1, "only the live leaked process counts")
        self.assertIn("WARNING: 1 leaked processes stopped", result.stderr.splitlines(), result.describe())

    def test_a_foreign_process_with_another_runs_marker_is_never_signalled(self) -> None:
        if runner_refuses_host():
            self.skipTest("All-tests runner refuses execution (exit 3, Linux is required)")
        fixture = RunFixture(self)
        fixture.validator()
        fixture.shell("leaky", fixture.script(
            "@PY@ -I @SLEEPER@ @MARK@/leaky.ready 60 &\n"
            "wait_file @MARK@/leaky.ready\n"
        ))
        fixture.commit()
        sleeper = fixture.program("sleeper.py", SLEEPER_PROGRAM)
        ready = fixture.base / "foreign.ready"
        foreign = subprocess.Popen(
            [sys.executable, "-I", str(sleeper), str(ready), "600", "log-signals"],
            env=scrubbed_environment(ORCHESTRAIL_TEST_UNIT=f"{OTHER_RUN_ID}/leaky"),
            stdin=subprocess.DEVNULL, start_new_session=True,
        )

        def stop_foreign() -> None:
            foreign.kill()
            foreign.wait()

        self.addCleanup(stop_foreign)
        wait_for_handshake(self, ready, foreign)
        result = fixture.run("--report-dir", str(fixture.base / "report"))
        self.assertEqual(result.returncode, 0, result.describe())
        self.assertEqual(result.report()["leaked_processes"], 1)
        self.assertIsNone(foreign.poll(), "the foreign process still runs")
        self.assertFalse(Path(str(ready) + ".signals").exists(), "the foreign process received no signal")


class ProcessIdentityTest(unittest.TestCase):
    """Stopping signals a process only while its recorded identity still matches."""

    def test_stopping_signals_only_processes_whose_identity_still_matches(self) -> None:
        try:
            Path("/proc/self/stat").read_bytes()
        except FileNotFoundError:
            self.skipTest("Process identity needs /proc/self/stat")
        engine = load_engine(self)
        for name in ("process_identity", "stop_processes"):
            if not callable(getattr(engine, name, None)):
                self.fail(f"{ENGINE_REL} does not provide {name}")
        directory = tempfile.TemporaryDirectory(prefix="run-tests-identity-")
        self.addCleanup(directory.cleanup)
        base = Path(directory.name)
        sleeper = base / "sleeper.py"
        sleeper.write_text(SLEEPER_PROGRAM, encoding="utf-8")

        def start(name: str) -> tuple[subprocess.Popen[bytes], Path]:
            ready = base / f"{name}.ready"
            process = subprocess.Popen([sys.executable, "-I", str(sleeper), str(ready), "600", "log-signals"],
                                       stdin=subprocess.DEVNULL, start_new_session=True)

            def stop() -> None:
                process.kill()
                process.wait()

            self.addCleanup(stop)
            wait_for_handshake(self, ready, process)
            return process, ready

        process, ready = start("current")
        identity = engine.process_identity(process.pid)
        self.assertIsNotNone(identity)
        self.assertEqual(identity[0], process.pid)
        reused = (identity[0], identity[1] + 1)
        self.assertEqual(engine.stop_processes([reused], grace_seconds=0.5), 0)
        self.assertIsNone(process.poll(), "a process whose identity changed is left alone")
        self.assertFalse(Path(str(ready) + ".signals").exists(), "a process whose identity changed receives no signal")

        self.assertEqual(engine.stop_processes([identity], grace_seconds=0.5), 1)
        await_stopped(self, {"current": process.pid}, time.monotonic() + WATCHDOG_SECONDS, "after stopping")
        self.assertEqual(Path(str(ready) + ".signals").read_text(encoding="utf-8").splitlines(), ["SIGTERM"],
                         "TERM comes first and KILL follows the grace period")

        ended, _ = start("ended")
        ended_identity = engine.process_identity(ended.pid)
        ended.kill()
        ended.wait()
        self.assertIsNone(engine.process_identity(ended.pid))
        self.assertEqual(engine.stop_processes([ended_identity], grace_seconds=0.5), 0)


class InterruptAndTimeoutTest(unittest.TestCase):
    """Signals stop the run with its report written; a unit over its watchdog is a timeout."""

    def test_sigint_and_sigterm_stop_owned_processes_and_write_the_report(self) -> None:
        if runner_refuses_host():
            self.skipTest("All-tests runner refuses execution (exit 3, Linux is required)")
        for number, expected in ((signal.SIGINT, 130), (signal.SIGTERM, 143)):
            with self.subTest(signal=number.name):
                fixture = RunFixture(self)
                fixture.validator()
                fixture.counter("first")
                fixture.shell("stubborn", fixture.script(
                    "trap '' TERM\n"
                    "printf '%s' \"$$\" > @MARK@/stubborn.root\n"
                    "@PY@ -I @SLEEPER@ @MARK@/stubborn.ready 600 ignore-term &\n"
                    "wait_file @MARK@/stubborn.ready\n"
                    "wait\n"
                ))
                fixture.counter("later")
                fixture.commit()
                report_dir = fixture.base / "report"
                process = subprocess.Popen(
                    [BASH, LAUNCHER_REL, "--report-dir", str(report_dir)], cwd=fixture.root,
                    env=fixture.environment(), stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE, text=True, encoding="utf-8", errors="replace",
                    start_new_session=True,
                )

                def stop_run(process: subprocess.Popen[str] = process) -> None:
                    if process.poll() is None:
                        process.kill()
                    process.communicate()

                self.addCleanup(stop_run)
                wait_for(self, fixture.markers / "stubborn.ready", process)
                owned = {"unit root": fixture.pid("stubborn.root"), "unit child": fixture.pid("stubborn.ready")}
                sent = time.monotonic()
                os.kill(process.pid, number)
                try:
                    stdout, stderr = process.communicate(timeout=INTERRUPT_SECONDS)
                except subprocess.TimeoutExpired:
                    self.fail(f"the run did not exit within {INTERRUPT_SECONDS:.0f} s of {number.name}")
                result = RunResult(self, process.returncode, stdout, stderr)
                self.assertEqual(process.returncode, expected, result.describe())
                await_stopped(self, owned, sent + INTERRUPT_SECONDS, result.describe())
                report_path = report_dir / "report.json"
                self.assertTrue(report_path.is_file(), result.describe())
                report = json.loads(report_path.read_text(encoding="utf-8"))
                self.assertEqual(dm3_violations(report), [], result.describe())
                self.assertEqual(report["exit_code"], expected)
                self.assertEqual({unit["id"]: unit["status"] for unit in report["units"]},
                                 {VALIDATOR_ID: "pass", "first": "pass", "stubborn": "interrupted",
                                  "later": "not-run"})
                self.assertEqual(fixture.counts("first", "later"), {"first": 1, "later": 0})

    def test_a_unit_over_its_timeout_is_stopped_and_the_next_unit_runs(self) -> None:
        if runner_refuses_host():
            self.skipTest("All-tests runner refuses execution (exit 3, Linux is required)")
        fixture = RunFixture(self)
        fixture.validator()
        fixture.shell("hang", fixture.script("@PY@ -I @SLEEPER@ @MARK@/hang.ready 60\n"),
                      expected_seconds=1, timeout_seconds=2)
        fixture.counter("after")
        fixture.commit()
        result = fixture.run("--report-dir", str(fixture.base / "report"))
        self.assertEqual(result.returncode, 1, result.describe())
        self.assertIn(("hang", "timeout"), [(unit_id, status) for unit_id, status, _ in result.output().results])
        report = result.report()
        self.assertEqual({unit["id"]: unit["status"] for unit in report["units"]},
                         {VALIDATOR_ID: "pass", "hang": "timeout", "after": "pass"})
        self.assertEqual(fixture.counts("after"), {"after": 1})
        self.assertIn(process_state(fixture.pid("hang.ready")), STOPPED_STATES, "the unit's processes are stopped")

    def test_a_signal_while_the_report_is_written_still_completes_it(self) -> None:
        if runner_refuses_host():
            self.skipTest("All-tests runner refuses execution (exit 3, Linux is required)")
        fixture = RunFixture(self)
        fixture.validator()
        fixture.counter("only")
        fixture.commit()
        received: list[int] = []

        def recorder(number: int, frame: Any) -> None:
            received.append(number)

        previous = signal.signal(signal.SIGINT, recorder)
        self.addCleanup(signal.signal, signal.SIGINT, previous)
        sent: list[bool] = []

        def interrupt_report_writing(engine: ModuleType) -> list[Any]:
            original = getattr(engine, "write_report", None)
            if not callable(original):
                self.fail(f"{ENGINE_REL} does not provide write_report(path, report)")

            def interrupting(path: Any, report: Any) -> Any:
                if not sent:
                    sent.append(True)
                    os.kill(os.getpid(), signal.SIGINT)
                return original(path, report)

            return [mock.patch.object(engine, "write_report", interrupting)]

        report_dir = fixture.base / "report"
        result = fixture.run_in_process("--report-dir", str(report_dir), engine_patches=interrupt_report_writing)
        self.assertEqual(sent, [True], "the report is written through write_report")
        self.assertEqual(result.returncode, 130, result.describe())
        report = json.loads((report_dir / "report.json").read_text(encoding="utf-8"))
        self.assertEqual(dm3_violations(report), [], result.describe())
        self.assertEqual(report["exit_code"], 130)
        self.assertEqual({unit["id"]: unit["status"] for unit in report["units"]},
                         {VALIDATOR_ID: "pass", "only": "pass"})
        self.assertEqual(received, [], "the engine handles the signal itself")
        self.assertIs(signal.getsignal(signal.SIGINT), recorder, "the caller's handler is restored")


class TreeMemoryTest(unittest.TestCase):
    """The report holds the peak memory of a unit's whole process tree."""

    def test_the_peak_tree_memory_sums_the_units_processes(self) -> None:
        if runner_refuses_host():
            self.skipTest("All-tests runner refuses execution (exit 3, Linux is required)")
        fixture = RunFixture(self)
        fixture.validator()
        fixture.shell("hog", fixture.script(
            "@PY@ -I @HOG@ @MARK@/hog-1.ready @MARK@/hog.stop &\n"
            "@PY@ -I @HOG@ @MARK@/hog-2.ready @MARK@/hog.stop &\n"
            "wait_file @MARK@/hog-1.ready\n"
            "wait_file @MARK@/hog-2.ready\n"
            "sleep 3\n"
            ": > @MARK@/hog.stop\n"
            "wait\n"
        ))
        fixture.commit()
        result = fixture.run("--report-dir", str(fixture.base / "report"))
        self.assertEqual(result.returncode, 0, result.describe())
        hog = unit_report(self, result.report(), "hog")
        self.assertTrue(is_number(hog["peak_tree_rss_mib"]), hog)
        self.assertGreaterEqual(hog["peak_tree_rss_mib"], 200, hog)


class RunnerFootprintTest(unittest.TestCase):
    """The runner writes nothing into the checkout and reports unusable lock or report paths."""

    def test_a_run_writes_nothing_into_the_checkout(self) -> None:
        if runner_refuses_host():
            self.skipTest("All-tests runner refuses execution (exit 3, Linux is required)")
        fixture = RunFixture(self)
        fixture.validator()
        fixture.python("suite", PASSING_SUITE)
        fixture.counter("check")
        fixture.commit()
        result = fixture.run("--report-dir", str(fixture.base / "report"))
        self.assertEqual(result.returncode, 0, result.describe())
        self.assertEqual(sorted(str(path.relative_to(fixture.root)) for path in fixture.root.rglob("__pycache__")),
                         [], "no bytecode cache in the checkout")
        status = subprocess.run(
            [GIT, "status", "--porcelain=v1", "--ignored", "--untracked-files=all"], cwd=fixture.root,
            env=git_environment(), check=True, capture_output=True, text=True, timeout=WATCHDOG_SECONDS,
        ).stdout
        self.assertEqual(status, "", "the checkout is unchanged")

    def test_an_unusable_lock_location_is_an_error_line_before_any_unit(self) -> None:
        if runner_refuses_host():
            self.skipTest("All-tests runner refuses execution (exit 3, Linux is required)")
        fixture = RunFixture(self)
        fixture.validator()
        fixture.counter("only")
        fixture.commit()
        lock = git_dir_of(fixture.root) / LOCK_NAME
        lock.mkdir()
        result = fixture.run()
        self.assertEqual(result.returncode, 3, result.describe())
        self.assertNotIn("Traceback", result.stderr)
        self.assertTrue(any(str(lock) in line for line in result.error_lines()), result.describe())
        self.assertEqual(fixture.counts(VALIDATOR_ID, "only"), {VALIDATOR_ID: 0, "only": 0})

    def test_an_unwritable_report_file_is_an_error_line_not_a_traceback(self) -> None:
        if runner_refuses_host():
            self.skipTest("All-tests runner refuses execution (exit 3, Linux is required)")
        fixture = RunFixture(self)
        fixture.validator()
        report_dir = fixture.base / "report"
        fixture.shell("spoiler", f"mkdir {shlex.quote(str(report_dir / 'report.json'))}\n")
        fixture.commit()
        result = fixture.run("--report-dir", str(report_dir))
        self.assertEqual(result.returncode, 3, result.describe())
        self.assertNotIn("Traceback", result.stderr)
        self.assertTrue(any(str(report_dir / "report.json") in line for line in result.error_lines()),
                        result.describe())
        self.assertTrue(report_dir.is_dir(), "the run directory remains")


# Records, for every SIGTERM it receives, the state of the process whose id is in the
# watched file at that moment, and keeps running until it is killed.
WITNESS_PROGRAM = '''import os
import signal
import sys
import time
from pathlib import Path

ready, watched = Path(sys.argv[1]), Path(sys.argv[2])
log = Path(str(ready) + ".witness")


def state_of(pid):
    try:
        text = Path(f"/proc/{pid}/stat").read_text(encoding="utf-8", errors="replace")
    except OSError:
        return "absent"
    fields = text.rpartition(")")[2].split()
    return fields[0] if fields else "absent"


def record(number, frame):
    try:
        state = state_of(int(watched.read_text(encoding="utf-8")))
    except (OSError, ValueError):
        state = "unknown"
    with open(log, "a", encoding="utf-8") as handle:
        handle.write(f"{signal.Signals(number).name} {state}\\n")


signal.signal(signal.SIGTERM, record)
partial = Path(str(ready) + ".partial")
partial.write_text(str(os.getpid()), encoding="utf-8")
os.replace(partial, ready)
deadline = time.monotonic() + 600
while time.monotonic() < deadline:
    time.sleep(0.2)
'''


class OwnedProcessStopTest(unittest.TestCase):
    """A stop signal reaches every owned process at once; a unit's processes include the children of its marked processes."""

    def test_a_stop_signal_stops_the_unit_and_every_other_owned_process_in_one_wave(self) -> None:
        if runner_refuses_host():
            self.skipTest("All-tests runner refuses execution (exit 3, Linux is required)")
        fixture = RunFixture(self)
        fixture.validator()
        witness = shlex.quote(str(fixture.program("witness.py", WITNESS_PROGRAM)))
        fixture.shell("orphaning", fixture.script(
            f"setsid env -i @PY@ -I {witness} @MARK@/orphan.ready @MARK@/stubborn.root &\n"
            "wait_file @MARK@/orphan.ready\n"
        ))
        fixture.shell("stubborn", fixture.script(
            "trap '' TERM\n"
            "printf '%s' \"$$\" > @MARK@/stubborn.root\n"
            "@PY@ -I @SLEEPER@ @MARK@/stubborn.ready 600 ignore-term &\n"
            "wait_file @MARK@/stubborn.ready\n"
            "wait\n"
        ))
        fixture.counter("later")
        fixture.commit()
        report_dir = fixture.base / "report"
        process = subprocess.Popen(
            [BASH, LAUNCHER_REL, "--report-dir", str(report_dir)], cwd=fixture.root,
            env=fixture.environment(), stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
            stderr=subprocess.PIPE, text=True, encoding="utf-8", errors="replace", start_new_session=True,
        )

        def stop_run() -> None:
            if process.poll() is None:
                process.kill()
            process.communicate()

        self.addCleanup(stop_run)
        wait_for(self, fixture.markers / "stubborn.ready", process)
        owned = {"unit root": fixture.pid("stubborn.root"), "unit child": fixture.pid("stubborn.ready"),
                 "orphan of an earlier unit": fixture.pid("orphan.ready")}
        sent = time.monotonic()
        os.kill(process.pid, signal.SIGINT)
        try:
            stdout, stderr = process.communicate(timeout=INTERRUPT_SECONDS)
        except subprocess.TimeoutExpired:
            self.fail(f"the run did not exit within {INTERRUPT_SECONDS:.0f} s of SIGINT")
        result = RunResult(self, process.returncode, stdout, stderr)
        self.assertEqual(process.returncode, 130, result.describe())
        await_stopped(self, owned, sent + INTERRUPT_SECONDS, result.describe())
        witnessed = (fixture.markers / "orphan.ready.witness").read_text(encoding="utf-8").splitlines()
        self.assertTrue(witnessed, "the orphan of an earlier unit received TERM")
        name, _, state = witnessed[0].partition(" ")
        self.assertEqual(name, "SIGTERM")
        self.assertNotIn(state, (*STOPPED_STATES, "unknown"),
                         "the running unit's root, which ignores TERM, still ran when the other owned "
                         "process received TERM, so both were in the same stop wave")
        report = json.loads((report_dir / "report.json").read_text(encoding="utf-8"))
        self.assertEqual(dm3_violations(report), [], result.describe())
        self.assertEqual(report["leaked_processes"], 1, "the orphan of an earlier unit counts as leaked")
        self.assertEqual({unit["id"]: unit["status"] for unit in report["units"]},
                         {VALIDATOR_ID: "pass", "orphaning": "pass", "stubborn": "interrupted", "later": "not-run"})

    def test_an_unmarked_child_of_a_marked_process_is_stopped_when_its_unit_ends(self) -> None:
        if runner_refuses_host():
            self.skipTest("All-tests runner refuses execution (exit 3, Linux is required)")
        fixture = RunFixture(self)
        fixture.validator()
        fixture.shell("nesting", fixture.script(
            "bash -c 'env -i \"$1\" -I \"$2\" \"$3\" 60 & wait' middle @PY@ @SLEEPER@ @MARK@/grandchild.ready &\n"
            "wait_file @MARK@/grandchild.ready\n"
        ))
        fixture.shell("observer", fixture.script(
            "printf 'grandchild=%s\\n' \"$(state \"$(cat @MARK@/grandchild.ready)\")\" > @MARK@/observer.observed\n"
        ))
        fixture.commit()
        result = fixture.run("--report-dir", str(fixture.base / "report"))
        self.assertEqual(result.returncode, 0, result.describe())
        self.assertIn(read_assignments(fixture.markers / "observer.observed")["grandchild"], STOPPED_STATES,
                      "the unmarked child of the unit's marked process is stopped before the next unit")
        self.assertEqual(result.report()["leaked_processes"], 2)
        self.assertIn("WARNING: 2 leaked processes stopped", result.stderr.splitlines(), result.describe())


class HygienePathTest(unittest.TestCase):
    """The hygiene pattern path reaches a private unit as an absolute path."""

    def test_a_relative_hygiene_variable_is_passed_as_an_absolute_path(self) -> None:
        if runner_refuses_host():
            self.skipTest("All-tests runner refuses execution (exit 3, Linux is required)")
        fixture = RunFixture(self)
        fixture.validator()
        fixture.shell("private", fixture.script(ENVIRONMENT_DUMP.replace(
            "@OUT@", shlex.quote(str(fixture.markers / "private.env")))), isolation={"home": "private"})
        fixture.commit()
        home = fixture.base / "caller-home"
        home.mkdir()
        patterns = fixture.base / "relative-patterns.txt"
        patterns.write_text("relative-pattern\n", encoding="utf-8")
        relative = os.path.relpath(patterns, fixture.root)
        report_dir = fixture.base / "report"
        result = fixture.run("--report-dir", str(report_dir), environment=caller_environment(
            fixture, home, ORCHESTRAIL_HYGIENE_DENYLIST=relative))
        self.assertEqual(result.returncode, 0, result.describe())
        seen = read_assignments(fixture.markers / "private.env")["ORCHESTRAIL_HYGIENE_DENYLIST"]
        self.assertNotEqual(seen, "<unset>")
        self.assertTrue(os.path.isabs(seen), f"{seen!r} is absolute")
        self.assertEqual(os.path.realpath(seen), os.path.realpath(patterns))


# Wall clock, host facts, conditions and ceiling verdicts.

CONDITIONS_REL = "scripts/test-conditions.json"
SEQUENTIAL_BANNER = "CEILING NOT ENFORCED: sequential fallback"
FIXTURE_CPU_MODEL = "Fixture CPU 9000"
RUNNER_PID = 1000
PARALLEL_DEFAULT_JOBS = [8, "default"]

# A fake process table: the runner, its ancestors and its descendants run suite programs and
# never count; an unrelated process never counts; FOREIGN_PROCESS is another suite's.
FAKE_PROCESSES: tuple[tuple[int, int, str, tuple[str, ...]], ...] = (
    (1, 0, "S", ("/sbin/init",)),
    (900, 1, "S", ("bash", "scripts/validate-contracts.sh")),
    (950, 900, "S", ("python3", "-I", "scripts/check-run-tests.py")),
    (RUNNER_PID, 950, "S", ("python3", "-I", "scripts/run-tests.py")),
    (1001, RUNNER_PID, "S", ("bash", "scripts/validate-contracts.sh")),
    (1002, 1001, "S", ("python3", "-I", "tests/golden-runs.py")),
    (3000, 1, "S", ("sleep", "100")),
)
FOREIGN_PROCESS = (2000, 1, "S", ("bash", "/srv/other-checkout/scripts/validate-contracts.sh"))

# Runs the fixture's engine in this separate process with test doubles named in a settings
# file: a clock whose first reading is the start of the run and every later reading its end,
# a fixed job count, host readings from a fake /proc and cgroup tree with a fixed CPU
# affinity, and suite-process detection limited to processes of the fixture directory. When a
# double cannot be installed it prints why and exits 99, which no run outcome uses.
PATCHED_ENGINE_PROGRAM = '''import contextlib
import importlib.util
import json
import os
from pathlib import Path
import sys
import traceback
from unittest import mock

settings = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("run_tests_engine_patched", settings["engine"])
engine = importlib.util.module_from_spec(spec)
spec.loader.exec_module(engine)


def in_scope(pid, marker):
    try:
        if marker in Path(f"/proc/{pid}/cmdline").read_bytes():
            return True
        if marker in Path(f"/proc/{pid}/environ").read_bytes():
            return True
        return (os.fsencode(os.readlink(f"/proc/{pid}/cwd")) + os.fsencode(os.sep)).startswith(marker)
    except OSError:
        return False


def doubles():
    patches = []
    clock = settings.get("clock")
    if clock is not None:
        readings = []

        def read_clocks():
            readings.append(True)
            if len(readings) == 1:
                return (0.0, 0.0)
            return (clock["monotonic"], clock["boottime"])

        patches.append(mock.patch.object(engine, "read_clocks", read_clocks))
    jobs = settings.get("jobs")
    if jobs is not None:
        patches.append(mock.patch.object(engine, "resolve_jobs", lambda *args, **kwargs: (jobs[0], jobs[1])))
    host = settings.get("host")
    if host is not None:
        collect_host = engine.collect_host

        def stubbed_host(*args, **kwargs):
            kwargs.update(proc=Path(host["proc"]), cgroup=Path(host["cgroup"]),
                          affinity=lambda: set(range(host["cpus"])))
            return collect_host(*args, **kwargs)

        patches.append(mock.patch.object(engine, "collect_host", stubbed_host))
    scope = settings.get("scope")
    if scope is not None:
        marker = os.fsencode(scope + os.sep)
        suite_process_ids = engine.suite_process_ids

        def scoped(*args, **kwargs):
            return {pid for pid in suite_process_ids(*args, **kwargs) if in_scope(pid, marker)}

        patches.append(mock.patch.object(engine, "suite_process_ids", scoped))
    return patches


stack = contextlib.ExitStack()
try:
    for patch in doubles():
        stack.enter_context(patch)
except Exception:
    traceback.print_exc()
    sys.exit(99)
with stack:
    code = engine.main(settings["arguments"])
sys.exit(code)
'''

# Stands in for another suite: writes its process id into the handshake file and runs until
# the stop file appears.
FOREIGN_SUITE_PROGRAM = '''import os
import sys
import time
from pathlib import Path

ready, stop = Path(sys.argv[1]), Path(sys.argv[2])
partial = Path(str(ready) + ".partial")
partial.write_text(str(os.getpid()), encoding="utf-8")
os.replace(partial, ready)
deadline = time.monotonic() + 120
while not stop.exists() and time.monotonic() < deadline:
    time.sleep(0.05)
'''


def fake_system(directory: Path, *, loadavg: str = "0.50", mem_total_mib: int = 15000,
                mem_available_mib: int = 8000, cpu_max: str | None = "max 100000\n",
                cgroup_path: str | None = "/fixture.slice",
                processes: Iterable[tuple[int, int, str, tuple[str, ...]]] = ()) -> tuple[Path, Path]:
    """Write a fake /proc and cgroup tree; return their roots."""
    proc, cgroup = directory / "proc", directory / "cgroup"
    (proc / "self").mkdir(parents=True, exist_ok=True)
    cgroup.mkdir(parents=True, exist_ok=True)
    (proc / "loadavg").write_text(f"{loadavg} 0.40 0.30 1/200 4000\n", encoding="utf-8")
    (proc / "meminfo").write_text(
        f"MemTotal:       {mem_total_mib * 1024} kB\nMemFree:          1024 kB\n"
        f"MemAvailable:   {mem_available_mib * 1024} kB\n", encoding="utf-8")
    (proc / "cpuinfo").write_text(f"processor\t: 0\nmodel name\t: {FIXTURE_CPU_MODEL}\n\n", encoding="utf-8")
    if cgroup_path is not None:
        (proc / "self" / "cgroup").write_text(f"0::{cgroup_path}\n", encoding="utf-8")
        slice_directory = cgroup / cgroup_path.lstrip("/")
        slice_directory.mkdir(parents=True, exist_ok=True)
        if cpu_max is not None:
            (slice_directory / "cpu.max").write_text(cpu_max, encoding="utf-8")
    uid = os.getuid()
    for pid, ppid, state, argv in processes:
        entry = proc / str(pid)
        entry.mkdir(exist_ok=True)
        name = Path(argv[0]).name[:15]
        fields = [state, str(ppid), *("0" for _ in range(17)), str(10000 + pid), "0", "0", "0"]
        (entry / "stat").write_text(f"{pid} ({name}) {' '.join(fields)}\n", encoding="utf-8")
        (entry / "cmdline").write_bytes(b"\0".join(os.fsencode(part) for part in argv) + b"\0")
        (entry / "status").write_text(f"Name:\t{name}\nState:\t{state}\nPPid:\t{ppid}\n"
                                      f"Uid:\t{uid}\t{uid}\t{uid}\t{uid}\n", encoding="utf-8")
        (entry / "environ").write_bytes(b"")
    return proc, cgroup


def engine_function(test: unittest.TestCase, engine: ModuleType, name: str, signature: str) -> Callable[..., Any]:
    function = getattr(engine, name, None)
    if not callable(function):
        test.fail(f"{ENGINE_REL} does not provide {name}({signature})")
    return function


def expected_verdict(case: dict[str, Any]) -> tuple[str, str | None]:
    """The ceiling verdict and reason, written independently of the engine."""
    if case["interrupted"]:
        return ("not-applicable", "interrupted")
    if case["mode"] == "sequential":
        return ("not-enforced", "sequential-fallback")
    if case["selection"] == "partial":
        return ("not-applicable", "partial-selection")
    if case["jobs_source"] != "default":
        return ("not-applicable", "jobs-override")
    if not case["reference"]:
        return ("not-applicable", "host-below-reference")
    if case["boottime_seconds"] - case["wall_seconds"] > 1.0:
        return ("not-applicable", "suspended")
    if case["wall_seconds"] > 900.0:
        return ("exceeded" if case["quiet"] else "exceeded-busy", None)
    if case["wall_seconds"] > 810.0:
        return ("within-margin-warning", None)
    return ("within", None)


def patched_command(fixture: RunFixture, arguments: Iterable[str], settings: dict[str, Any]) -> list[str]:
    driver = fixture.program("patched-engine.py", PATCHED_ENGINE_PROGRAM)
    path = fixture.base / f"settings-{uuid.uuid4().hex}.json"
    path.write_text(json.dumps(dict(settings, engine=str(fixture.root / ENGINE_REL), arguments=list(arguments))),
                    encoding="utf-8")
    return [sys.executable, "-I", "-B", str(driver), str(path)]


def run_patched(fixture: RunFixture, arguments: Iterable[str], **settings: Any) -> RunResult:
    """Run the fixture's engine with the given test doubles until it ends."""
    completed = subprocess.run(
        patched_command(fixture, arguments, settings), cwd=fixture.root, env=fixture.environment(),
        stdin=subprocess.DEVNULL, capture_output=True, text=True, encoding="utf-8", errors="replace",
        timeout=WATCHDOG_SECONDS,
    )
    return RunResult(fixture.test, completed.returncode, completed.stdout, completed.stderr,
                     clocks_stubbed="clock" in settings)


def start_patched(fixture: RunFixture, arguments: Iterable[str], **settings: Any) -> subprocess.Popen[str]:
    """Start the fixture's engine with the given test doubles in its own session."""
    process = subprocess.Popen(
        patched_command(fixture, arguments, settings), cwd=fixture.root, env=fixture.environment(),
        stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
        encoding="utf-8", errors="replace", start_new_session=True,
    )

    def stop() -> None:
        if process.poll() is None:
            with contextlib.suppress(OSError):
                os.killpg(process.pid, signal.SIGKILL)
        process.communicate()

    fixture.test.addCleanup(stop)
    return process


def host_settings(fixture: RunFixture, name: str, *, cpus: int = 8, **readings: Any) -> dict[str, Any]:
    proc, cgroup = fake_system(fixture.base / name, **readings)
    return {"proc": str(proc), "cgroup": str(cgroup), "cpus": cpus}


def ceiling_lines(stderr: str) -> list[str]:
    return [line for line in stderr.splitlines() if line.startswith("CEILING ")]


def gate_unit(fixture: RunFixture) -> None:
    """Add a unit that passes unless the marker file `gate.fail` exists."""
    fixture.shell("gate", f"if [ -e {shlex.quote(str(fixture.markers / 'gate.fail'))} ]; then exit 1; fi\n")


def set_gate(fixture: RunFixture, failing: bool) -> None:
    flag = fixture.markers / "gate.fail"
    if failing:
        flag.touch()
    elif flag.exists():
        flag.unlink()


class CeilingVerdictTest(unittest.TestCase):
    """The verdict takes the first matching reason, then the wall time against 810 and 900 s."""

    def test_the_verdict_takes_the_first_matching_reason_before_the_wall_time_limits(self) -> None:
        engine = load_engine(self)
        verdict = engine_function(self, engine, "ceiling_verdict", "**run")
        times = ((810.000, 810.000), (810.001, 810.001), (900.000, 900.000), (900.001, 900.001),
                 (900.001, 900.000), (2000.000, 2001.000), (2000.000, 2002.000))
        for interrupted, mode, selection, jobs_source, reference, quiet, (wall, boottime) in itertools.product(
                (False, True), ("parallel", "sequential"), ("full", "partial"), ("default", "option", "environment"),
                (True, False), (True, False), times):
            case = {"interrupted": interrupted, "mode": mode, "selection": selection, "jobs_source": jobs_source,
                    "reference": reference, "quiet": quiet, "wall_seconds": wall, "boottime_seconds": boottime}
            with self.subTest(**{key: str(value) for key, value in case.items()}):
                self.assertEqual(tuple(verdict(**case)), expected_verdict(case))


class HostFactsTest(unittest.TestCase):
    """The host object follows the readings: reference, quiet, cold start and foreign suite processes."""

    def collect(self, directory: Path, *, cpus: int = 8, foreign: bool = False, pycache: bool = False,
                affinity: Callable[[], Iterable[int]] | None = None, **readings: Any) -> dict[str, Any]:
        engine = load_engine(self)
        collect_host = engine_function(self, engine, "collect_host",
                                       "root, definition, *, proc, cgroup, affinity, runner_pid")
        processes = FAKE_PROCESSES + ((FOREIGN_PROCESS,) if foreign else ())
        proc, cgroup = fake_system(directory / "system", processes=processes, **readings)
        root = directory / "checkout"
        (root / "scripts").mkdir(parents=True)
        if pycache:
            (root / "scripts" / "nested" / "__pycache__").mkdir(parents=True)
        return collect_host(root, base_definition(), proc=proc, cgroup=cgroup,
                            affinity=affinity or (lambda: set(range(cpus))), runner_pid=RUNNER_PID)

    def test_reference_quiet_and_cold_start_follow_the_readings_and_foreign_suites(self) -> None:
        for load, available, total, cpus, foreign, pycache in itertools.product(
                ("0.50", "2.00"), (8000, 4000), (15000, 8000), (8, 4), (False, True), (False, True)):
            with self.subTest(load=load, available=available, total=total, cpus=cpus, foreign=foreign,
                              pycache=pycache), tempfile.TemporaryDirectory(prefix="run-tests-host-") as name:
                host = self.collect(Path(name), cpus=cpus, foreign=foreign, pycache=pycache, loadavg=load,
                                    mem_total_mib=total, mem_available_mib=available)
                self.assertEqual(host_violations(host, HOST_KEYS - {"conditions"}), [], host)
                expected = {
                    "cpu_model": FIXTURE_CPU_MODEL, "usable_cpus": cpus, "affinity_cpus": cpus,
                    "cgroup_cpu_limit": None, "mem_total_mib": total, "mem_available_mib": available,
                    "loadavg_1m": float(load), "other_suite_processes": 1 if foreign else 0,
                    "other_suite_processes_during_run": 0,
                    "reference": cpus >= 8 and total >= 14336,
                    "quiet": float(load) <= 1.0 and available >= 6144 and not foreign,
                    "cold_start": not pycache,
                }
                self.assertEqual({key: host.get(key) for key in expected}, expected)

    def test_the_reference_and_quiet_limits_are_inclusive(self) -> None:
        cases = {
            "every reading at its limit": ("1.00", 6144, 14336, 8, True, True),
            "load above 1.00": ("1.01", 6144, 14336, 8, True, False),
            "MemAvailable below 6144 MiB": ("1.00", 6143, 14336, 8, True, False),
            "MemTotal below 14336 MiB": ("1.00", 6144, 14335, 8, False, True),
            "seven usable CPUs": ("1.00", 6144, 14336, 7, False, True),
        }
        for name, (load, available, total, cpus, reference, quiet) in cases.items():
            with self.subTest(case=name), tempfile.TemporaryDirectory(prefix="run-tests-host-") as directory:
                host = self.collect(Path(directory), cpus=cpus, loadavg=load, mem_total_mib=total,
                                    mem_available_mib=available)
                self.assertEqual((host.get("reference"), host.get("quiet")), (reference, quiet), host)

    def test_usable_cpus_follow_the_affinity_reduced_by_the_cgroup_quota(self) -> None:
        cases: dict[str, tuple[dict[str, Any], int, float | None]] = {
            "no quota": ({"cpu_max": "max 100000\n"}, 8, None),
            "a two-CPU quota": ({"cpu_max": "200000 100000\n"}, 2, 2.0),
            "a fractional quota rounds up": ({"cpu_max": "150000 100000\n"}, 2, 1.5),
            "a quota above the affinity": ({"cpu_max": "1600000 100000\n"}, 8, 16.0),
            "no cpu.max file": ({"cpu_max": None}, 8, None),
            "no cgroup line": ({"cgroup_path": None}, 8, None),
        }
        for name, (readings, usable, limit) in cases.items():
            with self.subTest(case=name), tempfile.TemporaryDirectory(prefix="run-tests-host-") as directory:
                host = self.collect(Path(directory), **readings)
                self.assertEqual((host.get("usable_cpus"), host.get("affinity_cpus"), host.get("cgroup_cpu_limit")),
                                 (usable, 8, limit), host)
                self.assertIs(host.get("reference"), usable >= 8)

        def failing_affinity() -> Iterable[int]:
            raise OSError(errno.EINVAL, "affinity unavailable")

        with self.subTest(case="affinity detection fails"), \
                tempfile.TemporaryDirectory(prefix="run-tests-host-") as directory:
            host = self.collect(Path(directory), affinity=failing_affinity)
            self.assertEqual(host.get("usable_cpus"), 1, host)
            self.assertIs(host.get("reference"), False)


class WallClockTest(unittest.TestCase):
    """Wall and boot times are taken over one interval and recorded with three decimals."""

    def test_wall_and_boottime_are_measured_over_one_interval_with_three_decimals(self) -> None:
        if runner_refuses_host():
            self.skipTest("All-tests runner refuses execution (exit 3, Linux is required)")
        fixture = RunFixture(self)
        fixture.validator()
        fixture.counter("only")
        fixture.commit()
        stubbed = run_patched(fixture, ["--report-dir", str(fixture.base / "stubbed")],
                              clock={"monotonic": 123.4567, "boottime": 123.9871})
        self.assertEqual(stubbed.returncode, 0, stubbed.describe())
        report = stubbed.report()
        self.assertEqual((report["wall_seconds"], report["boottime_seconds"]), (123.457, 123.987))
        self.assertIn("  Wall: 123.457s; ceiling 900s: not-enforced (sequential-fallback)",
                      stubbed.stdout.splitlines(), stubbed.describe())
        real = fixture.run("--report-dir", str(fixture.base / "real"))
        self.assertEqual(real.returncode, 0, real.describe())
        real.report()


class BootTimeRoundingTest(unittest.TestCase):
    """The recorded boot time never falls below the recorded wall time through rounding."""

    def test_a_boot_interval_read_slightly_shorter_than_the_wall_interval_is_never_below_it(self) -> None:
        # The two clocks are read one after the other, so the boot-time interval can come out a
        # fraction of a millisecond shorter; rounded separately, 1.0006 s and 1.0004 s would
        # record a boot time 0.001 s below the wall time.
        if runner_refuses_host():
            self.skipTest("All-tests runner refuses execution (exit 3, Linux is required)")
        fixture = RunFixture(self)
        fixture.validator()
        fixture.counter("only")
        fixture.commit()

        result = run_patched(fixture, ["--report-dir", str(fixture.base / "report")],
                             clock={"monotonic": 1.0006, "boottime": 1.0004})

        self.assertEqual(result.returncode, 0, result.describe())
        report = result.report()
        gap = round(report["boottime_seconds"] - report["wall_seconds"], 3)
        self.assertTrue(0 <= gap <= 1.0, f"boottime_seconds - wall_seconds is {gap}, not between 0 and 1.000")
        self.assertEqual((report["wall_seconds"], report["boottime_seconds"]), (1.001, 1.001))


class CeilingRunTest(unittest.TestCase):
    """A full parallel run at default jobs on a reference host gets its verdict, stderr line and exit code."""

    def test_the_wall_time_decides_the_verdict_line_and_exit_code_on_quiet_and_busy_hosts(self) -> None:
        if runner_refuses_host():
            self.skipTest("All-tests runner refuses execution (exit 3, Linux is required)")
        fixture = RunFixture(self)
        fixture.validator()
        gate_unit(fixture)
        fixture.commit()
        hosts = {"quiet": host_settings(fixture, "quiet-system", loadavg="0.50"),
                 "busy": host_settings(fixture, "busy-system", loadavg="2.00")}
        exceeded = "CEILING EXCEEDED: 900.001s > 900s"
        warning = "CEILING WARNING: 900.001s > 900s on a busy host"
        cases = (
            ("quiet", 900.001, False, "exceeded", [exceeded], 4),
            ("quiet", 900.000, False, "within-margin-warning", ["CEILING MARGIN: 900.000s of 900s"], 0),
            ("quiet", 810.001, False, "within-margin-warning", ["CEILING MARGIN: 810.001s of 900s"], 0),
            ("quiet", 810.000, False, "within", [], 0),
            ("quiet", 900.001, True, "exceeded", [exceeded], 1),
            ("busy", 900.001, False, "exceeded-busy", [warning], 0),
            ("busy", 900.001, True, "exceeded-busy", [warning], 1),
            ("busy", 900.000, False, "within-margin-warning", ["CEILING MARGIN: 900.000s of 900s"], 0),
        )
        for index, (host, wall, failing, verdict, lines, code) in enumerate(cases):
            with self.subTest(host=host, wall=f"{wall:.3f}", failing=failing):
                set_gate(fixture, failing)
                result = run_patched(fixture, ["--report-dir", str(fixture.base / f"report-{index}")],
                                     clock={"monotonic": wall, "boottime": wall}, jobs=PARALLEL_DEFAULT_JOBS,
                                     host=hosts[host], scope=str(fixture.base))
                self.assertEqual(result.returncode, code, result.describe())
                report = result.report()
                self.assertEqual((report["mode"], report["selection"], report["jobs"], report["jobs_source"]),
                                 ("parallel", "full", 8, "default"))
                self.assertEqual((report["host"]["reference"], report["host"]["quiet"]), (True, host == "quiet"))
                self.assertEqual(report["wall_seconds"], wall)
                self.assertEqual((report["ceiling"]["verdict"], report["ceiling"]["reason"]), (verdict, None))
                self.assertEqual(ceiling_lines(result.stderr), lines, result.describe())
                self.assertIn(f"  Wall: {wall:.3f}s; ceiling 900s: {verdict}", result.stdout.splitlines())


class CeilingReasonTest(unittest.TestCase):
    """Runs that cannot be held to the ceiling name the first matching reason; units and coverage decide the exit."""

    def test_each_reason_leaves_the_exit_code_to_the_units(self) -> None:
        if runner_refuses_host():
            self.skipTest("All-tests runner refuses execution (exit 3, Linux is required)")
        fixture = RunFixture(self)
        fixture.validator()
        gate_unit(fixture)
        fixture.commit()
        reference = host_settings(fixture, "reference-system")
        small = host_settings(fixture, "small-system", cpus=4)
        cases = {
            "partial-selection": (["--only", "gate"], reference, 2000.000),
            "host-below-reference": ([], small, 2000.000),
            "suspended": ([], reference, 2002.000),
        }
        for index, ((reason, (arguments, host, boottime)), failing) in enumerate(
                itertools.product(cases.items(), (False, True))):
            with self.subTest(reason=reason, failing=failing):
                set_gate(fixture, failing)
                result = run_patched(fixture, [*arguments, "--report-dir", str(fixture.base / f"report-{index}")],
                                     clock={"monotonic": 2000.000, "boottime": boottime}, jobs=PARALLEL_DEFAULT_JOBS,
                                     host=host, scope=str(fixture.base))
                self.assertEqual(result.returncode, 1 if failing else 0, result.describe())
                report = result.report()
                self.assertEqual((report["ceiling"]["verdict"], report["ceiling"]["reason"]),
                                 ("not-applicable", reason))
                self.assertEqual((report["wall_seconds"], report["boottime_seconds"]), (2000.0, boottime))
                self.assertEqual(ceiling_lines(result.stderr), [], result.describe())
                self.assertIn(f"  Wall: 2000.000s; ceiling 900s: not-applicable ({reason})",
                              result.stdout.splitlines())

    def test_an_interrupted_run_is_not_applicable_and_exits_130(self) -> None:
        if runner_refuses_host():
            self.skipTest("All-tests runner refuses execution (exit 3, Linux is required)")
        for context, jobs in (("parallel", PARALLEL_DEFAULT_JOBS), ("sequential", None)):
            with self.subTest(context=context):
                fixture = RunFixture(self)
                fixture.validator()
                fixture.shell("waiting", fixture.script(": > @MARK@/waiting.ready\nwait_file @MARK@/never\n"))
                fixture.counter("later")
                fixture.commit()
                report_dir = fixture.base / "report"
                settings: dict[str, Any] = {"clock": {"monotonic": 2000.000, "boottime": 2000.000},
                                            "host": host_settings(fixture, "system"), "scope": str(fixture.base)}
                if jobs is not None:
                    settings["jobs"] = jobs
                process = start_patched(fixture, ["--report-dir", str(report_dir)], **settings)
                wait_for(self, fixture.markers / "waiting.ready", process)
                os.kill(process.pid, signal.SIGINT)
                try:
                    stdout, stderr = process.communicate(timeout=INTERRUPT_SECONDS)
                except subprocess.TimeoutExpired:
                    self.fail(f"the run did not exit within {INTERRUPT_SECONDS:.0f} s of SIGINT")
                result = RunResult(self, process.returncode, stdout, stderr, clocks_stubbed=True)
                self.assertEqual(process.returncode, 130, result.describe())
                report = json.loads((report_dir / "report.json").read_text(encoding="utf-8"))
                self.assertEqual(dm3_violations(report), [], result.describe())
                self.assertEqual((report["ceiling"]["verdict"], report["ceiling"]["reason"]),
                                 ("not-applicable", "interrupted"))
                self.assertEqual(report["exit_code"], 130)
                self.assertEqual([line for line in ceiling_lines(stderr) if line != SEQUENTIAL_BANNER], [],
                                 result.describe())

    def test_the_sequential_fallback_banner_precedes_the_first_unit_and_follows_the_summary(self) -> None:
        if runner_refuses_host():
            self.skipTest("All-tests runner refuses execution (exit 3, Linux is required)")
        fixture = RunFixture(self)
        fixture.validator()
        fixture.counter("first")
        gate_unit(fixture)
        fixture.commit()
        cases = (([], False), (["--sequential"], False), (["--sequential", "--only", "first,gate"], False),
                 ([], True))
        for index, (arguments, failing) in enumerate(cases):
            with self.subTest(arguments=arguments, failing=failing):
                set_gate(fixture, failing)
                result = fixture.run(*arguments, "--report-dir", str(fixture.base / f"report-{index}"))
                self.assertEqual(result.returncode, 1 if failing else 0, result.describe())
                self.assertEqual(ceiling_lines(result.stderr), [SEQUENTIAL_BANNER, SEQUENTIAL_BANNER],
                                 result.describe())
                report = result.report()
                self.assertEqual(report["mode"], "sequential")
                self.assertEqual((report["ceiling"]["verdict"], report["ceiling"]["reason"]),
                                 ("not-enforced", "sequential-fallback"))
        set_gate(fixture, False)
        merged = subprocess.run(
            [BASH, LAUNCHER_REL, "--sequential", "--report-dir", str(fixture.base / "merged")], cwd=fixture.root,
            env=fixture.environment(), stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
            text=True, encoding="utf-8", errors="replace", timeout=WATCHDOG_SECONDS,
        )
        lines = merged.stdout.splitlines()
        self.assertEqual(merged.returncode, 0, merged.stdout)
        banners = [index for index, line in enumerate(lines) if line == SEQUENTIAL_BANNER]
        starts = [index for index, line in enumerate(lines) if START_LINE.fullmatch(line)]
        reports = [index for index, line in enumerate(lines) if line.startswith("  Report: ")]
        self.assertEqual(len(banners), 2, merged.stdout)
        self.assertTrue(starts and reports, merged.stdout)
        self.assertLess(banners[0], starts[0], "the banner precedes the first unit")
        self.assertGreater(banners[1], reports[-1], "the banner follows the summary")


class ForeignSuiteProcessTest(unittest.TestCase):
    """Suite processes of the run never make the host busy; another suite appearing mid-run does."""

    def test_suite_processes_started_by_units_leave_the_host_quiet(self) -> None:
        if runner_refuses_host():
            self.skipTest("All-tests runner refuses execution (exit 3, Linux is required)")
        fixture = RunFixture(self)
        fixture.validator()
        suites = fixture.base / "suites"
        suites.mkdir()
        (suites / "validate-contracts.sh").write_text("#!/bin/bash\n: > \"$1\"\nsleep 2\n", encoding="utf-8")
        (suites / "run-tests.py").write_text(
            "import pathlib\nimport sys\nimport time\n\npathlib.Path(sys.argv[1]).touch()\ntime.sleep(2)\n",
            encoding="utf-8")
        quote = lambda path: shlex.quote(str(path))
        fixture.shell("spawner", f"bash {quote(suites / 'validate-contracts.sh')} {quote(fixture.markers / 'child.ready')}\n")
        fixture.shell("nesting", f"{quote(sys.executable)} -I {quote(suites / 'run-tests.py')} "
                                 f"{quote(fixture.markers / 'nested.ready')}\n")
        fixture.commit()
        result = run_patched(fixture, ["--report-dir", str(fixture.base / "report")], jobs=PARALLEL_DEFAULT_JOBS,
                             host=host_settings(fixture, "system"), scope=str(fixture.base))
        self.assertEqual(result.returncode, 0, result.describe())
        self.assertTrue((fixture.markers / "child.ready").exists() and (fixture.markers / "nested.ready").exists())
        host = result.report()["host"]
        self.assertEqual((host["other_suite_processes"], host["other_suite_processes_during_run"], host["quiet"]),
                         (0, 0, True), host)
        self.assertEqual(result.report()["ceiling"]["verdict"], "within")

    def test_a_foreign_suite_appearing_mid_run_makes_the_host_busy(self) -> None:
        if runner_refuses_host():
            self.skipTest("All-tests runner refuses execution (exit 3, Linux is required)")
        fixture = RunFixture(self)
        fixture.validator()
        fixture.shell("waiting", fixture.script(": > @MARK@/waiting.ready\nwait_file @MARK@/foreign.ready\nsleep 2\n"))
        fixture.commit()
        suites = fixture.base / "suites" / "tests"
        suites.mkdir(parents=True)
        foreign_program = suites / "golden-runs.py"
        foreign_program.write_text(FOREIGN_SUITE_PROGRAM, encoding="utf-8")
        stop = fixture.markers / "foreign.stop"
        process = start_patched(fixture, ["--report-dir", str(fixture.base / "report")],
                                clock={"monotonic": 900.001, "boottime": 900.001}, jobs=PARALLEL_DEFAULT_JOBS,
                                host=host_settings(fixture, "system"), scope=str(fixture.base))
        wait_for(self, fixture.markers / "waiting.ready", process)
        foreign = subprocess.Popen(
            [sys.executable, "-I", str(foreign_program), str(fixture.markers / "foreign.ready"), str(stop)],
            cwd=fixture.base, env=fixture.environment(), stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )

        def stop_foreign() -> None:
            stop.touch()
            try:
                foreign.wait(timeout=WATCHDOG_SECONDS)
            except subprocess.TimeoutExpired:
                foreign.kill()
                foreign.wait()

        self.addCleanup(stop_foreign)
        try:
            stdout, stderr = process.communicate(timeout=WATCHDOG_SECONDS)
        except subprocess.TimeoutExpired:
            self.fail("watchdog: the run did not end")
        stop_foreign()
        result = RunResult(self, process.returncode, stdout, stderr, clocks_stubbed=True)
        self.assertEqual(result.returncode, 0, result.describe())
        report = result.report()
        host = report["host"]
        self.assertEqual(host["other_suite_processes"], 0, host)
        self.assertGreaterEqual(host["other_suite_processes_during_run"], 1, host)
        self.assertIs(host["quiet"], False)
        self.assertEqual((report["ceiling"]["verdict"], report["ceiling"]["reason"]), ("exceeded-busy", None))
        self.assertEqual(ceiling_lines(stderr), ["CEILING WARNING: 900.001s > 900s on a busy host"],
                         result.describe())


def raw_report(result: RunResult) -> dict[str, Any]:
    """Read the report a run names, before checking it against its schema."""
    path = result.report_path()
    result.test.assertTrue(path.is_file(), f"{path} does not exist\n{result.describe()}")
    return json.loads(path.read_text(encoding="utf-8"))


def condition(name: str, argv: list[str], home: str = "inherit") -> dict[str, Any]:
    return {"name": name, "argv": argv, "home": home, "description": f"fixture condition {name}"}


def conditions_text(definitions: list[dict[str, Any]], conditional: list[dict[str, Any]] | None = None,
                    **top: Any) -> str:
    document: dict[str, Any] = {"schema_version": 1, "condition_definitions": definitions,
                                "conditional": conditional or []}
    document.update(top)
    return json.dumps(document, indent=2) + "\n"


def commit_conditions(fixture: RunFixture, text: str) -> None:
    fixture.fixture.write(CONDITIONS_REL, text)
    fixture.fixture.git("add", "-A")
    fixture.fixture.git("commit", "-q", "--no-gpg-sign", "--allow-empty", "-m", "conditions")


def make_marker_environment(directory: Path) -> Path:
    """Create a virtual environment whose site-packages holds the module `fixture_marker`."""
    subprocess.run([sys.executable, "-m", "venv", "--without-pip", str(directory)], check=True,
                   capture_output=True, env=scrubbed_environment(), timeout=WATCHDOG_SECONDS)
    python = directory / "bin" / "python"
    purelib = subprocess.run(
        [str(python), "-I", "-c", "import sysconfig; print(sysconfig.get_path('purelib'))"],
        check=True, capture_output=True, text=True, env=scrubbed_environment(), timeout=WATCHDOG_SECONDS,
    ).stdout.strip()
    Path(purelib, "fixture_marker.py").write_text("MARKER = True\n", encoding="utf-8")
    return python


class ConditionTest(unittest.TestCase):
    """Test conditions are read, validated and evaluated at start in the unit environment."""

    def test_conditions_are_evaluated_at_start_in_the_unit_environment(self) -> None:
        if runner_refuses_host():
            self.skipTest("All-tests runner refuses execution (exit 3, Linux is required)")
        fixture = RunFixture(self)
        fixture.validator()
        journal = fixture.markers / "journal"
        fixture.shell("first", f"printf 'unit\\n' >> {shlex.quote(str(journal))}\n")
        fixture.commit()
        absent = fixture.run("--report-dir", str(fixture.base / "absent"))
        self.assertEqual(absent.returncode, 0, absent.describe())
        self.assertEqual(raw_report(absent)["host"]["conditions"], {}, "without the conditions file the map is empty")

        marker_python = make_marker_environment(fixture.base / "marker-venv")
        home = fixture.base / "caller-home"
        home.mkdir()
        caller = caller_environment(fixture, home, ORCHESTRAIL_TEST_PYTHON=str(marker_python))
        probe = subprocess.run(["python3", "-c", "import fixture_marker"], env=caller, cwd=fixture.base,
                               stdin=subprocess.DEVNULL, capture_output=True, timeout=WATCHDOG_SECONDS)
        self.assertEqual(probe.returncode, 1, "the caller's python3 lacks the module")
        seen = lambda name: shlex.quote(str(fixture.markers / name))
        commit_conditions(fixture, conditions_text([
            condition("holds", ["bash", "-c", "exit 0"]),
            condition("fails", ["bash", "-c", "exit 1"]),
            condition("exits-two", ["bash", "-c", "exit 2"]),
            condition("marker-module", ["python3", "-c", "import fixture_marker"]),
            condition("tmpdir-git", ["bash", "-c",
                                     f"printf 'condition\\n' >> {shlex.quote(str(journal))}\n"
                                     f"printf 'TMPDIR=%s\\nPWD=%s\\nHOME=%s\\n' \"$TMPDIR\" \"$PWD\" \"$HOME\" "
                                     f"> {seen('inherit.env')}\n"
                                     "case \"$TMPDIR\" in *git*) exit 0;; esac\nexit 1\n"]),
            condition("private-home", ["bash", "-c",
                                       f"printf 'TMPDIR=%s\\nHOME=%s\\n' \"$TMPDIR\" \"$HOME\" > {seen('private.env')}\n"],
                      home="private"),
        ]))
        journal.unlink(missing_ok=True)
        report_dir = fixture.base / "git-run"
        result = fixture.run("--report-dir", str(report_dir), environment=caller)
        self.assertEqual(result.returncode, 0, result.describe())
        self.assertEqual(raw_report(result)["host"]["conditions"], {
            "holds": True, "fails": False, "exits-two": "unknown", "marker-module": True,
            "tmpdir-git": True, "private-home": True,
        })
        self.assertEqual(fixture.lines("journal"), ["condition", "unit"], "conditions are evaluated before any unit")
        inherit = read_assignments(fixture.markers / "inherit.env")
        private = read_assignments(fixture.markers / "private.env")
        for values in (inherit, private):
            self.assertTrue(is_inside(values["TMPDIR"], report_dir), values)
            self.assertFalse(os.path.lexists(values["TMPDIR"]), "a condition's temporary directory is removed")
        self.assertNotEqual(inherit["TMPDIR"], private["TMPDIR"], "each condition gets a fresh temporary directory")
        self.assertEqual(os.path.realpath(inherit["PWD"]), os.path.realpath(fixture.root))
        self.assertEqual(inherit["HOME"], str(home))
        self.assertTrue(is_inside(private["HOME"], report_dir), private)
        self.assertTrue(set(path.name for path in report_dir.iterdir()) <= RUN_LAYOUT,
                        sorted(path.name for path in report_dir.iterdir()))
        result.report()

    def test_a_condition_running_longer_than_ten_seconds_is_unknown_and_stopped(self) -> None:
        if runner_refuses_host():
            self.skipTest("All-tests runner refuses execution (exit 3, Linux is required)")
        fixture = RunFixture(self)
        fixture.validator()
        fixture.counter("only")
        fixture.commit()
        sleeper = fixture.program("sleeper.py", SLEEPER_PROGRAM)
        ready = fixture.markers / "hang.ready"
        commit_conditions(fixture, conditions_text([
            condition("hangs", ["bash", "-c",
                                f"{shlex.quote(sys.executable)} -I {shlex.quote(str(sleeper))} "
                                f"{shlex.quote(str(ready))} 600 &\nwait\n"]),
            condition("holds", ["bash", "-c", "exit 0"]),
        ]))
        result = fixture.run("--report-dir", str(fixture.base / "report"))
        self.assertEqual(result.returncode, 0, result.describe())
        report = raw_report(result)
        self.assertEqual(report["host"]["conditions"], {"hangs": "unknown", "holds": True})
        self.assertGreaterEqual(report["wall_seconds"], 10.0, "the condition had 10 s before it became unknown")
        self.assertTrue(ready.exists(), "the hanging condition started its child")
        self.assertIn(process_state(fixture.pid("hang.ready")), STOPPED_STATES, "the condition's processes are stopped")
        result.report()

    def test_an_invalid_conditions_file_is_a_configuration_error_before_any_unit(self) -> None:
        fixture = RunFixture(self)
        fixture.validator()
        fixture.counter("only")
        fixture.commit()
        good = condition("holds", ["bash", "-c", "exit 0"])

        def entry(**fields: Any) -> dict[str, Any]:
            value: dict[str, Any] = {"unit": "only", "identity": "only", "group": None, "condition": "holds",
                                     "max_extra_skips": 1}
            value.update(fields)
            return value

        cases: dict[str, tuple[str, str, str | None]] = {
            "invalid JSON": ("{", r"\$", None),
            "unknown top-level key": (conditions_text([good], unexpected=True), r"\$\.unexpected", "unknown-key"),
            "schema version 2": (conditions_text([good], schema_version=2), r"\$\.schema_version", None),
            "unknown definition key": (conditions_text([dict(good, unexpected=True)]),
                                       r"\$\.condition_definitions\[0\]\.unexpected", "unknown-key"),
            "name with a space": (conditions_text([dict(good, name="Bad name")]),
                                  r"\$\.condition_definitions\[0\]\.name", None),
            "duplicate name": (conditions_text([good, good]), r"\$\.condition_definitions\[1\]\.name", None),
            "empty argv": (conditions_text([dict(good, argv=[])]), r"\$\.condition_definitions\[0\]\.argv", None),
            "argv with a number": (conditions_text([dict(good, argv=["bash", 1])]),
                                   r"\$\.condition_definitions\[0\]\.argv\[1\]", None),
            "unknown home mode": (conditions_text([dict(good, home="shared")]),
                                  r"\$\.condition_definitions\[0\]\.home", None),
            "missing description": (conditions_text([{key: value for key, value in good.items()
                                                      if key != "description"}]),
                                    r"\$\.condition_definitions\[0\]\.description", None),
            "identity and group both set": (conditions_text([good], [entry(group="a group")]),
                                            r"\$\.conditional\[0\](?:\.(?:identity|group))?", None),
            "undefined condition": (conditions_text([good], [entry(condition="missing")]),
                                    r"\$\.conditional\[0\]\.condition", None),
            "negative extra skips": (conditions_text([good], [entry(max_extra_skips=-1)]),
                                     r"\$\.conditional\[0\]\.max_extra_skips", None),
            "unknown conditional key": (conditions_text([good], [entry(unexpected=True)]),
                                        r"\$\.conditional\[0\]\.unexpected", "unknown-key"),
        }
        for index, (name, (text, json_path, rule)) in enumerate(cases.items()):
            with self.subTest(case=name):
                commit_conditions(fixture, text)
                result = fixture.run("--report-dir", str(fixture.base / f"report-{index}"))
                self.assertEqual(result.returncode, 2, result.describe())
                pattern = re.compile(r"^ERROR: " + re.escape(CONDITIONS_REL) + ": " + json_path + ": "
                                     + (re.escape(rule) if rule else r"[a-z][a-z-]*") + r"(?:$|[: ])")
                self.assertTrue(any(pattern.match(line) for line in result.error_lines()),
                                f"no error line matches {pattern.pattern}\n{result.describe()}")
                self.assertEqual(fixture.counts(VALIDATOR_ID, "only"), {VALIDATOR_ID: 0, "only": 0})


# Static inventory fixtures. Every program creates a marker file in the fixture's marker
# directory when it is imported or run, so a marker after `--static-inventory` shows that
# the inventory executed a test source.
INVENTORY_KEYS = {"path", "identity", "skip_markers"}

INVENTORY_BASE = '''import pathlib
import unittest

pathlib.Path(@MARKERS@, "inventory-base.started").touch()


class Base(unittest.TestCase):
    def test_base_method(self):
        pass
'''

INVENTORY_SUITE = '''import importlib.util
import pathlib
import unittest
from unittest import mock

pathlib.Path(@MARKERS@, "inventory-suite.started").touch()
_SPEC = importlib.util.spec_from_file_location(
    "inventory_base", pathlib.Path(__file__).with_name("inventory_base.py"))
FIXTURE = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(FIXTURE)

requires_x = unittest.skipUnless(False, "x is unavailable")


class Plain(unittest.TestCase):
    def test_plain(self):
        self.assertTrue(True)

    @unittest.skip("not now")
    def test_skipped(self):
        pass

    @requires_x
    def test_requires_x(self):
        pass

    def test_skips_itself(self):
        self.skipTest("skipped at run time")

    @mock.patch.dict("os.environ", {"FIXTURE": "1"})
    def test_patched(self):
        pass

    def helper(self):
        pass

    test_assigned = test_plain


class Chained(Plain):
    def test_chained(self):
        pass


class Leaf(Chained):
    def test_leaf(self):
        pass


class Derived(FIXTURE.Base):
    def test_first(self):
        pass

    def test_second(self):
        pass


class Mixin:
    def test_from_mixin(self):
        pass


class Mixed(Mixin, unittest.TestCase):
    def test_mixed(self):
        pass


@unittest.skipIf(True, "the whole class is skipped")
class SkippedClass(unittest.TestCase):
    @unittest.expectedFailure
    def test_decorated_twice(self):
        pass

    def test_class_marker_only(self):
        pass


class Asynchronous(unittest.IsolatedAsyncioTestCase):
    async def test_awaits(self):
        pass


class Outer(unittest.TestCase):
    def test_outer(self):
        pass

    class Inner(unittest.TestCase):
        def test_inner(self):
            pass


def build():
    class Local(unittest.TestCase):
        def test_local(self):
            pass
    return Local


class NotATest:
    def test_ignored(self):
        pass


def test_module_function():
    pass


if __name__ == "__main__":
    unittest.main()
'''

INVENTORY_TOP_LEVEL = '''import pathlib
import unittest

pathlib.Path(@MARKERS@, "top-level.started").touch()


class TopLevel(unittest.TestCase):
    def test_top_level(self):
        pass


if __name__ == "__main__":
    unittest.main()
'''

# Two quoted unittest programs labelled PY; the first one's body holds a line that looks
# like another here-document, a quoted DATA here-document without `import unittest` lies
# between them, and an unquoted program follows them.
INVENTORY_PROGRAMS = '''#!/bin/bash
: > @MARKERS@/programs-sh.started
python3 - <<'PY'
import pathlib
import unittest

pathlib.Path(@MARKERS@, "programs-first.started").touch()
EMBEDDED = """
cat <<'PY'
"""


class First(unittest.TestCase):
    def test_one(self):
        pass


unittest.main()
PY
cat <<'DATA'
class Data(unittest.TestCase):
    def test_data(self):
        pass
DATA
python3 - "$@" <<'PY'
import pathlib
import unittest

pathlib.Path(@MARKERS@, "programs-second.started").touch()


class Second(unittest.TestCase):
    @unittest.skip("later")
    def test_two(self):
        pass

    def test_three(self):
        pass


unittest.main()
PY
python3 - <<PY
import unittest


class Unquoted(unittest.TestCase):
    def test_unquoted(self):
        pass


unittest.main()
PY
'''

INVENTORY_SHELL_CHECK = '''#!/bin/bash
: > @MARKERS@/shell-check.started
if [[ -n "${1:-}" ]]; then
  echo "class Shell(unittest.TestCase): def test_shell(self): pass"
fi
'''

INVENTORY_FIXTURE_DIRECTORY = '''import pathlib
import unittest

pathlib.Path(@MARKERS@, "fixture-directory.started").touch()


class FixtureOnly(unittest.TestCase):
    def test_fixture_only(self):
        pass
'''

# The inventory of the fixture tree: files in path order, entries in source order.
EXPECTED_FIXTURE_INVENTORY = [
    ("scripts/check-inventory.py", "scripts/check-inventory.py::Plain.test_plain", 0),
    ("scripts/check-inventory.py", "scripts/check-inventory.py::Plain.test_skipped", 1),
    ("scripts/check-inventory.py", "scripts/check-inventory.py::Plain.test_requires_x", 1),
    ("scripts/check-inventory.py", "scripts/check-inventory.py::Plain.test_skips_itself", 1),
    ("scripts/check-inventory.py", "scripts/check-inventory.py::Plain.test_patched", 0),
    ("scripts/check-inventory.py", "scripts/check-inventory.py::Chained.test_chained", 0),
    ("scripts/check-inventory.py", "scripts/check-inventory.py::Leaf.test_leaf", 0),
    ("scripts/check-inventory.py", "scripts/check-inventory.py::Derived.test_first", 0),
    ("scripts/check-inventory.py", "scripts/check-inventory.py::Derived.test_second", 0),
    ("scripts/check-inventory.py", "scripts/check-inventory.py::Mixed.test_mixed", 0),
    ("scripts/check-inventory.py", "scripts/check-inventory.py::SkippedClass.test_decorated_twice", 2),
    ("scripts/check-inventory.py", "scripts/check-inventory.py::SkippedClass.test_class_marker_only", 1),
    ("scripts/check-inventory.py", "scripts/check-inventory.py::Asynchronous.test_awaits", 0),
    ("scripts/check-inventory.py", "scripts/check-inventory.py::Outer.test_outer", 0),
    ("scripts/check-sample.py", "scripts/check-sample.py::SampleTest.test_sample", 0),
    ("tests/programs.sh", "tests/programs.sh#PY.1::First.test_one", 0),
    ("tests/programs.sh", "tests/programs.sh#PY.2::Second.test_two", 1),
    ("tests/programs.sh", "tests/programs.sh#PY.2::Second.test_three", 0),
    ("tests/suite.py", "tests/suite.py::TopLevel.test_top_level", 0),
]


def checkout_status(root: Path) -> str:
    """Return every untracked, ignored or changed path of the checkout at root."""
    return subprocess.run(
        [GIT, "status", "--porcelain=v1", "--ignored", "--untracked-files=all"], cwd=root,
        env=git_environment(), check=True, capture_output=True, text=True, timeout=WATCHDOG_SECONDS,
    ).stdout


def inventory_entries(test: unittest.TestCase,
                      result: subprocess.CompletedProcess[str]) -> list[tuple[str, str, int]]:
    """Parse a successful `--static-inventory` output into (path, identity, skip_markers)."""
    context = f"exit {result.returncode}\nstdout:\n{result.stdout[-4000:]}\nstderr:\n{result.stderr[-4000:]}"
    test.assertEqual(result.returncode, 0, context)
    try:
        document = json.loads(result.stdout)
    except json.JSONDecodeError as error:
        test.fail(f"the inventory is not valid JSON: {error}\n{context}")
    test.assertIsInstance(document, list, context)
    entries: list[tuple[str, str, int]] = []
    for entry in document:
        test.assertIsInstance(entry, dict, context)
        test.assertEqual(set(entry), INVENTORY_KEYS, f"entry {entry!r}")
        test.assertIsInstance(entry["path"], str, f"entry {entry!r}")
        test.assertIsInstance(entry["identity"], str, f"entry {entry!r}")
        test.assertTrue(is_integer(entry["skip_markers"]) and entry["skip_markers"] >= 0, f"entry {entry!r}")
        entries.append((entry["path"], entry["identity"], entry["skip_markers"]))
    return entries


class InventoryFixture(Fixture):
    """A committed fixture tree holding every source form the static inventory reads."""

    def __init__(self, test: unittest.TestCase) -> None:
        super().__init__(test)
        markers = repr(str(self.markers))
        sources = {
            "scripts/inventory_base.py": INVENTORY_BASE,
            "scripts/check-inventory.py": INVENTORY_SUITE,
            "scripts/check-shell.sh": INVENTORY_SHELL_CHECK,
            "tests/suite.py": INVENTORY_TOP_LEVEL,
            "tests/programs.sh": INVENTORY_PROGRAMS,
            "tests/fixtures/fixture_suite.py": INVENTORY_FIXTURE_DIRECTORY,
        }
        for relative, text in sources.items():
            self.write(relative, text.replace("@MARKERS@", markers))
        definition = base_definition()
        definition["units"].extend([
            fixture_unit("inventory-suite", "unittest", "scripts/check-inventory.py"),
            fixture_unit("shell-check", "check", "scripts/check-shell.sh"),
        ])
        self.write_definition(definition)
        self.commit()

    def commit(self) -> None:
        self.git("add", "-A")
        self.git("commit", "-q", "--no-gpg-sign", "-m", "inventory fixture")


class StaticInventoryTest(unittest.TestCase):
    """`--static-inventory` lists every test method from parsed sources without running any."""

    def test_fixture_methods_appear_in_identity_forms_with_here_document_labels_and_skip_markers(self) -> None:
        fixture = InventoryFixture(self)

        entries = inventory_entries(self, fixture.run("--static-inventory"))

        self.assertEqual(entries, EXPECTED_FIXTURE_INVENTORY)

    def test_inventory_runs_no_test_and_writes_nothing_in_the_checkout(self) -> None:
        fixture = InventoryFixture(self)
        before = checkout_status(fixture.root)

        inventory_entries(self, fixture.run("--static-inventory"))

        self.assertEqual(fixture.started_units(), [], "a test source was imported or run")
        self.assertEqual(checkout_status(fixture.root), before, "the checkout changed")
        self.assertEqual(sorted(fixture.root.rglob("__pycache__")), [], "bytecode was written")

    def test_bash_sources_are_not_parsed_and_cause_no_error(self) -> None:
        fixture = InventoryFixture(self)

        result = fixture.run("--static-inventory")
        entries = inventory_entries(self, result)

        bash_sources = {"scripts/validate-contracts.sh", "scripts/check-sample.sh", "scripts/check-shell.sh"}
        self.assertEqual([entry for entry in entries if entry[0] in bash_sources], [])
        self.assertNotIn("ERROR", result.stderr)

    def test_excluded_test_directories_are_absent(self) -> None:
        fixture = InventoryFixture(self)
        fixture.track("tests/golden/golden_suite.py", INVENTORY_FIXTURE_DIRECTORY.replace(
            "@MARKERS@", repr(str(fixture.markers))).replace("FixtureOnly", "GoldenOnly"))
        fixture.track("tests/expected/expected_suite.py", INVENTORY_FIXTURE_DIRECTORY.replace(
            "@MARKERS@", repr(str(fixture.markers))).replace("FixtureOnly", "ExpectedOnly"))
        fixture.commit()

        entries = inventory_entries(self, fixture.run("--static-inventory"))

        excluded = ("tests/fixtures/", "tests/golden/", "tests/expected/")
        self.assertEqual([entry for entry in entries if entry[0].startswith(excluded)], [])
        self.assertEqual([entry for entry in entries if "Only." in entry[1]], [])

    def test_inventory_takes_no_lock(self) -> None:
        fixture = InventoryFixture(self)
        (git_dir_of(fixture.root) / LOCK_NAME).mkdir()

        entries = inventory_entries(self, fixture.run("--static-inventory"))

        self.assertEqual(entries, EXPECTED_FIXTURE_INVENTORY)

    def test_a_syntax_error_in_a_scanned_file_names_the_file_and_fails(self) -> None:
        fixture = InventoryFixture(self)
        fixture.track("tests/broken.py", "import unittest\n\n\ndef broken(:\n    pass\n")
        fixture.commit()

        result = fixture.run("--static-inventory")

        context = f"exit {result.returncode}\nstdout:\n{result.stdout}\nstderr:\n{result.stderr}"
        self.assertNotEqual(result.returncode, 0, context)
        self.assertTrue(any(line.startswith("ERROR: ") and "tests/broken.py" in line
                            for line in result.stderr.splitlines()), context)
        self.assertNotIn("Traceback", result.stderr, context)
        self.assertEqual(result.stdout, "", context)
        self.assertEqual(fixture.started_units(), [])

    def test_help_names_the_static_inventory_option(self) -> None:
        fixture = Fixture(self)

        result = fixture.run("--help")

        self.assertEqual(result.returncode, 0, msg=f"stderr={result.stderr!r}")
        self.assertIn("--static-inventory", result.stdout)


class StaticInventoryRealTreeTest(unittest.TestCase):
    """`--static-inventory` over a copy of this checkout's tracked tree."""

    @classmethod
    def setUpClass(cls) -> None:
        directory = tempfile.TemporaryDirectory(prefix="run-tests-inventory-")
        cls.addClassCleanup(directory.cleanup)
        cls.root = Path(directory.name) / "checkout"
        cls.root.mkdir()
        listed = subprocess.run(
            [GIT, "ls-files", "-z"], cwd=SOURCE_ROOT, env=git_environment(), check=True,
            capture_output=True, timeout=WATCHDOG_SECONDS,
        ).stdout.decode("utf-8").split("\0")
        for relative in filter(None, listed):
            source = SOURCE_ROOT / relative
            if source.is_file():
                target = cls.root / relative
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(source, target)
        for arguments in (("init", "-q"), ("add", "-A", "-f")):
            subprocess.run([GIT, *arguments], cwd=cls.root, env=git_environment(), check=True,
                           stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, timeout=WATCHDOG_SECONDS)
        cls.before = checkout_status(cls.root)
        cls.result = subprocess.run(
            [BASH, LAUNCHER_REL, "--static-inventory"], cwd=cls.root, env=scrubbed_environment(),
            stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=WATCHDOG_SECONDS,
        )
        cls.after = checkout_status(cls.root)

    def entries(self) -> list[tuple[str, str, int]]:
        return inventory_entries(self, self.result)

    def test_every_unittest_unit_source_has_an_identity(self) -> None:
        definition = json.loads((self.root / DEFINITION_REL).read_text(encoding="utf-8"))
        entries = self.entries()

        for unit in definition["units"]:
            if unit["kind"] != "unittest":
                continue
            with self.subTest(unit=unit["id"]):
                source = unit["source"]
                self.assertTrue(any(path == source and identity.startswith(source + "::")
                                    for path, identity, _ in entries), f"no identity for {source}")

    def test_every_top_level_shell_suite_with_unittest_here_documents_has_identities(self) -> None:
        entries = self.entries()
        shell_suites = sorted(path.relative_to(self.root).as_posix()
                              for path in (self.root / "tests").glob("*.sh")
                              if "import unittest" in path.read_text(encoding="utf-8"))
        self.assertIn("tests/git-rails.sh", shell_suites)

        for suite in shell_suites:
            with self.subTest(suite=suite):
                self.assertTrue(any(path == suite and identity.startswith(suite + "#PY.1::")
                                    for path, identity, _ in entries), f"no here-document identity for {suite}")

    def test_known_methods_carry_their_skip_markers(self) -> None:
        markers = {identity: count for _, identity, count in self.entries()}

        expected = {
            "tests/git-rails.sh#PY.1::InvocationDetails.test_invocation_records_its_registered_project": 0,
            "tests/golden-runs.py::GoldenCaseTests.test_seed_open_tests_pass_before_any_workflow_edits": 1,
            "tests/golden-runs.py::GoldenManifestTests."
            "test_reference_checks_pass_in_an_unshared_network_namespace": 3,
            "scripts/check-finalization-safety.py::SafetyChecks."
            "test_bound_normal_local_deletion_is_allowed_and_entrypoint_agrees": 0,
        }
        for identity, count in expected.items():
            with self.subTest(identity=identity):
                self.assertEqual(markers.get(identity), count)

    def test_the_inventory_writes_nothing_in_the_checkout(self) -> None:
        self.entries()

        self.assertEqual(self.after, self.before, "the checkout changed")
        self.assertEqual(sorted(self.root.rglob("__pycache__")), [], "bytecode was written")


# Coverage baseline, comparison and history. A violation is printed by `--compare-coverage`
# as `<unit> <identity> <kind>`; a full run prints it as `COVERAGE <unit> <identity> <kind>`.

BASELINE_REL = "scripts/test-coverage-baseline.json"
SUITE_REL = "scripts/check-run-tests.py"
EVIDENCE_REL = "docs/evidence.md"
BASELINE_KEYS = {
    "schema_version", "revision", "interpreter_version", "units", "runtime", "validator_groups",
    "static", "environment", "approved_changes",
}
APPROVED_KEYS = ("unit", "identity", "kind", "replacements", "reason", "evidence", "approved_by",
                 "approved_on", "approval_reference")
UNRELATED_REVISION = "f" * 40
HYGIENE = "hygiene-patterns"
RELAXED_LINE = f"relaxed condition: {HYGIENE}"

# The compare fixture: base_definition's units plus a unittest unit with six tests, the
# validator unit `validator` with one acceptance group, and test conditions whose
# `hygiene-patterns` entries guard two identities and the group.
FIXTURE_VALIDATOR = "validator"
COVER_UNIT = "cover-suite"
COVER_REL = "scripts/check-cover.py"
GROUP = "group one"
SAMPLE_IDENTITY = "scripts/check-sample.py::SampleTest.test_sample"
COVER_SUITE = '''import unittest


class Cover(unittest.TestCase):
    def test_alpha(self):
        pass

    def test_beta(self):
        pass

    def test_gamma(self):
        pass

    def test_hygiene_one(self):
        pass

    def test_hygiene_two(self):
        pass

    @unittest.skip("skipped in the baseline")
    def test_marked(self):
        pass


if __name__ == "__main__":
    unittest.main()
'''


def cover_identity(method: str) -> str:
    return f"{COVER_REL}::Cover.{method}"


ALPHA = cover_identity("test_alpha")
BETA = cover_identity("test_beta")
GAMMA = cover_identity("test_gamma")
HYGIENE_ONE = cover_identity("test_hygiene_one")
HYGIENE_TWO = cover_identity("test_hygiene_two")
MARKED = cover_identity("test_marked")
COVER_UNITS = (FIXTURE_VALIDATOR, "sample-suite", "sample-check", COVER_UNIT)
BASELINE_RECORDS: tuple[tuple[str, str, str], ...] = (
    (FIXTURE_VALIDATOR, "first check#1", "pass"),
    (FIXTURE_VALIDATOR, f"{GROUP}#1", "pass"),
    (FIXTURE_VALIDATOR, "optional check#1", "skip"),
    ("sample-suite", SAMPLE_IDENTITY, "pass"),
    ("sample-check", "sample-check", "pass"),
    (COVER_UNIT, ALPHA, "pass"),
    (COVER_UNIT, BETA, "pass"),
    (COVER_UNIT, GAMMA, "pass"),
    (COVER_UNIT, HYGIENE_ONE, "pass"),
    (COVER_UNIT, HYGIENE_TWO, "pass"),
    (COVER_UNIT, MARKED, "skip"),
)
BASELINE_GROUP = {"name": GROUP, "inner_ran": 5, "inner_skipped": 1}


def without_method(text: str, method: str) -> str:
    """Remove a `def <method>(self): pass` block, which must exist, from a fixture source."""
    block = f"    def {method}(self):\n        pass\n\n"
    if block not in text:
        raise AssertionError(f"the fixture source holds no plain {method}")
    return text.replace(block, "")


def with_outcome(records: Iterable[tuple[str, str, str]], identity: str,
                 outcome: str) -> list[tuple[str, str, str]]:
    return [(unit, name, outcome if name == identity else value) for unit, name, value in records]


def without_identity(records: Iterable[tuple[str, str, str]], identity: str) -> list[tuple[str, str, str]]:
    return [record for record in records if record[1] != identity]


def group_with(**fields: Any) -> list[dict[str, Any]]:
    return [dict(BASELINE_GROUP, **fields)]


def conditional_entry(unit: str, *, identity: str | None = None, group: str | None = None,
                      condition_name: str = HYGIENE, max_extra_skips: int = 1) -> dict[str, Any]:
    return {"unit": unit, "identity": identity, "group": group, "condition": condition_name,
            "max_extra_skips": max_extra_skips}


def approved_change(unit: str, identity: str, kind: str, approved_by: str = "owner",
                    replacements: Iterable[str] = (), **fields: Any) -> dict[str, Any]:
    """Return a complete approved-change record; `fields` replace or add values."""
    record: dict[str, Any] = {
        "unit": unit, "identity": identity, "kind": kind, "replacements": list(replacements),
        "reason": f"fixture {kind} change", "evidence": EVIDENCE_REL, "approved_by": approved_by,
        "approved_on": "2026-12-03", "approval_reference": EVIDENCE_REL,
    }
    record.update(fields)
    return record


def dm4_violations(baseline: Any) -> list[str]:
    """Return every way a document departs from the coverage baseline schema, version 1."""
    problems: list[str] = []

    def need(condition: bool, message: str) -> None:
        if not condition:
            problems.append(message)

    if not isinstance(baseline, dict):
        return ["the baseline is not an object"]
    if set(baseline) != BASELINE_KEYS:
        return [f"baseline keys differ: {sorted(set(baseline) ^ BASELINE_KEYS)}"]
    need(is_integer(baseline["schema_version"]) and baseline["schema_version"] == 1, "schema_version is not 1")
    need(isinstance(baseline["revision"], str) and HEX_REVISION.fullmatch(baseline["revision"]) is not None,
         f"revision {baseline['revision']!r}")
    need(isinstance(baseline["interpreter_version"], str) and bool(baseline["interpreter_version"]),
         "interpreter_version")
    units = baseline["units"]
    need(isinstance(units, list) and all(isinstance(unit, str) for unit in units)
         and len(set(units)) == len(units), f"units {units!r}")
    runtime = baseline["runtime"]
    need(isinstance(runtime, list), "runtime is not an array")
    seen: set[tuple[str, str]] = set()
    for index, record in enumerate(runtime if isinstance(runtime, list) else []):
        where = f"runtime[{index}]"
        if not (isinstance(record, dict) and set(record) == {"unit", "identity", "outcome"}):
            problems.append(f"{where} is not a unit, identity and outcome")
            continue
        need(isinstance(record["unit"], str) and isinstance(record["identity"], str), f"{where} names")
        need(record["outcome"] in COVERAGE_OUTCOMES, f"{where}.outcome {record['outcome']!r}")
        need((record["unit"], record["identity"]) not in seen, f"{where} repeats an identity")
        seen.add((record["unit"], record["identity"]))
    groups = baseline["validator_groups"]
    need(isinstance(groups, list), "validator_groups is not an array")
    for index, group in enumerate(groups if isinstance(groups, list) else []):
        where = f"validator_groups[{index}]"
        if not (isinstance(group, dict) and set(group) == {"name", "inner_ran", "inner_skipped"}):
            problems.append(f"{where} is not a name and inner counts")
            continue
        need(isinstance(group["name"], str), f"{where}.name")
        need(all(group[key] is None or (is_integer(group[key]) and group[key] >= 0)
                 for key in ("inner_ran", "inner_skipped")), f"{where} counts")
    static = baseline["static"]
    need(isinstance(static, list), "static is not an array")
    for index, entry in enumerate(static if isinstance(static, list) else []):
        where = f"static[{index}]"
        if not (isinstance(entry, dict) and set(entry) == INVENTORY_KEYS):
            problems.append(f"{where} is not a path, identity and skip marker count")
            continue
        need(isinstance(entry["path"], str) and isinstance(entry["identity"], str), f"{where} names")
        need(is_integer(entry["skip_markers"]) and entry["skip_markers"] >= 0, f"{where}.skip_markers")
    environment = baseline["environment"]
    need(isinstance(environment, dict) and all(
        isinstance(name, str) and isinstance(value, bool) for name, value in environment.items()),
        f"environment {environment!r} holds a value other than true or false")
    approved = baseline["approved_changes"]
    need(isinstance(approved, list) and all(
        isinstance(record, dict) and set(record) == set(APPROVED_KEYS) for record in approved),
        "approved_changes")
    return problems


def fixture_host(conditions: dict[str, Any]) -> dict[str, Any]:
    """Return host facts of a quiet reference host with the given condition values."""
    return {
        "cpu_model": FIXTURE_CPU_MODEL, "usable_cpus": 8, "affinity_cpus": 8, "cgroup_cpu_limit": None,
        "mem_total_mib": 16000, "mem_available_mib": 8000, "loadavg_1m": 0.5, "kernel": "6.0.0-fixture",
        "other_suite_processes": 0, "other_suite_processes_during_run": 0, "reference": True,
        "quiet": True, "cold_start": False, "conditions": dict(conditions),
    }


def report_unit(unit_id: str) -> dict[str, Any]:
    return {
        "id": unit_id, "status": "pass", "exit_code": 0, "start_offset_seconds": 0.0,
        "duration_seconds": 0.1, "user_seconds": 0.05, "system_seconds": 0.01, "effective_slots": 1,
        "logs": [], "peak_tree_rss_mib": 10.0,
        "counts": {"ran": None, "skipped": None, "failures": None, "errors": None}, "shards": [],
    }


def coverage_report(head: str, units: Iterable[str], records: Iterable[tuple[str, str, str]],
                    groups: Iterable[dict[str, Any]], conditions: dict[str, Any], *,
                    interpreter_version: str = "3.12.16", jobs: int = 1,
                    jobs_source: str = "default") -> dict[str, Any]:
    """Return a complete report of a passing sequential full run with the given coverage."""
    return {
        "schema_version": 1, "run_id": str(uuid.uuid4()), "mode": "sequential", "selection": "full",
        "jobs": jobs, "jobs_source": jobs_source, "revision": {"head": head, "dirty_paths": []},
        "host": fixture_host(conditions),
        "interpreter": {"path": "/usr/bin/python3", "version": interpreter_version, "pytest_version": None},
        "tools": {"bash": "5.2.21", "git": "2.45.0"},
        "started_at": "2026-12-03T10:00:00.000Z", "ended_at": "2026-12-03T10:01:00.000Z",
        "wall_seconds": 60.0, "boottime_seconds": 60.0,
        "ceiling": {"limit_seconds": 900, "warning_seconds": 810, "verdict": "not-enforced",
                    "reason": "sequential-fallback"},
        "units": [report_unit(unit_id) for unit_id in units],
        "validator_groups": [
            {"ordinal": ordinal, "name": group["name"], "time_ms": 10, "inner_ran": group["inner_ran"],
             "inner_skipped": group["inner_skipped"]}
            for ordinal, group in enumerate(groups, start=1)
        ],
        "coverage": [{"unit": unit, "identity": identity, "outcome": outcome, "duration_seconds": 0.01}
                     for unit, identity, outcome in records],
        "coverage_comparison": None, "leaked_processes": 0, "exit_code": 0,
    }


def head_of(root: Path) -> str:
    return subprocess.run(
        [GIT, "rev-parse", "HEAD"], cwd=root, env=git_environment(), check=True,
        capture_output=True, text=True, timeout=WATCHDOG_SECONDS,
    ).stdout.strip()


def commit_all(fixture: Fixture, message: str) -> None:
    fixture.git("add", "-A")
    fixture.git("commit", "-q", "--no-gpg-sign", "--allow-empty", "-m", message)


def describe(result: subprocess.CompletedProcess[str]) -> str:
    return f"exit {result.returncode}\nstdout:\n{result.stdout[-4000:]}\nstderr:\n{result.stderr[-4000:]}"


def static_inventory_of(test: unittest.TestCase, fixture: Fixture) -> list[dict[str, Any]]:
    result = fixture.run("--static-inventory")
    test.assertEqual(result.returncode, 0, describe(result))
    return json.loads(result.stdout)


class CoverageFixture(Fixture):
    """A committed checkout for coverage comparisons with hand-written baselines and reports."""

    def __init__(self, test: unittest.TestCase) -> None:
        super().__init__(test)
        self.base = self.root.parent
        self.write(COVER_REL, COVER_SUITE)
        self.write(EVIDENCE_REL, "Fixture review record.\n")
        self.write(CONDITIONS_REL, conditions_text([condition(HYGIENE, ["bash", "-c", "exit 0"])], [
            conditional_entry(COVER_UNIT, identity=HYGIENE_ONE),
            conditional_entry(COVER_UNIT, identity=HYGIENE_TWO),
            conditional_entry(FIXTURE_VALIDATOR, group=GROUP, max_extra_skips=3),
        ]))
        definition = base_definition()
        definition["units"].append(fixture_unit(COVER_UNIT, "unittest", COVER_REL))
        self.write_definition(definition)
        commit_all(self, "coverage fixture")
        self.revision = head_of(self.root)
        self.static = static_inventory_of(test, self)
        self.serial = itertools.count(1)

    def baseline(self, approved: Iterable[dict[str, Any]] = (), **fields: Any) -> dict[str, Any]:
        document: dict[str, Any] = {
            "schema_version": 1, "revision": self.revision, "interpreter_version": "3.12.16",
            "units": list(COVER_UNITS),
            "runtime": [{"unit": unit, "identity": identity, "outcome": outcome}
                        for unit, identity, outcome in BASELINE_RECORDS],
            "validator_groups": [dict(BASELINE_GROUP)],
            "static": [dict(entry) for entry in self.static],
            "environment": {HYGIENE: True},
            "approved_changes": list(approved),
        }
        document.update(fields)
        return document

    def report(self, records: Iterable[tuple[str, str, str]] = BASELINE_RECORDS,
               groups: Iterable[dict[str, Any]] = (BASELINE_GROUP,),
               conditions: dict[str, Any] | None = None, units: Iterable[str] = COVER_UNITS,
               **settings: Any) -> dict[str, Any]:
        report = coverage_report(self.revision, units, records, groups,
                                 {HYGIENE: True} if conditions is None else conditions, **settings)
        problems = dm3_violations(report)
        if problems:
            raise AssertionError(f"the fixture report departs from its schema: {problems}")
        return report

    def save(self, name: str, document: Any) -> Path:
        path = self.base / f"{name}-{next(self.serial)}.json"
        path.write_text(json.dumps(document, indent=2) + "\n", encoding="utf-8")
        return path

    def compare(self, baseline: Any, report: Any) -> subprocess.CompletedProcess[str]:
        return self.run("--compare-coverage", str(self.save("baseline", baseline)), str(self.save("report", report)))


class CoverageAssertions(unittest.TestCase):
    """Checks shared by the comparison tests."""

    def assert_violations(self, result: subprocess.CompletedProcess[str],
                          expected: Iterable[tuple[str, str, str]]) -> None:
        """The comparison exits 1 with exactly the expected violation lines, or 0 without any."""
        lines = sorted(f"{unit} {identity} {kind}" for unit, identity, kind in expected)
        self.assertNotIn("unrecognized arguments", result.stderr, describe(result))
        self.assertEqual(result.returncode, 1 if lines else 0, describe(result))
        self.assertEqual(sorted(result.stdout.splitlines()), lines, describe(result))

    def assert_refused(self, result: subprocess.CompletedProcess[str], *names: str) -> None:
        """The command exits 2 with an `ERROR:` line naming each given name and prints nothing."""
        self.assertNotIn("unrecognized arguments", result.stderr, describe(result))
        self.assertEqual(result.returncode, 2, describe(result))
        errors = [line for line in result.stderr.splitlines() if line.startswith("ERROR: ")]
        self.assertTrue(errors, f"no ERROR line\n{describe(result)}")
        for name in names:
            self.assertTrue(any(name in line for line in errors), f"no ERROR line names {name}\n{describe(result)}")
        self.assertEqual(result.stdout, "", describe(result))


class BaselineCommandLineTest(unittest.TestCase):
    """The baseline and comparison options are part of the command line."""

    def test_help_names_the_baseline_and_comparison_options(self) -> None:
        result = Fixture(self).run("--help")

        self.assertEqual(result.returncode, 0, describe(result))
        for option in ("--compare-coverage", "--write-baseline", "--previous"):
            self.assertIn(option, result.stdout)

    def test_previous_without_write_baseline_is_a_usage_error(self) -> None:
        result = Fixture(self).run("--previous", "previous.json")

        self.assertEqual(result.returncode, 2, describe(result))
        self.assertNotIn("unrecognized arguments", result.stderr, describe(result))
        self.assertTrue(any(line.startswith("ERROR: ") and "--previous" in line
                            for line in result.stderr.splitlines()), describe(result))

    def test_the_baseline_commands_exclude_the_listing_commands(self) -> None:
        fixture = Fixture(self)
        for arguments in (("--list", "--compare-coverage", "a.json", "b.json"),
                          ("--static-inventory", "--write-baseline", "a.json", "b.json"),
                          ("--compare-coverage", "a.json", "b.json", "--write-baseline", "c.json", "d.json")):
            with self.subTest(arguments=arguments):
                result = fixture.run(*arguments)
                self.assertEqual(result.returncode, 2, describe(result))
                self.assertNotIn("unrecognized arguments", result.stderr, describe(result))


class CompareCoverageTest(CoverageAssertions):
    """`--compare-coverage` names each loss of coverage against the baseline by its kind."""

    def test_each_loss_prints_exactly_one_violation_of_its_kind(self) -> None:
        fixture = CoverageFixture(self)
        baseline = fixture.baseline()
        cases: dict[str, tuple[dict[str, Any], list[tuple[str, str, str]]]] = {
            "missing identity": ({"records": without_identity(BASELINE_RECORDS, ALPHA)},
                                 [(COVER_UNIT, ALPHA, "missing")]),
            "fail outcome": ({"records": with_outcome(BASELINE_RECORDS, BETA, "fail")},
                             [(COVER_UNIT, BETA, "not-pass")]),
            "error outcome": ({"records": with_outcome(BASELINE_RECORDS, BETA, "error")},
                              [(COVER_UNIT, BETA, "not-pass")]),
            "new skip": ({"records": with_outcome(BASELINE_RECORDS, GAMMA, "skip")},
                         [(COVER_UNIT, GAMMA, "newly-skipped")]),
            "unit absent": ({"units": [unit for unit in COVER_UNITS if unit != COVER_UNIT],
                             "records": [record for record in BASELINE_RECORDS if record[0] != COVER_UNIT]},
                            [(COVER_UNIT, COVER_UNIT, "unit-missing")]),
            "fewer run": ({"groups": group_with(inner_ran=4)}, [(FIXTURE_VALIDATOR, GROUP, "fewer-run")]),
            "more skipped": ({"groups": group_with(inner_skipped=2)}, [(FIXTURE_VALIDATOR, GROUP, "more-skipped")]),
            "counts unavailable": ({"groups": group_with(inner_ran=None, inner_skipped=None)},
                                   [(FIXTURE_VALIDATOR, GROUP, "counts-unavailable")]),
        }
        for name, (settings, expected) in cases.items():
            with self.subTest(case=name):
                self.assert_violations(fixture.compare(baseline, fixture.report(**settings)), expected)

        tree_cases = {
            "static method removed": (without_method(COVER_SUITE, "test_gamma"),
                                      [(COVER_UNIT, GAMMA, "static-missing")]),
            "extra skip marker": (COVER_SUITE.replace(
                "    def test_alpha(self):", "    @unittest.skip(\"extra\")\n    def test_alpha(self):"),
                [(COVER_UNIT, ALPHA, "more-skip-markers")]),
        }
        for name, (source, expected) in tree_cases.items():
            with self.subTest(case=name):
                fixture.write(COVER_REL, source)
                try:
                    self.assert_violations(fixture.compare(baseline, fixture.report()), expected)
                finally:
                    fixture.write(COVER_REL, COVER_SUITE)

    def test_reports_of_the_same_tests_have_no_violation(self) -> None:
        fixture = CoverageFixture(self)
        cases = {
            "one job given as an option, records in another order":
                (fixture.baseline(), fixture.report(records=list(reversed(BASELINE_RECORDS)), jobs=1,
                                                    jobs_source="option")),
            "report from another interpreter with equal conditions":
                (fixture.baseline(), fixture.report(interpreter_version="3.14.4")),
            "baseline revision that is not an ancestor":
                (fixture.baseline(revision=UNRELATED_REVISION), fixture.report()),
        }
        for name, (baseline, report) in cases.items():
            with self.subTest(case=name):
                result = fixture.compare(baseline, report)
                self.assert_violations(result, [])
                self.assertNotIn(RELAXED_LINE, result.stderr.splitlines())

    def test_a_differing_condition_relaxes_only_its_conditional_identities(self) -> None:
        fixture = CoverageFixture(self)
        baseline = fixture.baseline()
        skipped = with_outcome(with_outcome(BASELINE_RECORDS, HYGIENE_ONE, "skip"), HYGIENE_TWO, "skip")

        relaxed = fixture.compare(baseline, fixture.report(records=skipped, conditions={HYGIENE: False}))

        self.assert_violations(relaxed, [])
        self.assertIn(RELAXED_LINE, relaxed.stderr.splitlines(), describe(relaxed))
        with self.subTest(case="an unconditional identity skipped under the same difference"):
            self.assert_violations(
                fixture.compare(baseline, fixture.report(records=with_outcome(skipped, BETA, "skip"),
                                                         conditions={HYGIENE: False})),
                [(COVER_UNIT, BETA, "newly-skipped")])
        with self.subTest(case="a conditional identity that fails"):
            self.assert_violations(
                fixture.compare(baseline, fixture.report(records=with_outcome(skipped, HYGIENE_ONE, "fail"),
                                                         conditions={HYGIENE: False})),
                [(COVER_UNIT, HYGIENE_ONE, "not-pass")])

    def test_the_same_skips_with_equal_conditions_are_newly_skipped(self) -> None:
        fixture = CoverageFixture(self)
        skipped = with_outcome(with_outcome(BASELINE_RECORDS, HYGIENE_ONE, "skip"), HYGIENE_TWO, "skip")

        result = fixture.compare(fixture.baseline(), fixture.report(records=skipped, conditions={HYGIENE: True}))

        self.assert_violations(result, [(COVER_UNIT, HYGIENE_ONE, "newly-skipped"),
                                        (COVER_UNIT, HYGIENE_TWO, "newly-skipped")])
        self.assertNotIn(RELAXED_LINE, result.stderr.splitlines())

    def test_extra_group_skips_under_a_differing_condition_are_bounded_by_max_extra_skips(self) -> None:
        fixture = CoverageFixture(self)
        baseline = fixture.baseline()

        within = fixture.compare(baseline, fixture.report(groups=group_with(inner_skipped=4),
                                                          conditions={HYGIENE: False}))
        beyond = fixture.compare(baseline, fixture.report(groups=group_with(inner_skipped=5),
                                                          conditions={HYGIENE: False}))

        self.assert_violations(within, [])
        self.assert_violations(beyond, [(FIXTURE_VALIDATOR, GROUP, "more-skipped")])

    def test_an_unknown_condition_counts_as_differing(self) -> None:
        fixture = CoverageFixture(self)
        skipped = with_outcome(with_outcome(BASELINE_RECORDS, HYGIENE_ONE, "skip"), HYGIENE_TWO, "skip")

        result = fixture.compare(fixture.baseline(), fixture.report(
            records=skipped, groups=group_with(inner_skipped=4), conditions={HYGIENE: "unknown"}))

        self.assert_violations(result, [])
        self.assertIn(RELAXED_LINE, result.stderr.splitlines(), describe(result))

    def test_unreadable_or_invalid_input_exits_2_naming_the_file(self) -> None:
        fixture = CoverageFixture(self)
        report = fixture.save("report", fixture.report())
        baseline = fixture.save("baseline", fixture.baseline())
        duplicated = fixture.baseline()
        duplicated["runtime"].append(dict(duplicated["runtime"][0]))
        invalid_json = fixture.base / "invalid.json"
        invalid_json.write_text("{\n", encoding="utf-8")
        missing = fixture.base / "absent.json"
        cases = {
            "missing baseline": (missing, report, missing),
            "baseline that is not JSON": (invalid_json, report, invalid_json),
            "baseline with an unknown key": (fixture.save("baseline", fixture.baseline(unexpected=True)), report, None),
            "baseline of schema version 2": (fixture.save("baseline", fixture.baseline(schema_version=2)), report, None),
            "baseline environment with an unknown condition":
                (fixture.save("baseline", fixture.baseline(environment={HYGIENE: "unknown"})), report, None),
            "baseline repeating a runtime identity": (fixture.save("baseline", duplicated), report, None),
            "missing report": (baseline, missing, missing),
            "report that is not JSON": (baseline, invalid_json, invalid_json),
        }
        for name, (baseline_path, report_path, named) in cases.items():
            with self.subTest(case=name):
                result = fixture.run("--compare-coverage", str(baseline_path), str(report_path))
                self.assert_refused(result, str(named if named is not None else baseline_path))

    def test_the_comparison_takes_no_lock(self) -> None:
        fixture = CoverageFixture(self)
        (git_dir_of(fixture.root) / LOCK_NAME).mkdir()

        self.assert_violations(fixture.compare(fixture.baseline(), fixture.report()), [])


class ApprovedChangeTest(CoverageAssertions):
    """Approved changes are accepted only when complete and approved by the permitted approver."""

    def complete_changes(self) -> list[dict[str, Any]]:
        return [
            approved_change(COVER_UNIT, BETA, "reduced-scale", approved_by="independent-review"),
            approved_change(COVER_UNIT, cover_identity("test_retired"), "removed"),
        ]

    def test_a_record_lacking_any_field_exits_2_naming_its_index(self) -> None:
        fixture = CoverageFixture(self)
        report = fixture.report()
        for field in APPROVED_KEYS:
            with self.subTest(field=field):
                changes = self.complete_changes()
                del changes[1][field]
                self.assert_refused(fixture.compare(fixture.baseline(changes), report), "approved_changes[1]")

    def test_a_wrong_approver_or_an_invalid_value_exits_2_naming_its_index(self) -> None:
        fixture = CoverageFixture(self)
        (fixture.base / "outside.md").write_text("Outside the checkout.\n", encoding="utf-8")
        retired = cover_identity("test_retired")
        cases = {
            "removed by independent review": approved_change(COVER_UNIT, retired, "removed",
                                                             approved_by="independent-review"),
            "skipped by independent review": approved_change(COVER_UNIT, retired, "skipped",
                                                             approved_by="independent-review"),
            "count reduced by independent review": approved_change(FIXTURE_VALIDATOR, GROUP, "count-reduced",
                                                                   approved_by="independent-review"),
            "unit removed by independent review": approved_change("sample-check", "sample-check", "unit-removed",
                                                                  approved_by="independent-review"),
            "renamed by the owner": approved_change(COVER_UNIT, retired, "renamed", replacements=[ALPHA]),
            "clock injected by the owner": approved_change(COVER_UNIT, retired, "clock-injected",
                                                           replacements=[ALPHA]),
            "renamed without replacements": approved_change(COVER_UNIT, retired, "renamed",
                                                            approved_by="independent-review"),
            "clock injected without replacements": approved_change(COVER_UNIT, retired, "clock-injected",
                                                                   approved_by="independent-review"),
            "reduced scale with a missing evidence file": approved_change(
                COVER_UNIT, BETA, "reduced-scale", approved_by="independent-review", evidence="docs/absent.md"),
            "reduced scale with evidence outside the tree": approved_change(
                COVER_UNIT, BETA, "reduced-scale", approved_by="owner", evidence="../outside.md"),
            "approval date in another format": approved_change(COVER_UNIT, retired, "removed",
                                                               approved_on="03.12.2026"),
            "approval date that does not exist": approved_change(COVER_UNIT, retired, "removed",
                                                                 approved_on="2026-13-01"),
            "unknown kind": approved_change(COVER_UNIT, retired, "deleted"),
            "unknown approver": approved_change(COVER_UNIT, retired, "removed", approved_by="maintainer"),
            "empty approval reference": approved_change(COVER_UNIT, retired, "removed", approval_reference=""),
            "unknown field": approved_change(COVER_UNIT, retired, "removed", note="extra"),
        }
        report = fixture.report()
        for name, record in cases.items():
            with self.subTest(case=name):
                changes = self.complete_changes()
                changes[1] = record
                self.assert_refused(fixture.compare(fixture.baseline(changes), report), "approved_changes[1]")

    def test_a_complete_owner_removed_change_permits_the_matching_absence(self) -> None:
        fixture = CoverageFixture(self)
        fixture.write(COVER_REL, without_method(COVER_SUITE, "test_alpha"))
        report = fixture.report(records=without_identity(BASELINE_RECORDS, ALPHA))

        unapproved = fixture.compare(fixture.baseline(), report)
        approved = fixture.compare(fixture.baseline([approved_change(COVER_UNIT, ALPHA, "removed")]), report)

        self.assert_violations(unapproved, [(COVER_UNIT, ALPHA, "missing"), (COVER_UNIT, ALPHA, "static-missing")])
        self.assert_violations(approved, [])

    def test_a_complete_owner_skipped_change_permits_the_matching_skip(self) -> None:
        fixture = CoverageFixture(self)
        report = fixture.report(records=with_outcome(BASELINE_RECORDS, GAMMA, "skip"))

        approved = fixture.compare(fixture.baseline([approved_change(COVER_UNIT, GAMMA, "skipped")]), report)

        self.assert_violations(approved, [])

    def test_reduced_scale_changes_by_either_approver_are_accepted(self) -> None:
        fixture = CoverageFixture(self)
        changes = [
            approved_change(COVER_UNIT, BETA, "reduced-scale", approved_by="independent-review"),
            approved_change(COVER_UNIT, GAMMA, "reduced-scale", approved_by="owner"),
        ]

        self.assert_violations(fixture.compare(fixture.baseline(changes), fixture.report()), [])


class UnitMissingTest(CoverageAssertions):
    """A baseline unit missing from the test set is `unit-missing` unless its removal is approved."""

    def remove_sample_check(self, fixture: CoverageFixture) -> dict[str, Any]:
        definition = base_definition()
        definition["units"] = [unit for unit in definition["units"] if unit["id"] != "sample-check"]
        definition["units"].append(fixture_unit(COVER_UNIT, "unittest", COVER_REL))
        fixture.write_definition(definition)
        commit_all(fixture, "remove the sample check unit")
        return fixture.report(units=[unit for unit in COVER_UNITS if unit != "sample-check"],
                              records=[record for record in BASELINE_RECORDS if record[0] != "sample-check"])

    def test_a_unit_removed_from_the_test_set_is_unit_missing(self) -> None:
        fixture = CoverageFixture(self)
        report = self.remove_sample_check(fixture)

        self.assert_violations(fixture.compare(fixture.baseline(), report),
                               [("sample-check", "sample-check", "unit-missing")])

    def test_a_complete_unit_removed_change_permits_the_missing_unit(self) -> None:
        fixture = CoverageFixture(self)
        report = self.remove_sample_check(fixture)
        change = approved_change("sample-check", "sample-check", "unit-removed")

        self.assert_violations(fixture.compare(fixture.baseline([change]), report), [])


BASELINE_SUITE = '''import unittest


class Baseline(unittest.TestCase):
    def test_kept(self):
        pass

    @unittest.skip("skipped on purpose")
    def test_skipped(self):
        pass


if __name__ == "__main__":
    unittest.main()
'''


def baseline_validator(markers: Path) -> str:
    """Return a validator stub with two results and one acceptance group of 5 tests, 1 skipped."""
    return validator_program(
        markers, records=r"PASS\tfirst check\0PASS\tgroup one\0",
        stdout="[PASS] first check\n  time_ms=3\n[PASS] group one\n  time_ms=40",
        index=r"01\tgroup one\n", groups={"01.log": "Ran 5 tests in 0.010s\n\nOK (skipped=1)\n"},
    )


def kept_report(test: unittest.TestCase, fixture: RunFixture, name: str, *arguments: str) -> Path:
    """Run the fixture with a kept report directory, require exit 0 and return the report path."""
    result = fixture.run("--report-dir", str(fixture.base / name), *arguments)
    test.assertEqual(result.returncode, 0, result.describe())
    result.report()
    return result.report_path()


class WriteBaselineTest(CoverageAssertions):
    """`--write-baseline` writes a baseline only from a passing full report of the clean HEAD."""

    def make_fixture(self) -> tuple[RunFixture, str]:
        fixture = RunFixture(self)
        fixture.validator(baseline_validator(fixture.markers))
        source = fixture.python("suite", BASELINE_SUITE)
        fixture.counter("check")
        fixture.commit()
        commit_conditions(fixture, conditions_text([
            condition("holds", ["bash", "-c", "exit 0"]),
            condition("fails", ["bash", "-c", "exit 1"]),
        ]))
        return fixture, source

    def test_a_passing_report_of_the_clean_head_becomes_a_valid_baseline(self) -> None:
        if runner_refuses_host():
            self.skipTest("All-tests runner refuses execution (exit 3, Linux is required)")
        fixture, source = self.make_fixture()
        report_path = kept_report(self, fixture, "report")
        report = json.loads(report_path.read_text(encoding="utf-8"))
        before = checkout_status(fixture.root)
        lock = git_dir_of(fixture.root) / LOCK_NAME
        lock.unlink(missing_ok=True)
        lock.mkdir()
        output = fixture.base / "baseline.json"

        written = fixture.run("--write-baseline", str(report_path), str(output))

        self.assertEqual(written.returncode, 0, written.describe())
        self.assertTrue(output.is_file(), written.describe())
        baseline = json.loads(output.read_text(encoding="utf-8"))
        self.assertEqual(dm4_violations(baseline), [])
        self.assertEqual(baseline["revision"], fixture.head())
        self.assertEqual(baseline["revision"], report["revision"]["head"])
        self.assertEqual(baseline["interpreter_version"], report["interpreter"]["version"])
        self.assertEqual(baseline["units"], [unit["id"] for unit in report["units"]])
        self.assertEqual(baseline["runtime"], [
            {"unit": VALIDATOR_ID, "identity": "first check#1", "outcome": "pass"},
            {"unit": VALIDATOR_ID, "identity": "group one#1", "outcome": "pass"},
            {"unit": "suite", "identity": f"{source}::Baseline.test_kept", "outcome": "pass"},
            {"unit": "suite", "identity": f"{source}::Baseline.test_skipped", "outcome": "skip"},
            {"unit": "check", "identity": "check", "outcome": "pass"},
        ])
        self.assertEqual(baseline["runtime"], [
            {"unit": record["unit"], "identity": record["identity"], "outcome": record["outcome"]}
            for record in report["coverage"]])
        self.assertEqual(baseline["validator_groups"], [{"name": "group one", "inner_ran": 5, "inner_skipped": 1}])
        self.assertEqual(baseline["environment"], {"holds": True, "fails": False})
        self.assertEqual(baseline["environment"], report["host"]["conditions"])
        self.assertEqual(baseline["static"], static_inventory_of(self, fixture.fixture))
        self.assertEqual(baseline["approved_changes"], [])
        self.assertEqual(checkout_status(fixture.root), before, "writing a baseline changed the checkout")

    def test_each_refusal_exits_2_and_writes_nothing(self) -> None:
        if runner_refuses_host():
            self.skipTest("All-tests runner refuses execution (exit 3, Linux is required)")
        fixture, _source = self.make_fixture()
        report_path = kept_report(self, fixture, "report")
        report = json.loads(report_path.read_text(encoding="utf-8"))
        serial = itertools.count(1)

        def refused(source: Path, case: str) -> None:
            output = fixture.base / f"refused-{next(serial)}.json"
            with self.subTest(case=case):
                result = fixture.run("--write-baseline", str(source), str(output))
                self.assert_refused(result)
                self.assertFalse(output.exists(), f"a refused baseline was written\n{describe(result)}")

        def mutated(name: str, change: Callable[[dict[str, Any]], None]) -> Path:
            document = json.loads(json.dumps(report))
            change(document)
            path = fixture.base / f"{name}.json"
            path.write_text(json.dumps(document, indent=2) + "\n", encoding="utf-8")
            return path

        def failing_unit(document: dict[str, Any]) -> None:
            document["units"][1].update(status="fail", exit_code=1)
            document["exit_code"] = 1

        refused(mutated("failing-unit", failing_unit), "a unit that did not pass")
        refused(mutated("unknown-condition", lambda document: document["host"]["conditions"].update(holds="unknown")),
                "an unknown condition")
        refused(mutated("missing-condition", lambda document: document["host"]["conditions"].pop("fails")),
                "a condition missing from the report")
        refused(kept_report(self, fixture, "partial", "--only", "suite"), "a partial selection")

        scratch = fixture.root / "scratch.txt"
        scratch.write_text("scratch\n", encoding="utf-8")
        dirty_report = kept_report(self, fixture, "dirty-run")
        scratch.unlink()
        refused(dirty_report, "a report of a dirty tree")

        existing = fixture.base / "existing.json"
        existing.write_text("keep\n", encoding="utf-8")
        with self.subTest(case="an existing output"):
            result = fixture.run("--write-baseline", str(report_path), str(existing))
            self.assert_refused(result)
            self.assertEqual(existing.read_text(encoding="utf-8"), "keep\n")

        edited = fixture.root / "scripts/check-check.sh"
        original = edited.read_text(encoding="utf-8")
        edited.write_text(original + "# edited\n", encoding="utf-8")
        try:
            refused(report_path, "a dirty tree")
        finally:
            edited.write_text(original, encoding="utf-8")

        commit_all(fixture.fixture, "a later revision")
        refused(report_path, "a report of another revision")


TURNED_SUITE = '''import unittest


class Turned(unittest.TestCase):
    def test_kept(self):
        pass

    def test_turned(self):
        pass


if __name__ == "__main__":
    unittest.main()
'''


class AutomaticComparisonTest(unittest.TestCase):
    """A full run compares its coverage with the committed baseline and exits 6 on a violation."""

    def make_fixture(self, condition_argv: list[str], conditional: list[dict[str, Any]] | None = None,
                     suite: str = TURNED_SUITE) -> tuple[RunFixture, str]:
        fixture = RunFixture(self)
        fixture.validator()
        source = fixture.python("suite", suite)
        fixture.counter("check")
        fixture.commit()
        commit_conditions(fixture, conditions_text([condition(HYGIENE, condition_argv)], conditional))
        return fixture, source

    def commit_baseline(self, fixture: RunFixture) -> str:
        """Write the baseline from a kept report of HEAD into the checkout, commit it and return its revision."""
        report_path = kept_report(self, fixture, "baseline-run")
        revision = fixture.head()
        written = fixture.run("--write-baseline", str(report_path), str(fixture.root / BASELINE_REL))
        self.assertEqual(written.returncode, 0, written.describe())
        commit_all(fixture.fixture, "coverage baseline")
        return revision

    def test_a_full_run_compares_with_the_committed_baseline_and_a_partial_run_does_not(self) -> None:
        if runner_refuses_host():
            self.skipTest("All-tests runner refuses execution (exit 3, Linux is required)")
        fixture, source = self.make_fixture(["bash", "-c", "exit 0"])
        revision = self.commit_baseline(fixture)

        clean = fixture.run("--report-dir", str(fixture.base / "clean"))
        self.assertEqual(clean.returncode, 0, clean.describe())
        self.assertEqual(clean.report()["coverage_comparison"],
                         {"baseline_revision": revision, "relaxed_conditions": [], "violations": []})
        self.assertEqual(clean.output().summary.get("violations"), "0", clean.describe())
        self.assertEqual(clean.output().coverage, [])

        fixture.fixture.write(source, TURNED_SUITE.replace(
            "    def test_turned(self):\n        pass\n",
            "    def test_turned(self):\n        raise unittest.SkipTest(\"turned into a skip\")\n"))
        commit_all(fixture.fixture, "turn a test into a skip")
        identity = f"{source}::Turned.test_turned"

        skipped = fixture.run()
        self.assertEqual(skipped.returncode, 6, skipped.describe())
        output = skipped.output()
        self.assertEqual(output.coverage, [f"COVERAGE suite {identity} newly-skipped"])
        self.assertEqual(output.summary.get("violations"), "1", skipped.describe())
        self.assertTrue(skipped.report_path().is_file(), "a run with a coverage violation keeps its run directory")
        self.assertEqual(skipped.report()["coverage_comparison"], {
            "baseline_revision": revision, "relaxed_conditions": [],
            "violations": [{"unit": "suite", "identity": identity, "kind": "newly-skipped"}],
        })

        partial = fixture.run("--only", "suite", "--report-dir", str(fixture.base / "partial"))
        self.assertEqual(partial.returncode, 0, partial.describe())
        self.assertIsNone(partial.report()["coverage_comparison"])
        self.assertEqual(partial.output().summary.get("not_compared"), "not compared", partial.describe())
        self.assertEqual(partial.output().coverage, [])

    def test_a_differing_condition_is_listed_in_the_reports_relaxed_conditions(self) -> None:
        if runner_refuses_host():
            self.skipTest("All-tests runner refuses execution (exit 3, Linux is required)")
        patterns = Path(tempfile.mkdtemp(prefix="run-tests-patterns-")) / "patterns.txt"
        self.addCleanup(shutil.rmtree, patterns.parent, True)
        patterns.write_text("pattern\n", encoding="utf-8")
        suite = (
            "import os\nimport unittest\n\n\n"
            "class Guarded(unittest.TestCase):\n"
            f"    @unittest.skipUnless(os.path.exists({str(patterns)!r}), \"no hygiene patterns\")\n"
            "    def test_guarded(self):\n"
            "        pass\n\n"
            "    def test_plain(self):\n"
            "        pass\n\n\n"
            "if __name__ == \"__main__\":\n"
            "    unittest.main()\n"
        )
        identity = "scripts/check-suite.py::Guarded.test_guarded"
        fixture, source = self.make_fixture(["bash", "-c", f"test -e {shlex.quote(str(patterns))}"],
                                            [conditional_entry("suite", identity=identity)], suite)
        self.assertEqual(f"{source}::Guarded.test_guarded", identity)
        revision = self.commit_baseline(fixture)
        patterns.unlink()

        result = fixture.run("--report-dir", str(fixture.base / "relaxed"))

        self.assertEqual(result.returncode, 0, result.describe())
        report = result.report()
        self.assertEqual(report["host"]["conditions"], {HYGIENE: False})
        self.assertIn(("suite", identity, "skip"), coverage_of(report))
        self.assertEqual(report["coverage_comparison"],
                         {"baseline_revision": revision, "relaxed_conditions": [HYGIENE], "violations": []})
        self.assertEqual(result.output().coverage, [])


HISTORY_SUITE = '''import unittest


class History(unittest.TestCase):
    def test_a(self):
        pass

    def test_b(self):
        pass


if __name__ == "__main__":
    unittest.main()
'''
HISTORY_UNIT = "history"
HISTORY_REL = "scripts/check-history.py"
HISTORY_GROUP = "history acceptance group"


def history_identity(method: str) -> str:
    return f"{HISTORY_REL}::History.{method}"


TEST_A = history_identity("test_a")
TEST_B = history_identity("test_b")
TEST_C = history_identity("test_c")
TEST_D = history_identity("test_d")
REMOVED_D = approved_change(HISTORY_UNIT, TEST_D, "removed")


class PreviousBaselineTest(unittest.TestCase):
    """`--write-baseline --previous` refuses a baseline that silently loses a test or a pass."""

    def test_a_regenerated_baseline_keeps_every_test_and_pass_unless_a_change_approves_it(self) -> None:
        if runner_refuses_host():
            self.skipTest("All-tests runner refuses execution (exit 3, Linux is required)")
        fixture = RunFixture(self)
        fixture.validator()
        source = fixture.python(HISTORY_UNIT, HISTORY_SUITE)
        self.assertEqual(source, HISTORY_REL)
        fixture.fixture.write(EVIDENCE_REL, "Fixture review record.\n")
        fixture.commit()
        commit_conditions(fixture, conditions_text([condition("holds", ["bash", "-c", "exit 0"])]))
        first = fixture.base / "first.json"
        written = fixture.run("--write-baseline", str(kept_report(self, fixture, "first-run")), str(first))
        self.assertEqual(written.returncode, 0, written.describe())
        previous = json.loads(first.read_text(encoding="utf-8"))
        skip_approved = dict(previous, approved_changes=previous["approved_changes"]
                             + [approved_change(HISTORY_UNIT, TEST_A, "skipped")])
        removal_approved = dict(previous, approved_changes=previous["approved_changes"]
                                + [approved_change(HISTORY_UNIT, TEST_B, "removed")])
        saved: dict[str, Path] = {}
        for name, document in (("skip-approved", skip_approved), ("removal-approved", removal_approved)):
            saved[name] = fixture.base / f"{name}.json"
            saved[name].write_text(json.dumps(document, indent=2) + "\n", encoding="utf-8")

        def regenerate(report: Path, name: str, previous_path: Path) -> tuple[RunResult, Path]:
            output = fixture.base / f"{name}.json"
            return fixture.run("--write-baseline", str(report), str(output), "--previous", str(previous_path)), output

        fixture.fixture.write(source, HISTORY_SUITE.replace(
            "    def test_a(self):\n        pass\n",
            "    def test_a(self):\n        raise unittest.SkipTest(\"now skipped\")\n"))
        commit_all(fixture.fixture, "skip test a")
        skip_report = kept_report(self, fixture, "skip-run")
        with self.subTest(case="a pass recorded as skip"):
            refused, output = regenerate(skip_report, "skip-refused", first)
            self.assertEqual(refused.returncode, 1, refused.describe())
            self.assertNotIn("unrecognized arguments", refused.stderr)
            self.assertIn(TEST_A, refused.stderr)
            self.assertNotIn(TEST_B, refused.stderr)
            self.assertFalse(output.exists(), "a refused baseline was written")
        with self.subTest(case="a pass recorded as skip with an owner-approved skip"):
            accepted, output = regenerate(skip_report, "skip-accepted", saved["skip-approved"])
            self.assertEqual(accepted.returncode, 0, accepted.describe())
            self.assertEqual(json.loads(output.read_text(encoding="utf-8"))["approved_changes"],
                             skip_approved["approved_changes"])

        fixture.fixture.write(source, without_method(HISTORY_SUITE, "test_b"))
        commit_all(fixture.fixture, "drop test b")
        drop_report = kept_report(self, fixture, "drop-run")
        with self.subTest(case="a test dropped silently"):
            refused, output = regenerate(drop_report, "drop-refused", first)
            self.assertEqual(refused.returncode, 1, refused.describe())
            self.assertNotIn("unrecognized arguments", refused.stderr)
            self.assertIn(TEST_B, refused.stderr)
            self.assertNotIn(TEST_A, refused.stderr)
            self.assertFalse(output.exists(), "a refused baseline was written")
        with self.subTest(case="a test dropped with an owner-approved removal"):
            accepted, output = regenerate(drop_report, "drop-accepted", saved["removal-approved"])
            self.assertEqual(accepted.returncode, 0, accepted.describe())
            baseline = json.loads(output.read_text(encoding="utf-8"))
            self.assertEqual(dm4_violations(baseline), [])
            self.assertEqual(baseline["approved_changes"], removal_approved["approved_changes"])
            self.assertNotIn(TEST_B, [record["identity"] for record in baseline["runtime"]])
            self.assertNotIn(TEST_B, [entry["identity"] for entry in baseline["static"]])


def history_version(tests: Iterable[str] = ("test_a", "test_b"), *, outcomes: dict[str, str] | None = None,
                    inner_ran: int = 5, inner_skipped: int = 1, skip_markers: dict[str, int] | None = None,
                    environment: dict[str, bool] | None = None,
                    approved: Iterable[dict[str, Any]] = (REMOVED_D,)) -> dict[str, Any]:
    """Return one committed baseline version of the history fixture."""
    names = list(tests)
    return {
        "schema_version": 1, "revision": "0123456789abcdef" * 2 + "01234567",
        "interpreter_version": "3.12.16", "units": [FIXTURE_VALIDATOR, HISTORY_UNIT],
        "runtime": [{"unit": HISTORY_UNIT, "identity": history_identity(name),
                     "outcome": (outcomes or {}).get(name, "pass")} for name in names],
        "validator_groups": [{"name": HISTORY_GROUP, "inner_ran": inner_ran, "inner_skipped": inner_skipped}],
        "static": [{"path": HISTORY_REL, "identity": history_identity(name),
                    "skip_markers": (skip_markers or {}).get(name, 0)} for name in names],
        "environment": {"holds": True} if environment is None else environment,
        "approved_changes": list(approved),
    }


class HistoryFixture(Fixture):
    """A repository holding a copy of this suite; each version of the baseline is one commit."""

    def __init__(self, test: unittest.TestCase) -> None:
        super().__init__(test)
        self.test = test
        self.base = self.root.parent
        shutil.copy2(SOURCE_ROOT / SUITE_REL, self.root / SUITE_REL)
        shutil.copy2(SOURCE_ROOT / INTERPRETERS_REL, self.root / INTERPRETERS_REL)
        self.write(HISTORY_REL, HISTORY_SUITE)
        self.write(EVIDENCE_REL, "Fixture review record.\n")
        commit_all(self, "history fixture")

    def commit_versions(self, *versions: dict[str, Any]) -> None:
        for number, version in enumerate(versions, start=1):
            self.write(BASELINE_REL, json.dumps(version, indent=2) + "\n")
            commit_all(self, f"coverage baseline version {number}")

    def check(self, root: Path | None = None) -> subprocess.CompletedProcess[str]:
        """Run this suite's history check from the copy inside the checkout at root."""
        return subprocess.run(
            [sys.executable, "-I", SUITE_REL, "BaselineHistoryTest"], cwd=root or self.root,
            env=git_environment(), stdin=subprocess.DEVNULL, capture_output=True, text=True,
            timeout=WATCHDOG_SECONDS,
        )


class BaselineHistoryFixtureTest(unittest.TestCase):
    """The history check fails naming every coverage item a later baseline version lost."""

    def assert_fails_naming(self, result: subprocess.CompletedProcess[str], named: Iterable[str],
                            unnamed: Iterable[str] = ()) -> None:
        self.assertEqual(result.returncode, 1, describe(result))
        for name in named:
            self.assertIn(name, result.stderr, f"the failure does not name {name}\n{describe(result)}")
        for name in unnamed:
            self.assertNotIn(name, result.stderr, f"the failure names {name}\n{describe(result)}")

    def assert_passes(self, result: subprocess.CompletedProcess[str]) -> None:
        self.assertEqual(result.returncode, 0, describe(result))
        self.assertRegex(result.stderr, r"\bOK\b", describe(result))

    def test_a_test_dropped_silently_is_named(self) -> None:
        fixture = HistoryFixture(self)
        fixture.commit_versions(history_version(), history_version(("test_a",)))

        self.assert_fails_naming(fixture.check(), [TEST_B], [TEST_A])

    def test_a_dropped_approved_change_is_named(self) -> None:
        fixture = HistoryFixture(self)
        fixture.commit_versions(history_version(), history_version(approved=()))

        self.assert_fails_naming(fixture.check(), [TEST_D], [TEST_A, TEST_B])

    def test_a_test_and_a_count_lost_after_a_later_version_are_named(self) -> None:
        fixture = HistoryFixture(self)
        fixture.commit_versions(history_version(), history_version(("test_a", "test_b", "test_c"), inner_ran=6),
                                history_version())

        self.assert_fails_naming(fixture.check(), [TEST_C, HISTORY_GROUP], [TEST_A, TEST_B])

    def test_a_skip_after_a_pass_is_named_unless_an_owner_approved_it(self) -> None:
        unapproved = HistoryFixture(self)
        unapproved.commit_versions(history_version(), history_version(outcomes={"test_a": "skip"}))
        approved = HistoryFixture(self)
        approved.commit_versions(history_version(), history_version(
            outcomes={"test_a": "skip"}, approved=(REMOVED_D, approved_change(HISTORY_UNIT, TEST_A, "skipped"))))

        self.assert_fails_naming(unapproved.check(), [TEST_A], [TEST_B])
        self.assert_passes(approved.check())

    def test_a_removal_with_a_complete_owner_approved_change_passes(self) -> None:
        fixture = HistoryFixture(self)
        fixture.commit_versions(history_version(), history_version(
            ("test_a",), approved=(REMOVED_D, approved_change(HISTORY_UNIT, TEST_B, "removed"))))

        self.assert_passes(fixture.check())

    def test_higher_skip_counts_and_skip_markers_are_named(self) -> None:
        skipped = HistoryFixture(self)
        skipped.commit_versions(history_version(), history_version(inner_skipped=2))
        marked = HistoryFixture(self)
        marked.commit_versions(history_version(), history_version(skip_markers={"test_a": 1}))

        self.assert_fails_naming(skipped.check(), [HISTORY_GROUP], [TEST_A, TEST_B])
        self.assert_fails_naming(marked.check(), [TEST_A], [TEST_B])

    def test_skips_are_compared_only_with_versions_of_the_same_environment(self) -> None:
        fixture = HistoryFixture(self)
        fixture.commit_versions(history_version(), history_version(
            outcomes={"test_a": "skip"}, inner_skipped=3, environment={"holds": False}))

        self.assert_passes(fixture.check())

    def test_without_git_history_the_check_fails_with_history_unavailable(self) -> None:
        fixture = HistoryFixture(self)
        fixture.commit_versions(history_version())
        copy = fixture.base / "copy-without-history"
        shutil.copytree(fixture.root, copy, ignore=shutil.ignore_patterns(".git"))

        result = fixture.check(copy)

        self.assertEqual(result.returncode, 1, describe(result))
        self.assertIn("baseline history unavailable", result.stderr, describe(result))

    def test_without_a_committed_baseline_the_check_passes(self) -> None:
        fixture = HistoryFixture(self)

        self.assert_passes(fixture.check())


RENAMED_ALPHA = cover_identity("test_alpha_renamed")
TEST_E = history_identity("test_e")


def current_branch(root: Path) -> str:
    return subprocess.run(
        [GIT, "rev-parse", "--abbrev-ref", "HEAD"], cwd=root, env=git_environment(), check=True,
        capture_output=True, text=True, timeout=WATCHDOG_SECONDS,
    ).stdout.strip()


class ReplacementAndRemovalTest(CoverageAssertions):
    """Renames need passing replacements; a removed unit takes its static identities with it."""

    def test_a_rename_is_satisfied_only_by_passing_replacements_without_more_skip_markers(self) -> None:
        fixture = CoverageFixture(self)
        renamed_source = COVER_SUITE.replace("    def test_alpha(self):", "    def test_alpha_renamed(self):")
        fixture.write(COVER_REL, renamed_source)
        records = [(unit, RENAMED_ALPHA if identity == ALPHA else identity, outcome)
                   for unit, identity, outcome in BASELINE_RECORDS]
        for kind in ("renamed", "clock-injected"):
            baseline = fixture.baseline([approved_change(COVER_UNIT, ALPHA, kind, approved_by="independent-review",
                                                         replacements=[RENAMED_ALPHA])])
            with self.subTest(kind=kind, case="a passing replacement"):
                fixture.write(COVER_REL, renamed_source)
                self.assert_violations(fixture.compare(baseline, fixture.report(records=records)), [])
            with self.subTest(kind=kind, case="a skipped replacement"):
                self.assert_violations(
                    fixture.compare(baseline, fixture.report(records=with_outcome(records, RENAMED_ALPHA, "skip"))),
                    [(COVER_UNIT, ALPHA, "missing")])
            with self.subTest(kind=kind, case="a replacement with a skip marker"):
                fixture.write(COVER_REL, renamed_source.replace(
                    "    def test_alpha_renamed(self):",
                    "    @unittest.skip(\"extra\")\n    def test_alpha_renamed(self):"))
                try:
                    self.assert_violations(fixture.compare(baseline, fixture.report(records=records)),
                                           [(COVER_UNIT, ALPHA, "static-missing")])
                finally:
                    fixture.write(COVER_REL, renamed_source)

    def test_a_removed_unit_takes_the_static_identities_of_its_deleted_source_with_it(self) -> None:
        fixture = CoverageFixture(self)
        fixture.write_definition(base_definition())
        (fixture.root / COVER_REL).unlink()
        commit_all(fixture, "remove the cover suite")
        report = fixture.report(units=[unit for unit in COVER_UNITS if unit != COVER_UNIT],
                                records=[record for record in BASELINE_RECORDS if record[0] != COVER_UNIT])

        unapproved = fixture.compare(fixture.baseline(), report)
        approved = fixture.compare(fixture.baseline([approved_change(COVER_UNIT, COVER_UNIT, "unit-removed")]), report)

        self.assert_violations(unapproved, [(COVER_UNIT, COVER_UNIT, "unit-missing")])
        self.assert_violations(approved, [])

    def test_reduced_scale_evidence_must_be_tracked(self) -> None:
        fixture = CoverageFixture(self)
        fixture.write("docs/untracked.md", "An untracked evidence file.\n")
        changes = [
            approved_change(COVER_UNIT, BETA, "reduced-scale", approved_by="independent-review"),
            approved_change(COVER_UNIT, GAMMA, "reduced-scale", approved_by="owner", evidence="docs/untracked.md"),
        ]

        self.assert_refused(fixture.compare(fixture.baseline(changes), fixture.report()), "approved_changes[1]")


class SequentialBaselineReportTest(CoverageAssertions):
    """A baseline is written only from the report of a sequential run."""

    def test_a_report_of_a_parallel_run_is_refused(self) -> None:
        if runner_refuses_host():
            self.skipTest("All-tests runner refuses execution (exit 3, Linux is required)")
        fixture = RunFixture(self)
        fixture.validator()
        fixture.counter("check")
        fixture.commit()
        commit_conditions(fixture, conditions_text([condition("holds", ["bash", "-c", "exit 0"])]))
        report = json.loads(kept_report(self, fixture, "report").read_text(encoding="utf-8"))
        self.assertEqual(report["mode"], "sequential")
        parallel = fixture.base / "parallel.json"
        parallel.write_text(json.dumps(dict(report, mode="parallel"), indent=2) + "\n", encoding="utf-8")
        output = fixture.base / "baseline.json"

        result = fixture.run("--write-baseline", str(parallel), str(output))

        self.assert_refused(result)
        self.assertFalse(output.exists(), f"a refused baseline was written\n{describe(result)}")


class PreviousUnitRemovalTest(unittest.TestCase):
    """`--previous` accepts an owner-approved unit removal for every identity of that unit."""

    def test_an_owner_approved_unit_removal_covers_the_units_runtime_and_static_identities(self) -> None:
        if runner_refuses_host():
            self.skipTest("All-tests runner refuses execution (exit 3, Linux is required)")
        fixture = RunFixture(self)
        fixture.validator()
        source = fixture.python(HISTORY_UNIT, HISTORY_SUITE)
        fixture.counter("check")
        fixture.fixture.write(EVIDENCE_REL, "Fixture review record.\n")
        fixture.commit()
        commit_conditions(fixture, conditions_text([condition("holds", ["bash", "-c", "exit 0"])]))
        first = fixture.base / "first.json"
        written = fixture.run("--write-baseline", str(kept_report(self, fixture, "first-run")), str(first))
        self.assertEqual(written.returncode, 0, written.describe())
        previous = json.loads(first.read_text(encoding="utf-8"))
        approved = fixture.base / "approved.json"
        approved.write_text(json.dumps(dict(previous, approved_changes=[
            approved_change(HISTORY_UNIT, HISTORY_UNIT, "unit-removed")]), indent=2) + "\n", encoding="utf-8")
        fixture.units = [unit for unit in fixture.units if unit["id"] != HISTORY_UNIT]
        (fixture.root / source).unlink()
        fixture.commit()
        report = kept_report(self, fixture, "removed-run")

        refused = fixture.run("--write-baseline", str(report), str(fixture.base / "refused.json"),
                              "--previous", str(first))
        accepted_path = fixture.base / "accepted.json"
        accepted = fixture.run("--write-baseline", str(report), str(accepted_path), "--previous", str(approved))

        self.assertEqual(refused.returncode, 1, refused.describe())
        self.assertEqual(accepted.returncode, 0, accepted.describe())
        baseline = json.loads(accepted_path.read_text(encoding="utf-8"))
        self.assertNotIn(HISTORY_UNIT, baseline["units"])
        self.assertEqual([entry for entry in baseline["static"] if entry["path"] == source], [])


class BaselineHistoryCompletenessTest(unittest.TestCase):
    """The history check reads every version reachable from HEAD and honours complete approvals."""

    assert_fails_naming = BaselineHistoryFixtureTest.assert_fails_naming
    assert_passes = BaselineHistoryFixtureTest.assert_passes

    def test_a_version_only_on_the_other_side_of_a_merge_is_compared(self) -> None:
        fixture = HistoryFixture(self)
        fixture.commit_versions(history_version())
        main = current_branch(fixture.root)
        fixture.git("branch", "side")
        fixture.commit_versions(history_version(("test_a", "test_b", "test_c"), inner_ran=6))
        fixture.git("checkout", "-q", "side")
        regenerated = dict(history_version(), interpreter_version="3.12.17")
        fixture.commit_versions(regenerated)
        fixture.git("checkout", "-q", main)
        fixture.git("merge", "-q", "--no-commit", "-s", "ours", "side")
        fixture.git("checkout", "side", "--", BASELINE_REL)
        commit_all(fixture, "merge side")
        self.assertEqual(json.loads((fixture.root / BASELINE_REL).read_text(encoding="utf-8")), regenerated)

        self.assert_fails_naming(fixture.check(), [TEST_C, HISTORY_GROUP], [TEST_A, TEST_B])

    def test_an_owner_approved_unit_removal_covers_its_identities_and_groups(self) -> None:
        older = history_version()
        older["runtime"].insert(0, {"unit": FIXTURE_VALIDATOR, "identity": f"{HISTORY_GROUP}#1", "outcome": "pass"})
        without_history = dict(older, units=[FIXTURE_VALIDATOR], runtime=older["runtime"][:1], static=[],
                               approved_changes=[REMOVED_D, approved_change(HISTORY_UNIT, HISTORY_UNIT, "unit-removed")])
        without_validator = dict(older, units=[HISTORY_UNIT], runtime=older["runtime"][1:], validator_groups=[],
                                 approved_changes=[REMOVED_D, approved_change(FIXTURE_VALIDATOR, FIXTURE_VALIDATOR,
                                                                              "unit-removed")])
        for name, newer in (("unit with static identities", without_history),
                            ("validator unit with a group", without_validator)):
            with self.subTest(case=name):
                fixture = HistoryFixture(self)
                fixture.commit_versions(older, newer)
                self.assert_passes(fixture.check())

    def test_a_rename_needs_a_passing_replacement_without_more_skip_markers(self) -> None:
        renamed = approved_change(HISTORY_UNIT, TEST_A, "renamed", approved_by="independent-review", replacements=[TEST_E])
        cases = {
            "a passing replacement": ({}, {}, True),
            "a skipped replacement": ({"test_e": "skip"}, {}, False),
            "a replacement with a skip marker": ({}, {"test_e": 1}, False),
        }
        for name, (outcomes, markers, passes) in cases.items():
            with self.subTest(case=name):
                fixture = HistoryFixture(self)
                fixture.commit_versions(history_version(), history_version(
                    ("test_b", "test_e"), outcomes=outcomes, skip_markers=markers, approved=(REMOVED_D, renamed)))
                if passes:
                    self.assert_passes(fixture.check())
                else:
                    self.assert_fails_naming(fixture.check(), [TEST_A], [TEST_B])


class BaselineHistoryTest(unittest.TestCase):
    """The current coverage baseline keeps everything any committed version of it recorded."""

    def test_the_current_baseline_keeps_every_committed_version(self) -> None:
        engine = load_engine(self)
        check = engine_function(self, engine, "baseline_history_violations", "root")

        violations = list(check(SOURCE_ROOT))

        self.assertEqual(violations, [], "the coverage baseline lost committed coverage:\n" + "\n".join(violations))


# The contract validator's results file, acceptance group logs and timing. Fixtures
# assemble a script from the validator's prefix through the line that ends its result
# helpers, the stub results and groups below and the validator's summary block, and run
# it with Bash in a temporary directory; focused flags run on a copy of the complete
# validator whose test programs are absent. No fixture starts a complete validator run.

VALIDATOR_REL = "scripts/validate-contracts.sh"
RESULT_HELPERS_MARKER = "# <<< result helpers"
VALIDATOR_SUMMARY = 'echo ""\necho "=== Contract Validation ==="\n'
FOCUSED_FLAG = re.compile(r'^if \[ "\$\{1:-\}" = (--[a-z0-9-]+) \]; then$', re.MULTILINE)
TIME_MS_LINE = re.compile(rb"  time_ms=(0|[1-9][0-9]*)")
RESULT_LINE_PREFIXES = (b"[PASS] ", b"[FAIL] ", b"[SKIP] ")
# Each sleeping stub sleeps this long; its measured time is at least the lower bound.
STUB_SLEEP = "0.3"
STUB_MIN_TIME_MS = 250

# Stub results in the forms of the real validator: ordinary checks, a skip, a description
# with a tab and a newline, and acceptance groups in the three wrapper forms of the
# acceptance region. Each group sends its complete output to `$ACCEPTANCE_GROUP_LOG`,
# which names the group's log or /dev/null: a group whose output is discarded, a group
# that keeps its output and prints a tail on failure (once passing and once failing) and
# a group whose diagnostics stream to stderr.
STUB_RESULTS = r'''
check "stub first check" "$(sleep @SLEEP@ && echo pass)"

check "stub optional check" "skip: not applicable here"

check $'stub framing: a\tb\nsecond line' "pass"

stub_quiet_program() {
  printf 'quiet stdout\n'
  printf 'Ran 3 tests in 0.003s\n\nOK (skipped=1)\n' >&2
}
check "stub_quiet_acceptance" \
  "$(stub_quiet_program >"$ACCEPTANCE_GROUP_LOG" 2>&1 && echo pass || echo 'quiet stub group must pass')"

stub_captured_program() {
  sleep @SLEEP@
  printf 'captured stdout\n'
  printf 'Ran 2 tests in 0.002s\n\nOK\n' >&2
}
stub_captured_acceptance() {
  local output
  output="$(stub_captured_program 2>&1)" || {
    printf '%s\n' "$output" > "$ACCEPTANCE_GROUP_LOG"
    printf '%s\n' "$output" | tail -n 3
    return 1
  }
  printf '%s\n' "$output" > "$ACCEPTANCE_GROUP_LOG"
}
check "stub_captured_acceptance" \
  "$(stub_captured_acceptance && echo pass || echo 'captured stub group must pass')"

stub_failing_program() {
  printf 'failing line 1\nfailing line 2\nRan 5 tests in 0.005s\n\nFAILED (failures=1)\nfailing line 6\n'
  return 1
}
stub_failing_acceptance() {
  local output
  output="$(stub_failing_program 2>&1)" || {
    printf '%s\n' "$output" > "$ACCEPTANCE_GROUP_LOG"
    printf '%s\n' "$output" | tail -n 3
    return 1
  }
  printf '%s\n' "$output" > "$ACCEPTANCE_GROUP_LOG"
}
check "stub_failing_acceptance" \
  "$(stub_failing_acceptance && echo pass || echo 'failing stub group must pass')"

stub_streaming_program() {
  printf 'streamed diagnostics\nRan 4 tests in 0.004s\n\nOK (skipped=2)\n' >&2
}
check "stub_streaming_acceptance" \
  "$( (stub_streaming_program 2>&1 >&3 3>&- | tee "$ACCEPTANCE_GROUP_LOG" >&2 3>&-; exit "${PIPESTATUS[0]}") 3>&1 && echo pass || echo 'streaming stub group must pass')"

check "stub failing: described" "reason: with colon"
'''.replace("@SLEEP@", STUB_SLEEP)

# The results records of the stub results, in result order.
STUB_RECORDS = (
    (b"PASS", b"stub first check"),
    (b"SKIP", b"stub optional check"),
    (b"PASS", b"stub framing: a\tb\nsecond line"),
    (b"PASS", b"stub_quiet_acceptance"),
    (b"PASS", b"stub_captured_acceptance"),
    (b"FAIL", b"stub_failing_acceptance"),
    (b"PASS", b"stub_streaming_acceptance"),
    (b"FAIL", b"stub failing: described"),
)
# The acceptance groups' index lines and complete logs, by two-digit ordinal.
STUB_GROUP_INDEX = (
    b"01\tstub_quiet_acceptance\n02\tstub_captured_acceptance\n"
    b"03\tstub_failing_acceptance\n04\tstub_streaming_acceptance\n"
)
STUB_GROUP_LOGS = {
    "01.log": b"quiet stdout\nRan 3 tests in 0.003s\n\nOK (skipped=1)\n",
    "02.log": b"captured stdout\nRan 2 tests in 0.002s\n\nOK\n",
    "03.log": b"failing line 1\nfailing line 2\nRan 5 tests in 0.005s\n\nFAILED (failures=1)\nfailing line 6\n",
    "04.log": b"streamed diagnostics\nRan 4 tests in 0.004s\n\nOK (skipped=2)\n",
}
# Result indexes whose time includes one stub sleep: the first result, timed from the
# warning call, and the captured group.
SLEEPING_RESULTS = (0, 4)


def copy_tmpdir_helper(root: Path) -> None:
    """Copy the temporary directory helper that the validator runs before anything else."""
    target = root / TMPDIR_HELPER_REL
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(SOURCE_ROOT / TMPDIR_HELPER_REL, target)


def assemble_validator(test: unittest.TestCase, root: Path, results: str) -> Path:
    """Write the validator prefix through its result helpers, the results and its summary block."""
    source = (SOURCE_ROOT / VALIDATOR_REL).read_text(encoding="utf-8")
    lines = source.splitlines(keepends=True)
    markers = [index for index, line in enumerate(lines) if line.rstrip("\n") == RESULT_HELPERS_MARKER]
    test.assertEqual(len(markers), 1, f"{VALIDATOR_REL} must hold the line {RESULT_HELPERS_MARKER!r} exactly once")
    summary = source.rfind(VALIDATOR_SUMMARY)
    test.assertNotEqual(summary, -1, f"{VALIDATOR_REL} has no summary block")
    path = root / VALIDATOR_REL
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(lines[:markers[0] + 1]) + results + "\n" + source[summary:], encoding="utf-8")
    copy_tmpdir_helper(root)
    return path


class ValidatorFixture:
    """A temporary directory holding a validator script, a home and a place for results."""

    def __init__(self, test: unittest.TestCase) -> None:
        directory = tempfile.TemporaryDirectory(prefix="validator-fixture-")
        test.addCleanup(directory.cleanup)
        self.test = test
        self.base = Path(directory.name)
        self.root = self.base / "checkout"
        self.home = self.base / "home"
        self.outputs = self.base / "outputs"
        self.tmp = self.base / "tmp"
        for path in (self.root, self.home, self.outputs, self.tmp):
            path.mkdir()
        self.script = self.root / VALIDATOR_REL

    def assemble(self, results: str = STUB_RESULTS) -> None:
        assemble_validator(self.test, self.root, results)

    def copy(self) -> None:
        self.script.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(SOURCE_ROOT / VALIDATOR_REL, self.script)
        copy_tmpdir_helper(self.root)

    def run(self, *arguments: str, **variables: str) -> subprocess.CompletedProcess[bytes]:
        environment = scrubbed_environment(
            HOME=str(self.home), XDG_CONFIG_HOME=str(self.home / ".config"), TMPDIR=str(self.tmp),
            **variables,
        )
        environment.pop("ORCHESTRAIL_HYGIENE_DENYLIST", None)
        return subprocess.run(
            [BASH, str(self.script), *arguments], cwd=self.base, env=environment,
            stdin=subprocess.DEVNULL, capture_output=True, timeout=WATCHDOG_SECONDS,
        )

    def tree(self) -> list[str]:
        """Return every path below the fixture directory except the temporary directory."""
        return sorted(str(path.relative_to(self.base)) for path in self.base.rglob("*")
                      if self.tmp not in path.parents and path != self.tmp)


def describe_run(completed: subprocess.CompletedProcess[bytes]) -> str:
    return (f"exit {completed.returncode}\nstdout:\n{completed.stdout.decode('utf-8', 'replace')[-4000:]}\n"
            f"stderr:\n{completed.stderr.decode('utf-8', 'replace')[-4000:]}")


def without_time_lines(stdout: bytes) -> bytes:
    return b"".join(line for line in stdout.splitlines(keepends=True)
                    if not TIME_MS_LINE.fullmatch(line.rstrip(b"\n")))


def expected_time_positions(plain: bytes) -> list[bytes]:
    """Return the plain stdout lines with a time placeholder after every complete result block."""
    lines = plain.splitlines()
    summary = len(lines) - 1 - lines[::-1].index(b"=== Contract Validation ===")
    starts = [index for index, line in enumerate(lines[:summary]) if line.startswith(RESULT_LINE_PREFIXES)]
    expected: list[bytes] = []
    for index, line in enumerate(lines):
        if (index in starts and index != starts[0]) or index == summary - 1:
            expected.append(b"<time>")
        expected.append(line)
    return expected


def time_values(timed: bytes) -> list[int]:
    return [int(match.group(1)) for line in timed.splitlines()
            if (match := TIME_MS_LINE.fullmatch(line))]


class ValidatorResultHelpersTest(unittest.TestCase):
    """The validator marks the end of its result helpers so fixtures can assemble its prefix."""

    def test_the_result_helpers_marker_follows_check(self) -> None:
        source = (SOURCE_ROOT / VALIDATOR_REL).read_text(encoding="utf-8")
        lines = source.splitlines()
        markers = [index for index, line in enumerate(lines) if line == RESULT_HELPERS_MARKER]
        self.assertEqual(len(markers), 1, f"exactly one line {RESULT_HELPERS_MARKER!r}")
        definition = lines.index("check() {")
        first_call = next(index for index, line in enumerate(lines) if line.startswith('check "'))
        self.assertLess(definition, markers[0], "the marker follows the definition of check")
        self.assertLess(markers[0], first_call, "the marker precedes the first result")


class ValidatorTimingAndResultsTest(unittest.TestCase):
    """Opt-in timing lines, results records and group logs leave the validator's output unchanged."""

    def setUp(self) -> None:
        self.fixture = ValidatorFixture(self)
        self.fixture.assemble()
        self.plain = self.fixture.run()
        self.assertEqual(self.plain.returncode, 1, describe_run(self.plain))

    def assert_unchanged(self, completed: subprocess.CompletedProcess[bytes], strip_times: bool = False) -> None:
        stdout = without_time_lines(completed.stdout) if strip_times else completed.stdout
        self.assertEqual(stdout, self.plain.stdout, describe_run(completed))
        self.assertEqual(completed.stderr, self.plain.stderr, describe_run(completed))
        self.assertEqual(completed.returncode, self.plain.returncode, describe_run(completed))

    def test_timings_add_one_time_line_after_each_result_block(self) -> None:
        before = self.fixture.tree()
        timed = self.fixture.run(ORCHESTRAIL_TEST_TIMINGS="1")

        self.assert_unchanged(timed, strip_times=True)
        marked = [b"<time>" if TIME_MS_LINE.fullmatch(line) else line for line in timed.stdout.splitlines()]
        self.assertEqual(marked, expected_time_positions(self.plain.stdout), describe_run(timed))
        self.assertEqual(len(time_values(timed.stdout)), len(STUB_RECORDS))
        self.assertEqual(self.fixture.tree(), before, "timings alone write no file")

    def test_the_first_result_and_a_slow_group_are_timed_in_milliseconds(self) -> None:
        timed = self.fixture.run(ORCHESTRAIL_TEST_TIMINGS="1")

        times = time_values(timed.stdout)
        self.assertEqual(len(times), len(STUB_RECORDS), describe_run(timed))
        for index in SLEEPING_RESULTS:
            self.assertGreaterEqual(times[index], STUB_MIN_TIME_MS,
                                    f"result {index} slept {STUB_SLEEP} s but took {times[index]} ms")

    def test_the_results_file_holds_one_record_per_result_in_order(self) -> None:
        results = self.fixture.outputs / "results.bin"

        completed = self.fixture.run(ORCHESTRAIL_TEST_TIMINGS="1", ORCHESTRAIL_TEST_RESULTS=str(results))

        self.assert_unchanged(completed, strip_times=True)
        self.assertTrue(results.is_file(), "the results file is written")
        self.assertEqual(results.read_bytes(),
                         b"".join(status + b"\t" + description + b"\0" for status, description in STUB_RECORDS))

    def test_each_group_log_holds_the_complete_output_of_its_group(self) -> None:
        results = self.fixture.outputs / "results.bin"

        completed = self.fixture.run(ORCHESTRAIL_TEST_RESULTS=str(results))

        self.assert_unchanged(completed)
        groups = Path(f"{results}.groups")
        self.assertTrue(groups.is_dir(), "the group logs are written beside the results file")
        self.assertEqual(sorted(path.name for path in groups.iterdir()), sorted(["index.tsv", *STUB_GROUP_LOGS]))
        self.assertEqual((groups / "index.tsv").read_bytes(), STUB_GROUP_INDEX)
        for name, text in STUB_GROUP_LOGS.items():
            with self.subTest(log=name):
                self.assertEqual((groups / name).read_bytes(), text)

    def test_a_failing_group_keeps_its_excerpt_while_its_log_holds_everything(self) -> None:
        results = self.fixture.outputs / "results.bin"

        completed = self.fixture.run(ORCHESTRAIL_TEST_RESULTS=str(results))

        self.assertIn(b"[FAIL] stub_failing_acceptance: \nFAILED (failures=1)\nfailing line 6\n"
                      b"failing stub group must pass\n", completed.stdout, describe_run(completed))
        self.assertNotIn(b"failing line 1", completed.stdout)
        log = Path(f"{results}.groups/03.log")
        self.assertTrue(log.is_file(), "the failing group has its log")
        self.assertEqual(log.read_bytes(), STUB_GROUP_LOGS["03.log"])

    def test_a_timings_value_other_than_one_adds_no_line(self) -> None:
        for value in ("yes", "", "0", "01", "true", "1 "):
            with self.subTest(value=value):
                completed = self.fixture.run(ORCHESTRAIL_TEST_TIMINGS=value)
                self.assert_unchanged(completed)

    def test_an_unusable_results_path_writes_nothing_and_changes_nothing(self) -> None:
        directory = self.fixture.outputs / "directory"
        directory.mkdir()
        paths = {
            "a directory": str(directory),
            "a path in a missing directory": str(self.fixture.outputs / "missing" / "results.bin"),
            "an empty value": "",
        }
        if os.path.exists("/dev/full"):
            paths["a device that refuses writes"] = "/dev/full"
        for name, value in paths.items():
            with self.subTest(path=name):
                before = self.fixture.tree()
                completed = self.fixture.run(ORCHESTRAIL_TEST_RESULTS=value)
                self.assert_unchanged(completed)
                self.assertEqual(self.fixture.tree(), before, "an unusable path writes no file")
                if value:
                    self.assertFalse(os.path.lexists(f"{value}.groups"), "an unusable path gets no group logs")


class ValidatorFocusedFlagTest(unittest.TestCase):
    """Focused flags keep their dispatch and ignore the timing and results variables."""

    def test_focused_flags_ignore_timing_and_results(self) -> None:
        flags = FOCUSED_FLAG.findall((SOURCE_ROOT / VALIDATOR_REL).read_text(encoding="utf-8"))
        self.assertIn("--git-rails-only", flags)
        fixture = ValidatorFixture(self)
        fixture.copy()
        directory = fixture.outputs / "directory"
        directory.mkdir()
        results = fixture.outputs / "results.bin"
        variants = {
            "valid values": {"ORCHESTRAIL_TEST_TIMINGS": "1", "ORCHESTRAIL_TEST_RESULTS": str(results)},
            "invalid values": {"ORCHESTRAIL_TEST_TIMINGS": "yes", "ORCHESTRAIL_TEST_RESULTS": str(directory)},
        }
        for flag in flags:
            plain = fixture.run(flag)
            for name, variables in variants.items():
                with self.subTest(flag=flag, variables=name):
                    completed = fixture.run(flag, **variables)
                    self.assertEqual(completed.stdout, plain.stdout, describe_run(completed))
                    self.assertEqual(completed.stderr, plain.stderr, describe_run(completed))
                    self.assertEqual(completed.returncode, plain.returncode, describe_run(completed))
                    self.assertFalse(os.path.lexists(results), "a focused flag writes no results")
                    self.assertFalse(os.path.lexists(f"{results}.groups"), "a focused flag writes no group log")
                    self.assertFalse(os.path.lexists(f"{directory}.groups"), "a focused flag writes no group log")


# Concurrent scheduling and shards.

JOURNAL = "journal"
INVALID_JOBS = ("0", "04", "-1", " 2", "x")
JOBS_VARIABLE = "ORCHESTRAIL_TEST_JOBS"
# More digits than CPython converts from a decimal string by default (4300).
OVERLONG_JOBS_DIGITS = 5000

# A validator stand-in for journaled runs: saves the job count it received and writes one
# results record and its result line.
VALIDATOR_RECORDING = (
    f"printf '%s\\n' \"${{{JOBS_VARIABLE}-<unset>}}\" > @MARK@/validator.jobs\n"
    "printf 'PASS\\tstub result\\0' >> \"${ORCHESTRAIL_TEST_RESULTS:?}\"\n"
    "printf '[PASS] stub result\\n'\n"
)

# A unittest suite whose shard processes journal their start and end by process id; each
# waits until two shard processes have started, so it runs only when two shards overlap.
PAIRED_SHARD_SUITE = '''import os
import time
import unittest
from pathlib import Path

JOURNAL = Path(@JOURNAL@)


def note(event):
    with open(JOURNAL, "a", encoding="utf-8") as handle:
        handle.write(event + " " + str(os.getpid()) + "\\n")


note("start")
deadline = time.monotonic() + 60
while sum(line.startswith("start ") for line in JOURNAL.read_text(encoding="utf-8").splitlines()) < 2:
    if time.monotonic() > deadline:
        raise SystemExit(97)
    time.sleep(0.02)


class Paired(unittest.TestCase):
''' + "".join(f"    def test_case_{index}(self):\n        self.assertTrue(True)\n\n" for index in range(6)) + '''
if __name__ == "__main__":
    try:
        unittest.main()
    finally:
        note("end")
'''

CRASHING_SHARD_SUITE = '''import os
import unittest


class Fragile(unittest.TestCase):
    def test_crash(self):
        os._exit(3)
''' + "".join(f"\n    def test_steady_{index}(self):\n        self.assertTrue(True)\n" for index in range(5)) + '''

if __name__ == "__main__":
    unittest.main()
'''

HANGING_SHARD_SUITE = '''import time
import unittest


class Slow(unittest.TestCase):
    def test_hang(self):
        time.sleep(60)
''' + "".join(f"\n    def test_steady_{index}(self):\n        self.assertTrue(True)\n" for index in range(5)) + '''

if __name__ == "__main__":
    unittest.main()
'''

COUNTED_SUITE = '''import unittest

with open(@COUNTER@, "a", encoding="utf-8") as handle:
    handle.write("run\\n")


class Many(unittest.TestCase):
''' + "".join(f"    def test_{name}(self):\n        pass\n\n" for name in ("a", "b", "c", "d")) + '''
if __name__ == "__main__":
    unittest.main()
'''


def journaled(unit_id: str, *, waits: Iterable[str] = (), body: str = "") -> str:
    """Return a shell unit body that journals its start and end around `body`.

    After its start it creates `<id>.started` and waits until each unit in `waits` has
    created its own.
    """
    lines = [f"printf 'start %s\\n' {unit_id} >> @MARK@/{JOURNAL}", f": > @MARK@/{unit_id}.started"]
    lines += [f"wait_file @MARK@/{other}.started" for other in waits]
    if body:
        lines.append(body.rstrip("\n"))
    lines.append(f"printf 'end %s\\n' {unit_id} >> @MARK@/{JOURNAL}")
    return "\n".join(lines) + "\n"


def add_journaled(fixture: RunFixture, unit_id: str, *, waits: Iterable[str] = (), body: str = "",
                  **overrides: Any) -> str:
    return fixture.shell(unit_id, fixture.script(journaled(unit_id, waits=waits, body=body)), **overrides)


def add_journaled_validator(fixture: RunFixture, *, waits: Iterable[str] = (), **overrides: Any) -> str:
    text = "#!/bin/bash\n" + fixture.script(journaled(VALIDATOR_ID, waits=waits, body=VALIDATOR_RECORDING))
    return fixture.add(VALIDATOR_ID, "validator", "scripts/validate-contracts.sh", text, **overrides)


def journal_states(test: unittest.TestCase, lines: list[str]) -> list[frozenset[str]]:
    """Return the set of running journal names after each journal line; every start ends once."""
    running: set[str] = set()
    states: list[frozenset[str]] = []
    for line in lines:
        event, _, name = line.partition(" ")
        if event == "start":
            test.assertNotIn(name, running, f"{name} started twice\n{lines}")
            running.add(name)
        elif event == "end":
            test.assertIn(name, running, f"{name} ended without a start\n{lines}")
            running.discard(name)
        else:
            test.fail(f"unexpected journal line {line!r}")
        states.append(frozenset(running))
    test.assertEqual(running, set(), f"every journaled process ended\n{lines}")
    return states


def overlapped(states: Iterable[frozenset[str]], *names: str) -> bool:
    return any(set(names) <= state for state in states)


def progress_events(result: RunResult) -> list[tuple[str, str]]:
    """Return the runner's `start` and `done` progress lines as (event, item) in stderr order."""
    events: list[tuple[str, str]] = []
    for line in result.stderr.splitlines():
        started, done = START_LINE.fullmatch(line), DONE_LINE.fullmatch(line)
        if started:
            events.append(("start", started["id"]))
        elif done:
            events.append(("done", done["id"]))
    return events


def started_items(result: RunResult) -> list[str]:
    return [item for event, item in progress_events(result) if event == "start"]


def run_patched_with(fixture: RunFixture, arguments: Iterable[str], environment: dict[str, str],
                     **settings: Any) -> RunResult:
    """Run the fixture's engine with test doubles in the given caller environment."""
    completed = subprocess.run(
        patched_command(fixture, arguments, settings), cwd=fixture.root, env=environment,
        stdin=subprocess.DEVNULL, capture_output=True, text=True, encoding="utf-8", errors="replace",
        timeout=WATCHDOG_SECONDS,
    )
    return RunResult(fixture.test, completed.returncode, completed.stdout, completed.stderr,
                     clocks_stubbed="clock" in settings)


def default_jobs_environment(fixture: RunFixture, **extra: str) -> dict[str, str]:
    """Return a caller environment without any job count, so the runner takes its default."""
    return scrubbed_environment(TMPDIR=str(fixture.tmp), **extra)


def statuses_of(report: dict[str, Any]) -> dict[str, str]:
    return {unit["id"]: unit["status"] for unit in report["units"]}


def shard_records(test: unittest.TestCase, run_dir: Path, unit_id: str, source: str,
                  shard: int | None = None) -> list[str]:
    """Return the coverage identities in a unit's (or one shard's) bootstrap record file."""
    name = unit_id if shard is None else f"{unit_id}.{shard}"
    path = run_dir / "records" / f"{name}.jsonl"
    if not path.exists():
        test.assertIsNotNone(shard, f"{path} does not exist")
        return []
    return [coverage_identity_of(source, json.loads(line)["id"])
            for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


class JobsResolutionTest(unittest.TestCase):
    """Job slots come from --jobs, then the variable, then the usable CPUs, clamped at 64."""

    def counters_fixture(self) -> RunFixture:
        fixture = RunFixture(self)
        fixture.validator()
        fixture.counter("first")
        fixture.commit()
        return fixture

    def test_an_invalid_jobs_value_exits_2_naming_its_source_before_any_unit(self) -> None:
        fixture = self.counters_fixture()
        for value in INVALID_JOBS:
            for source in ("--jobs", JOBS_VARIABLE):
                with self.subTest(source=source, value=value):
                    if source == "--jobs":
                        result = fixture.run("--jobs", value)
                    else:
                        result = fixture.run(environment=fixture.environment(**{JOBS_VARIABLE: value}))
                    self.assertEqual(result.returncode, 2, result.describe())
                    self.assertNotIn("unrecognized arguments", result.stderr)
                    self.assertNotIn("Traceback", result.stderr)
                    self.assertTrue(any(source in line for line in result.error_lines()), result.describe())
                    self.assertEqual(fixture.counts(VALIDATOR_ID, "first"), {VALIDATOR_ID: 0, "first": 0})

    def test_a_jobs_value_above_64_runs_with_64_jobs(self) -> None:
        if runner_refuses_host():
            self.skipTest("All-tests runner refuses execution (exit 3, Linux is required)")
        fixture = self.counters_fixture()
        cases = {"option": (["--jobs", "1000"], fixture.environment()),
                 "environment": ([], fixture.environment(**{JOBS_VARIABLE: "1000"}))}
        for index, (source, (arguments, environment)) in enumerate(cases.items()):
            with self.subTest(source=source):
                result = fixture.run(*arguments, "--report-dir", str(fixture.base / f"report-{index}"),
                                     environment=environment)
                self.assertEqual(result.returncode, 0, result.describe())
                report = result.report()
                self.assertEqual((report["jobs"], report["jobs_source"], report["mode"]), (64, source, "parallel"))
                self.assertEqual((report["ceiling"]["verdict"], report["ceiling"]["reason"]),
                                 ("not-applicable", "jobs-override"))

    def test_a_jobs_value_longer_than_the_integer_conversion_limit_runs_with_64_jobs(self) -> None:
        # Python refuses to convert a decimal string of more than 4300 digits to an integer,
        # so a valid but over-long value must clamp without that conversion.
        if runner_refuses_host():
            self.skipTest("All-tests runner refuses execution (exit 3, Linux is required)")
        fixture = self.counters_fixture()
        value = "9" * OVERLONG_JOBS_DIGITS
        cases = {"option": (["--jobs", value], fixture.environment()),
                 "environment": ([], fixture.environment(**{JOBS_VARIABLE: value}))}
        for index, (source, (arguments, environment)) in enumerate(cases.items()):
            with self.subTest(source=source):
                result = fixture.run(*arguments, "--report-dir", str(fixture.base / f"report-{index}"),
                                     environment=environment)
                self.assertNotIn("Traceback", result.stderr)
                self.assertEqual(result.returncode, 0, result.describe())
                report = result.report()
                self.assertEqual((report["jobs"], report["jobs_source"], report["mode"]), (64, source, "parallel"))
                self.assertEqual(fixture.counts(VALIDATOR_ID, "first"),
                                 {VALIDATOR_ID: index + 1, "first": index + 1})

    def test_sequential_with_a_jobs_value_longer_than_the_integer_conversion_limit_is_a_usage_error(self) -> None:
        fixture = self.counters_fixture()
        refused = fixture.run("--sequential", "--jobs", "9" * OVERLONG_JOBS_DIGITS)
        self.assertNotIn("Traceback", refused.stderr)
        self.assertEqual(refused.returncode, 2, refused.describe())
        self.assertTrue(any("--sequential" in line and "--jobs" in line for line in refused.error_lines()),
                        refused.describe())
        self.assertEqual(fixture.counts(VALIDATOR_ID, "first"), {VALIDATOR_ID: 0, "first": 0})

    def test_the_default_jobs_are_the_usable_cpus_and_one_selects_the_sequential_fallback(self) -> None:
        if runner_refuses_host():
            self.skipTest("All-tests runner refuses execution (exit 3, Linux is required)")
        fixture = self.counters_fixture()
        cases = {
            "affinity 6 with a two-CPU quota": ({"cpus": 6, "cpu_max": "200000 100000\n"}, 2, "parallel"),
            "eight CPUs without a quota": ({"cpus": 8}, 8, "parallel"),
            "affinity detection fails": ({"cpus": 0}, 1, "sequential"),
        }
        for index, (name, (readings, jobs, mode)) in enumerate(cases.items()):
            with self.subTest(case=name):
                result = run_patched_with(fixture, ["--report-dir", str(fixture.base / f"report-{index}")],
                                          default_jobs_environment(fixture),
                                          host=host_settings(fixture, f"system-{index}", **readings),
                                          scope=str(fixture.base))
                self.assertEqual(result.returncode, 0, result.describe())
                report = result.report()
                self.assertEqual((report["jobs"], report["jobs_source"], report["mode"]), (jobs, "default", mode))
                if mode == "sequential":
                    self.assertEqual(ceiling_lines(result.stderr), [SEQUENTIAL_BANNER, SEQUENTIAL_BANNER],
                                     result.describe())

    def test_sequential_with_more_than_one_job_is_a_usage_error(self) -> None:
        fixture = self.counters_fixture()
        refused = fixture.run("--sequential", "--jobs", "2")
        self.assertEqual(refused.returncode, 2, refused.describe())
        self.assertNotIn("unrecognized arguments", refused.stderr)
        self.assertTrue(any("--sequential" in line and "--jobs" in line for line in refused.error_lines()),
                        refused.describe())
        self.assertEqual(fixture.counts(VALIDATOR_ID, "first"), {VALIDATOR_ID: 0, "first": 0})
        accepted = fixture.run("--sequential", "--jobs", "1", "--report-dir", str(fixture.base / "report"))
        if not sys.platform.startswith("linux"):
            self.assertEqual(accepted.returncode, 3, accepted.describe())
            self.assertEqual(accepted.stderr.splitlines(), ["ERROR: Linux is required"])
            self.assertFalse((fixture.base / "report").exists())
            self.assertEqual(fixture.counts(VALIDATOR_ID, "first"), {VALIDATOR_ID: 0, "first": 0})
            return
        self.assertEqual(accepted.returncode, 0, accepted.describe())
        report = accepted.report()
        self.assertEqual((report["jobs"], report["jobs_source"], report["mode"]), (1, "option", "sequential"))


class SlotAdmissionTest(unittest.TestCase):
    """Running units never hold more than `jobs` slots; the validator learns its effective slots."""

    def test_running_slots_never_exceed_the_jobs_and_the_validator_receives_its_slots(self) -> None:
        if runner_refuses_host():
            self.skipTest("All-tests runner refuses execution (exit 3, Linux is required)")
        fixture = RunFixture(self)
        add_journaled_validator(fixture, waits=["one"], slots=3, expected_seconds=30)
        add_journaled(fixture, "two", slots=2, expected_seconds=20)
        add_journaled(fixture, "one", waits=["two"], slots=1, expected_seconds=10)
        fixture.commit()
        result = fixture.run("--jobs", "4", "--report-dir", str(fixture.base / "report"))
        self.assertEqual(result.returncode, 0, result.describe())
        states = journal_states(self, fixture.lines(JOURNAL))
        slots = {VALIDATOR_ID: 3, "two": 2, "one": 1}
        self.assertLessEqual(max(sum(slots[name] for name in state) for state in states), 4, states)
        self.assertTrue(overlapped(states, VALIDATOR_ID, "one"), states)
        self.assertTrue(overlapped(states, "one", "two"), states)
        self.assertEqual(fixture.lines("validator.jobs"), ["3"])
        report = result.report()
        self.assertEqual((report["jobs"], report["jobs_source"], report["mode"]), (4, "option", "parallel"))
        self.assertEqual({unit["id"]: unit["effective_slots"] for unit in report["units"]}, slots)

    def test_a_unit_with_more_slots_than_jobs_runs_with_jobs_slots(self) -> None:
        if runner_refuses_host():
            self.skipTest("All-tests runner refuses execution (exit 3, Linux is required)")
        fixture = RunFixture(self)
        add_journaled_validator(fixture, slots=3, expected_seconds=30)
        add_journaled(fixture, "single", expected_seconds=10)
        fixture.commit()
        result = fixture.run("--jobs", "2", "--report-dir", str(fixture.base / "report"))
        self.assertEqual(result.returncode, 0, result.describe())
        states = journal_states(self, fixture.lines(JOURNAL))
        self.assertFalse(overlapped(states, VALIDATOR_ID, "single"), states)
        self.assertEqual(fixture.lines("validator.jobs"), ["2"])
        self.assertEqual(unit_report(self, result.report(), VALIDATOR_ID)["effective_slots"], 2)


class ExclusionTest(unittest.TestCase):
    """An exclusive unit runs alone; units sharing a resource token never overlap."""

    def test_an_exclusive_unit_runs_alone_and_port_units_never_overlap(self) -> None:
        if runner_refuses_host():
            self.skipTest("All-tests runner refuses execution (exit 3, Linux is required)")
        for placement, solo_expected in (("first", 100), ("last", 1)):
            with self.subTest(exclusive=placement):
                fixture = RunFixture(self)
                add_journaled_validator(fixture, expected_seconds=1)
                add_journaled(fixture, "port-a", waits=["free"], resources=["port:9"], expected_seconds=30)
                add_journaled(fixture, "free", waits=["port-a"], expected_seconds=25)
                add_journaled(fixture, "port-b", resources=["port:9"], expected_seconds=20)
                add_journaled(fixture, "solo", exclusive=True, expected_seconds=solo_expected)
                fixture.commit()
                result = fixture.run("--jobs", "4", "--report-dir", str(fixture.base / "report"))
                self.assertEqual(result.returncode, 0, result.describe())
                states = journal_states(self, fixture.lines(JOURNAL))
                self.assertEqual([sorted(state) for state in states if "solo" in state and len(state) > 1], [],
                                 "no unit runs while the exclusive unit runs")
                self.assertFalse(overlapped(states, "port-a", "port-b"), states)
                self.assertTrue(overlapped(states, "port-a", "free"), states)
                self.assertEqual(set(statuses_of(result.report()).values()), {"pass"})


class MemoryAdmissionTest(unittest.TestCase):
    """Running units stay within 80 % of MemAvailable unless a unit runs alone."""

    def test_memory_admission_bounds_overlaps_and_a_large_unit_runs_alone(self) -> None:
        if runner_refuses_host():
            self.skipTest("All-tests runner refuses execution (exit 3, Linux is required)")
        fixture = RunFixture(self)
        add_journaled_validator(fixture, expected_seconds=1)
        add_journaled(fixture, "big", memory_mib=2000, expected_seconds=40)
        add_journaled(fixture, "m1", waits=["m2"], memory_mib=300, expected_seconds=30)
        add_journaled(fixture, "m2", waits=["m1"], memory_mib=300, expected_seconds=20)
        add_journaled(fixture, "m3", memory_mib=300, expected_seconds=10)
        fixture.commit()
        result = run_patched(fixture, ["--jobs", "4", "--report-dir", str(fixture.base / "report")],
                             host=host_settings(fixture, "system", mem_available_mib=1000), scope=str(fixture.base))
        self.assertEqual(result.returncode, 0, result.describe())
        self.assertEqual(result.report()["host"]["mem_available_mib"], 1000)
        states = journal_states(self, fixture.lines(JOURNAL))
        self.assertLessEqual(max(len(state & {"m1", "m2", "m3"}) for state in states), 2, states)
        self.assertTrue(overlapped(states, "m1", "m2"), states)
        self.assertEqual([sorted(state) for state in states if "big" in state and len(state) > 1], [],
                         "the unit above the memory budget runs alone")

    def test_units_each_above_the_budget_run_one_at_a_time(self) -> None:
        if runner_refuses_host():
            self.skipTest("All-tests runner refuses execution (exit 3, Linux is required)")
        fixture = RunFixture(self)
        add_journaled_validator(fixture, memory_mib=300, expected_seconds=1)
        for unit_id in ("n1", "n2", "n3"):
            add_journaled(fixture, unit_id, memory_mib=300)
        fixture.commit()
        result = run_patched(fixture, ["--jobs", "4", "--report-dir", str(fixture.base / "report")],
                             host=host_settings(fixture, "system", mem_available_mib=100), scope=str(fixture.base))
        self.assertEqual(result.returncode, 0, result.describe())
        self.assertEqual(result.report()["mode"], "parallel")
        states = journal_states(self, fixture.lines(JOURNAL))
        self.assertLessEqual(max(len(state) for state in states), 1, states)


class StartOrderTest(unittest.TestCase):
    """A free slot starts the admissible unit with the largest expected seconds at once."""

    def test_free_slots_start_the_longest_admissible_unit_without_waiting(self) -> None:
        if runner_refuses_host():
            self.skipTest("All-tests runner refuses execution (exit 3, Linux is required)")
        fixture = RunFixture(self)
        add_journaled(fixture, "e1", expected_seconds=1)
        add_journaled(fixture, "e5", waits=["e1"], expected_seconds=5)
        add_journaled(fixture, "e3", expected_seconds=3)
        add_journaled_validator(fixture, expected_seconds=1)
        fixture.commit()
        result = fixture.run("--jobs", "2", "--report-dir", str(fixture.base / "report"))
        self.assertEqual(result.returncode, 0, result.describe())
        self.assertEqual(started_items(result), ["e5", "e3", "e1", VALIDATOR_ID], result.describe())
        events = progress_events(result)
        self.assertLess(events.index(("start", "e1")), events.index(("done", "e5")), events)
        journal = fixture.lines(JOURNAL)
        journal_states(self, journal)
        self.assertLess(journal.index("start e1"), journal.index("end e5"), journal)


class ShardTest(unittest.TestCase):
    """A sharded unittest unit runs one bootstrap process per shard; its records are their union."""

    def test_each_test_runs_in_the_shard_its_digest_selects_and_the_union_equals_an_unsharded_run(self) -> None:
        if runner_refuses_host():
            self.skipTest("All-tests runner refuses execution (exit 3, Linux is required)")
        fixture = RunFixture(self)
        fixture.validator()
        sources = {
            "ten": fixture.python("ten", SHARD_TEN_FORM, shards=3),
            "two": fixture.python("two", SHARD_TWO_FORM, shards=3),
            "nested": fixture.python("nested", NESTED_FORM, shards=3),
        }
        fixture.commit()
        sharded_dir, whole_dir = fixture.base / "sharded", fixture.base / "whole"
        sharded = fixture.run("--jobs", "3", "--report-dir", str(sharded_dir))
        self.assertEqual(sharded.returncode, 0, sharded.describe())
        whole = fixture.run("--sequential", "--report-dir", str(whole_dir))
        self.assertEqual(whole.returncode, 0, whole.describe())
        sharded_report, whole_report = sharded.report(), whole.report()
        self.assertEqual(set(statuses_of(sharded_report).values()), {"pass"})
        for unit_id, source in sources.items():
            with self.subTest(unit=unit_id):
                per_shard = [shard_records(self, sharded_dir, unit_id, source, shard) for shard in range(3)]
                for shard, identities in enumerate(per_shard):
                    self.assertEqual([identity for identity in identities if expected_shard(identity, 3) != shard],
                                     [], f"shard {shard} ran a test another shard selects")
                union = [identity for identities in per_shard for identity in identities]
                self.assertEqual(len(union), len(set(union)), "each test ran in exactly one shard")
                self.assertEqual(sorted(union), sorted(shard_records(self, whole_dir, unit_id, source)))
                self.assertEqual(sorted((identity, outcome) for unit, identity, outcome in coverage_of(sharded_report)
                                        if unit == unit_id),
                                 sorted((identity, outcome) for unit, identity, outcome in coverage_of(whole_report)
                                        if unit == unit_id))
                shards = unit_report(self, sharded_report, unit_id)["shards"]
                self.assertEqual([shard["index"] for shard in shards], [0, 1, 2])
                self.assertEqual([shard["status"] for shard in shards], ["pass"] * 3)
                for shard in shards:
                    self.assertEqual(sorted(Path(path).name for path in shard["logs"]),
                                     [f"{unit_id}.{shard['index']}.err", f"{unit_id}.{shard['index']}.out"])
                started = started_items(sharded)
                self.assertTrue(all(f"{unit_id}.{shard}" in started for shard in range(3)), sharded.describe())
        two_shards = [shard_records(self, sharded_dir, "two", sources["two"], shard) for shard in range(3)]
        self.assertIn([], two_shards, "two tests over three shards leave one shard without a test")
        self.assertEqual(sorted(outcome for unit, _, outcome in coverage_of(sharded_report) if unit == "nested"),
                         ["pass", "pass", "pass"], "the nested-runner test passes in its shard")

    def test_shards_respect_the_jobs_start_in_index_order_and_sum_their_cpu_times(self) -> None:
        if runner_refuses_host():
            self.skipTest("All-tests runner refuses execution (exit 3, Linux is required)")
        fixture = RunFixture(self)
        add_journaled_validator(fixture, expected_seconds=1)
        shard_journal = fixture.markers / "shards"
        fixture.python("paired", PAIRED_SHARD_SUITE.replace("@JOURNAL@", repr(str(shard_journal))),
                       shards=3, expected_seconds=5)
        fixture.commit()
        result = fixture.run("--jobs", "2", "--report-dir", str(fixture.base / "report"))
        self.assertEqual(result.returncode, 0, result.describe())
        states = journal_states(self, fixture.lines("shards"))
        self.assertEqual(len([line for line in fixture.lines("shards") if line.startswith("start ")]), 3)
        self.assertLessEqual(max(len(state) for state in states), 2, states)
        self.assertEqual([item for item in started_items(result) if item.startswith("paired")],
                         ["paired.0", "paired.1", "paired.2"], result.describe())
        paired = unit_report(self, result.report(), "paired")
        shards = paired["shards"]
        self.assertEqual([shard["index"] for shard in shards], [0, 1, 2])
        for key in ("user_seconds", "system_seconds"):
            with self.subTest(time=key):
                self.assertTrue(all(is_number(shard[key]) for shard in shards), shards)
                self.assertEqual(paired[key], round(sum(shard[key] for shard in shards), 3), paired)
        peaks = [shard["peak_tree_rss_mib"] for shard in shards if shard["peak_tree_rss_mib"] is not None]
        if peaks and paired["peak_tree_rss_mib"] is not None:
            self.assertGreaterEqual(paired["peak_tree_rss_mib"], max(peaks), paired)

    def test_a_crashing_shard_fails_and_a_hanging_shard_times_out_while_the_others_pass(self) -> None:
        if runner_refuses_host():
            self.skipTest("All-tests runner refuses execution (exit 3, Linux is required)")
        fixture = RunFixture(self)
        fixture.validator()
        fragile = fixture.python("fragile", CRASHING_SHARD_SUITE, shards=3)
        slow = fixture.python("slow", HANGING_SHARD_SUITE, shards=3, expected_seconds=1, timeout_seconds=2)
        fixture.commit()
        result = fixture.run("--jobs", "6", "--report-dir", str(fixture.base / "report"))
        self.assertEqual(result.returncode, 1, result.describe())
        report = result.report()
        cases = (("fragile", expected_shard(f"{fragile}::Fragile.test_crash", 3), "fail"),
                 ("slow", expected_shard(f"{slow}::Slow.test_hang", 3), "timeout"))
        for unit_id, failing, status in cases:
            with self.subTest(unit=unit_id):
                unit = unit_report(self, report, unit_id)
                self.assertNotEqual(unit["status"], "pass", unit)
                shards = {shard["index"]: shard for shard in unit["shards"]}
                self.assertEqual(sorted(shards), [0, 1, 2])
                self.assertEqual(shards[failing]["status"], status, unit)
                if status == "fail":
                    self.assertEqual(shards[failing]["exit_code"], 3, unit)
                self.assertEqual({index: shard["status"] for index, shard in shards.items() if index != failing},
                                 {index: "pass" for index in shards if index != failing}, unit)


class ConcurrentLogTest(unittest.TestCase):
    """Concurrent units keep their output in their own log files, as sequential ones do."""

    def test_each_log_holds_only_its_units_lines_with_two_jobs_and_one(self) -> None:
        if runner_refuses_host():
            self.skipTest("All-tests runner refuses execution (exit 3, Linux is required)")
        fixture = RunFixture(self)
        fixture.validator()
        for unit_id in ("alpha", "beta"):
            fixture.shell(unit_id, f"seq -f '{unit_id}-out-%05g' 1 10000\nseq -f '{unit_id}-err-%05g' 1 10000 >&2\n")
        fixture.commit()
        results: dict[str, list[tuple[str, str, str | None]]] = {}
        for jobs in ("2", "1"):
            with self.subTest(jobs=jobs):
                report_dir = fixture.base / f"report-{jobs}"
                result = fixture.run("--jobs", jobs, "--report-dir", str(report_dir))
                self.assertEqual(result.returncode, 0, result.describe())
                for stream in (result.stdout, result.stderr):
                    self.assertFalse(re.search(r"(?:alpha|beta)-(?:out|err)-\d{5}", stream), result.describe())
                report = result.report()
                for unit_id in ("alpha", "beta"):
                    logs = {Path(path).suffix: Path(path) for path in unit_report(self, report, unit_id)["logs"]}
                    for suffix, stream in ((".out", "out"), (".err", "err")):
                        self.assertEqual(logs[suffix].read_text(encoding="utf-8").splitlines(),
                                         [f"{unit_id}-{stream}-{index:05d}" for index in range(1, 10001)])
                if jobs == "2":
                    events = progress_events(result)
                    first_done = next(index for index, (event, _) in enumerate(events) if event == "done")
                    self.assertEqual(len({item for event, item in events[:first_done]}), 2,
                                     "both job slots fill before any unit ends")
                results[jobs] = result.output().results
        self.assertEqual(results.get("2"), results.get("1"), "the unit results are equal")


class ConcurrentOwnershipTest(unittest.TestCase):
    """Leaked processes of a unit stop when it ends while other units still run."""

    def test_a_units_leaked_child_stops_when_it_ends_while_another_unit_runs(self) -> None:
        if runner_refuses_host():
            self.skipTest("All-tests runner refuses execution (exit 3, Linux is required)")
        fixture = RunFixture(self)
        fixture.validator()
        fixture.shell("alpha", fixture.script(
            "setsid @PY@ -I @SLEEPER@ @MARK@/alpha.ready 60 &\n"
            "wait_file @MARK@/alpha.ready\n"
        ))
        fixture.shell("beta", fixture.script(
            "setsid env -i @PY@ -I @SLEEPER@ @MARK@/beta.ready 60 &\n"
            "wait_file @MARK@/beta.ready\n"
        ))
        fixture.shell("gamma", fixture.script(
            "wait_file @MARK@/alpha.ready\n"
            "wait_file @MARK@/beta.ready\n"
            "alpha=$(cat @MARK@/alpha.ready)\n"
            "tries=0\n"
            "while [ \"$(state \"$alpha\")\" != absent ] && [ \"$(state \"$alpha\")\" != Z ]; do\n"
            "    tries=$((tries + 1)); [ \"$tries\" -le 3000 ] || break; sleep 0.02\n"
            "done\n"
            "printf 'alpha=%s\\n' \"$(state \"$alpha\")\" > @MARK@/gamma.observed\n"
            "printf 'beta=%s\\n' \"$(state \"$(cat @MARK@/beta.ready)\")\" >> @MARK@/gamma.observed\n"
        ))
        fixture.commit()
        result, sentinel = ProcessOwnershipTest.run_in_caller_group(
            self, fixture, "--jobs", "4", "--report-dir", str(fixture.base / "report"))
        self.assertEqual(result.returncode, 0, result.describe())
        events = progress_events(result)
        first_done = next(index for index, (event, _) in enumerate(events) if event == "done")
        self.assertEqual({item for event, item in events[:first_done]}, {VALIDATOR_ID, "alpha", "beta", "gamma"},
                         "every unit starts before any ends")
        report = result.report()
        self.assertEqual(set(statuses_of(report).values()), {"pass"})
        during_gamma = read_assignments(fixture.markers / "gamma.observed")
        self.assertIn(during_gamma["alpha"], STOPPED_STATES, "the marked child stops when its unit ends")
        self.assertNotIn(during_gamma["beta"], STOPPED_STATES, "the unmarked child survives until the last unit ends")
        await_stopped(self, {"beta child": fixture.pid("beta.ready")}, time.monotonic() + WATCHDOG_SECONDS,
                      result.describe())
        self.assertEqual(report["leaked_processes"], 2)
        self.assertIn("WARNING: 2 leaked processes stopped", result.stderr.splitlines(), result.describe())
        self.assertEqual(sentinel, ["survived"], "the caller's process group receives no signal")


class ConcurrentInterruptTest(unittest.TestCase):
    """A stop signal stops every running unit and every other owned process in one wave."""

    def test_a_stop_signal_interrupts_every_running_unit_in_one_wave(self) -> None:
        if runner_refuses_host():
            self.skipTest("All-tests runner refuses execution (exit 3, Linux is required)")
        for number, expected in ((signal.SIGINT, 130), (signal.SIGTERM, 143)):
            with self.subTest(signal=number.name):
                fixture = RunFixture(self)
                witness = shlex.quote(str(fixture.program("witness.py", WITNESS_PROGRAM)))
                fixture.validator()
                fixture.units[-1]["expected_seconds"] = 20
                fixture.shell("orphaning", fixture.script(
                    f"setsid env -i @PY@ -I {witness} @MARK@/orphan.ready @MARK@/one.root &\n"
                    "wait_file @MARK@/orphan.ready\n"
                ), expected_seconds=50)
                for unit_id, other, expected_seconds in (("one", "two", 40), ("two", "one", 30)):
                    fixture.shell(unit_id, fixture.script(
                        "trap '' TERM\n"
                        f"printf '%s' \"$$\" > @MARK@/{unit_id}.root\n"
                        f"@PY@ -I {witness} @MARK@/{unit_id}.ready @MARK@/{other}.root &\n"
                        f"wait_file @MARK@/{unit_id}.ready\n"
                        "wait\n"
                    ), expected_seconds=expected_seconds)
                fixture.counter("later", expected_seconds=10)
                fixture.commit()
                report_dir = fixture.base / "report"
                process = subprocess.Popen(
                    [BASH, LAUNCHER_REL, "--jobs", "2", "--report-dir", str(report_dir)], cwd=fixture.root,
                    env=fixture.environment(), stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE, text=True, encoding="utf-8", errors="replace", start_new_session=True,
                )

                def stop_run(process: subprocess.Popen[str] = process) -> None:
                    if process.poll() is None:
                        process.kill()
                    process.communicate()

                self.addCleanup(stop_run)
                wait_for(self, fixture.markers / "one.ready", process)
                wait_for(self, fixture.markers / "two.ready", process)
                owned = {"one root": fixture.pid("one.root"), "one child": fixture.pid("one.ready"),
                         "two root": fixture.pid("two.root"), "two child": fixture.pid("two.ready"),
                         "orphan of an earlier unit": fixture.pid("orphan.ready")}
                sent = time.monotonic()
                os.kill(process.pid, number)
                try:
                    stdout, stderr = process.communicate(timeout=INTERRUPT_SECONDS)
                except subprocess.TimeoutExpired:
                    self.fail(f"the run did not exit within {INTERRUPT_SECONDS:.0f} s of {number.name}")
                result = RunResult(self, process.returncode, stdout, stderr)
                self.assertEqual(process.returncode, expected, result.describe())
                await_stopped(self, owned, sent + INTERRUPT_SECONDS, result.describe())
                for witnessed_by, watched in (("one", "two"), ("two", "one"), ("orphan", "one")):
                    with self.subTest(witness=witnessed_by):
                        lines = (fixture.markers / f"{witnessed_by}.ready.witness").read_text(
                            encoding="utf-8").splitlines()
                        self.assertTrue(lines, f"{witnessed_by} received TERM")
                        name, _, state = lines[0].partition(" ")
                        self.assertEqual(name, "SIGTERM")
                        self.assertNotIn(state, (*STOPPED_STATES, "unknown"),
                                         f"the root of {watched}, which ignores TERM, still ran when "
                                         f"{witnessed_by} received TERM, so both were in one stop wave")
                report = json.loads((report_dir / "report.json").read_text(encoding="utf-8"))
                self.assertEqual(dm3_violations(report), [], result.describe())
                self.assertEqual(report["exit_code"], expected)
                self.assertEqual(statuses_of(report), {VALIDATOR_ID: "not-run", "orphaning": "pass",
                                                       "one": "interrupted", "two": "interrupted",
                                                       "later": "not-run"})
                self.assertEqual(report["leaked_processes"], 1,
                                 "only the orphan outside the running units counts as leaked")
                self.assertEqual(fixture.counts("later"), {"later": 0})


class SequentialOptionTest(unittest.TestCase):
    """--sequential runs one unit at a time in order, a sharded unit as one process, whatever the CPUs."""

    def test_sequential_runs_in_order_without_shards_although_the_default_jobs_are_eight(self) -> None:
        if runner_refuses_host():
            self.skipTest("All-tests runner refuses execution (exit 3, Linux is required)")
        fixture = RunFixture(self)
        add_journaled_validator(fixture, slots=4, expected_seconds=1)
        add_journaled(fixture, "first", expected_seconds=1)
        counter = fixture.markers / "sharded.count"
        fixture.python("sharded", COUNTED_SUITE.replace("@COUNTER@", repr(str(counter))), shards=3,
                       expected_seconds=30)
        add_journaled(fixture, "last", expected_seconds=20)
        fixture.commit()
        order = [VALIDATOR_ID, "first", "sharded", "last"]
        cases = {"sequential": ["--sequential"], "sequential with one job": ["--sequential", "--jobs", "1"],
                 "default jobs": []}
        for index, (name, arguments) in enumerate(cases.items()):
            with self.subTest(case=name):
                fixture.fixture.clear_markers()
                result = run_patched_with(fixture, [*arguments, "--report-dir", str(fixture.base / f"report-{index}")],
                                          default_jobs_environment(fixture),
                                          host=host_settings(fixture, f"system-{index}"), scope=str(fixture.base))
                self.assertEqual(result.returncode, 0, result.describe())
                report = result.report()
                sharded = unit_report(self, report, "sharded")
                if name == "default jobs":
                    self.assertEqual((report["jobs"], report["jobs_source"], report["mode"]),
                                     (8, "default", "parallel"))
                    self.assertEqual(len(fixture.lines("sharded.count")), 3, "three shard processes ran")
                    self.assertEqual(len(sharded["shards"]), 3)
                    self.assertEqual(fixture.lines("validator.jobs"), ["4"])
                    continue
                self.assertEqual((report["jobs"], report["mode"]), (1, "sequential"))
                self.assertEqual(progress_events(result),
                                 [(event, unit_id) for unit_id in order for event in ("start", "done")])
                self.assertEqual(fixture.lines("sharded.count"), ["run"], "the sharded unit runs as one process")
                self.assertEqual(sharded["shards"], [])
                self.assertEqual(fixture.lines("validator.jobs"), ["1"])
                self.assertEqual((report["ceiling"]["verdict"], report["ceiling"]["reason"]),
                                 ("not-enforced", "sequential-fallback"))


class JobsCeilingReasonTest(unittest.TestCase):
    """A jobs override or a host below the reference leaves the exit code to the units."""

    def test_a_jobs_override_is_not_applicable_and_units_decide_the_exit(self) -> None:
        if runner_refuses_host():
            self.skipTest("All-tests runner refuses execution (exit 3, Linux is required)")
        fixture = RunFixture(self)
        fixture.validator()
        gate_unit(fixture)
        fixture.commit()
        reference = host_settings(fixture, "reference-system")
        small = host_settings(fixture, "small-system", cpus=4)
        cases = {
            "option": (["--jobs", "6"], {}, reference, (6, "option"), "jobs-override"),
            "environment": ([], {JOBS_VARIABLE: "6"}, reference, (6, "environment"), "jobs-override"),
            "four usable CPUs": ([], {}, small, (4, "default"), "host-below-reference"),
        }
        for index, ((name, (arguments, variables, host, jobs, reason)), failing) in enumerate(
                itertools.product(cases.items(), (False, True))):
            with self.subTest(case=name, failing=failing):
                set_gate(fixture, failing)
                result = run_patched_with(
                    fixture, [*arguments, "--report-dir", str(fixture.base / f"report-{index}")],
                    default_jobs_environment(fixture, **variables), clock={"monotonic": 2000.000, "boottime": 2000.000},
                    host=host, scope=str(fixture.base))
                self.assertEqual(result.returncode, 1 if failing else 0, result.describe())
                report = result.report()
                self.assertEqual((report["jobs"], report["jobs_source"]), jobs)
                self.assertEqual(report["mode"], "parallel")
                self.assertEqual((report["ceiling"]["verdict"], report["ceiling"]["reason"]),
                                 ("not-applicable", reason))
                self.assertEqual(ceiling_lines(result.stderr), [], result.describe())


class JobsCoverageEquivalenceTest(unittest.TestCase):
    """Reports of the same tests run with one job and with three compare equal to one baseline."""

    def test_reports_with_one_and_three_jobs_both_compare_without_violation(self) -> None:
        if runner_refuses_host():
            self.skipTest("All-tests runner refuses execution (exit 3, Linux is required)")
        fixture = RunFixture(self)
        fixture.validator(baseline_validator(fixture.markers))
        fixture.python("suite", SHARD_TEN_FORM, shards=3)
        fixture.counter("check")
        fixture.commit()
        reports = {jobs: kept_report(self, fixture, f"report-{jobs}", "--jobs", jobs) for jobs in ("1", "3")}
        baseline = fixture.base / "baseline.json"
        written = fixture.run("--write-baseline", str(reports["1"]), str(baseline))
        self.assertEqual(written.returncode, 0, written.describe())
        for jobs, report in reports.items():
            with self.subTest(jobs=jobs):
                compared = fixture.run("--compare-coverage", str(baseline), str(report))
                self.assertEqual(compared.returncode, 0, compared.describe())
                self.assertEqual(compared.stdout, "", compared.describe())
        sharded = json.loads(reports["3"].read_text(encoding="utf-8"))
        self.assertEqual(sharded["mode"], "parallel")
        self.assertEqual(len(unit_report(self, sharded, "suite")["shards"]), 3)


# The contract validator's acceptance scheduler. Fixtures assemble a script from the
# validator's prefix through the line that ends its result helpers, the scheduler between
# its two marker lines, stub groups and the validator's summary block. A stub group is
# registered with `acceptance_group <name> <expression>` and the registered groups run
# with `run_acceptance_groups`; the array `ACCEPTANCE_PARALLEL_GROUPS` names the groups
# classified `parallel`. Reference scripts evaluate the same expressions in order with
# `check "<name>" "$(<expression>)"`, as the validator does without the scheduler. Stub
# groups journal their start and end and hold each other through handshake files in the
# fixture's marks directory; each wait is bounded only as a watchdog.

SCHEDULER_BEGIN = "# >>> acceptance scheduler"
SCHEDULER_END = "# <<< acceptance scheduler"
PARALLEL_TABLE = "ACCEPTANCE_PARALLEL_GROUPS"
SUMMARY_HEADER = b"=== Contract Validation ==="
VERSION_WARNING = b"[WARN] Rules changed after VERSION; update the contract version before release."
VERSION_FIXTURE = "test_contract_version_rule_history_warns_until_version_changes"
WARNING_CALL = "warn_stale_contract_version"
RECORD_MISSING = "acceptance worker record missing"
INVALID_VALIDATOR_JOBS = (*INVALID_JOBS, "", "2 ", "+2", "1.5", "4x")
# Valid counts, including counts above the number of groups, above the clamp and beyond
# any integer width.
VALID_VALIDATOR_JOBS = ("1", "2", "4", "37", "1000", "9" * 40)

# Shell support for stub groups: a bounded wait for a handshake file, a bounded wait for a
# number of started groups, a journal line and the state letter of a process.
STUB_SUPPORT = r'''
stub_wait() {
  local tries=0
  while [ ! -e "$1" ]; do
    tries=$((tries + 1))
    [ "$tries" -le 3000 ] || return 1
    sleep 0.02
  done
}

stub_wait_started() {
  local tries=0 started
  while :; do
    started=(@MARK@/*.started)
    if [ -e "${started[0]}" ] && [ "${#started[@]}" -ge "$1" ]; then
      return 0
    fi
    tries=$((tries + 1))
    [ "$tries" -le 3000 ] || return 1
    sleep 0.02
  done
}

stub_note() {
  printf '%s\n' "$*" >> @MARK@/journal
}

stub_process_state() {
  local state=gone
  if [ -r /proc/self/stat ]; then
    { read -r _ _ state _ < "/proc/$1/stat"; } 2>/dev/null || state=gone
  else
    state=$(ps -p "$1" -o stat=) || state=
    state=${state:0:1}
  fi
  case "$state" in Z|X|'') state=gone ;; esac
  printf '%s\n' "$state"
}

stub_paired() {
  stub_note start "$1"
  : > @MARK@/"$1".started
  if ! stub_wait @MARK@/"$2".started; then
    stub_note end "$1"
    echo "$1 never ran beside $2"
    return 0
  fi
  stub_note end "$1"
  echo pass
}

stub_counted() {
  stub_note start "$1"
  : > @MARK@/"$1".started
  if ! stub_wait_started "$2"; then
    stub_note end "$1"
    echo "$1 never saw $2 started groups"
    return 0
  fi
  stub_note end "$1"
  echo pass
}

stub_alone() {
  stub_note start "$1"
  stub_note end "$1"
  echo pass
}

# A group that waits until $2 groups have started, then stays running until one more group
# has started or 50 polls have passed, so a group started beyond $2 running groups overlaps
# them in the journal. A correct schedule passes after the polls without depending on their
# length; a group that starts after earlier ones ended sees their handshakes and ends at once.
stub_saturating() {
  local tries=0 started
  stub_note start "$1"
  : > @MARK@/"$1".started
  if ! stub_wait_started "$2"; then
    stub_note end "$1"
    echo "$1 never saw $2 started groups"
    return 0
  fi
  while [ "$tries" -lt 50 ]; do
    started=(@MARK@/*.started)
    [ "${#started[@]}" -le "$2" ] || break
    tries=$((tries + 1))
    sleep 0.02
  done
  stub_note end "$1"
  echo pass
}

stub_publish_pid() {
  printf '%s\n' "$BASHPID" > @MARK@/"$1".pid.tmp
  mv @MARK@/"$1".pid.tmp @MARK@/"$1".pid
  : > @MARK@/"$1".ready
}
'''

EARLIER_CHECK = 'check "stub earlier check" "$(stub_note start earlier; stub_note end earlier; echo pass)"\n'
LATER_CHECK = 'check "stub later check" "pass"\n'

# Two detached sleepers. The host must expose their worker marker to the validator
# through ps, which can hide the environment of system executables on macOS.
LEAKING_DEFINITIONS = r'''
stub_leave_sleepers() {
  if [ -r /proc/self/stat ] && command -v setsid >/dev/null; then
    setsid sleep 60 >/dev/null 2>&1 </dev/null &
    printf '%s\n' "$!" > @MARK@/sleep.pid
    setsid bash -c 'trap "" TERM; exec sleep 60' >/dev/null 2>&1 </dev/null &
    printf '%s\n' "$!" > @MARK@/stubborn.pid
    return
  fi
  local program='
import os, signal, sys, time
os.setsid()
if sys.argv[1] == "stubborn":
    signal.signal(signal.SIGTERM, signal.SIG_IGN)
open(sys.argv[2], "wb").close()
time.sleep(60)
'
  @PYTHON@ -I -c "$program" sleep @MARK@/sleep.ready >/dev/null 2>&1 </dev/null &
  printf '%s\n' "$!" > @MARK@/sleep.pid
  @PYTHON@ -I -c "$program" stubborn @MARK@/stubborn.ready >/dev/null 2>&1 </dev/null &
  printf '%s\n' "$!" > @MARK@/stubborn.pid
  stub_wait @MARK@/sleep.ready && stub_wait @MARK@/stubborn.ready
}

stub_leaky_acceptance() {
  stub_note start leaky
  stub_leave_sleepers
  stub_note end leaky
  echo pass
}

stub_steady_acceptance() {
  stub_alone steady
}

stub_hygiene_probe() {
  stub_note start hygiene
  printf 'sleep %s\nstubborn %s\n' "$(stub_process_state "$(cat @MARK@/sleep.pid)")" \
    "$(stub_process_state "$(cat @MARK@/stubborn.pid)")" > @MARK@/hygiene
  stub_note end hygiene
  echo pass
}
'''
LEAKING_GROUPS = (("stub_leaky_acceptance", "stub_leaky_acceptance"),
                  ("stub_steady_acceptance", "stub_steady_acceptance"))

# Groups held in the region until the fixture interrupts the validator.
BLOCKED_DEFINITIONS = r'''
stub_blocked_leaky_acceptance() {
  stub_leave_sleepers
  : > @MARK@/leaky.started
  stub_wait @MARK@/never
  echo 'the leaky group was never interrupted'
}

stub_blocked_acceptance() {
  : > @MARK@/blocked.started
  stub_wait @MARK@/never
  echo 'the blocked group was never interrupted'
}
'''
BLOCKED_GROUPS = (("stub_blocked_leaky_acceptance", "stub_blocked_leaky_acceptance"),
                  ("stub_blocked_acceptance", "stub_blocked_acceptance"))

# Groups writing to both streams, a group whose expression exits nonzero after its result,
# a group with an empty result and a skip. The writer records whether it ran beside the
# quiet group; reference runs create the quiet group's handshake beforehand.
REPLAY_DEFINITIONS = r'''
stub_writer_acceptance() {
  if stub_wait @MARK@/quiet.started; then
    : > @MARK@/writer.overlapped
  fi
  printf 'writer out 1\nwriter out 2\n'
  printf 'writer err 1\nwriter err 2\n' >&2
  return 1
}

stub_quiet_acceptance() {
  : > @MARK@/quiet.started
  printf 'quiet err\n' >&2
  echo pass
}
'''
REPLAY_GROUPS = (
    ("stub_writer_acceptance", "stub_writer_acceptance || echo 'writer group must pass'"),
    ("stub_quiet_acceptance", "stub_quiet_acceptance"),
    ("stub_nonzero_acceptance", "echo pass; exit 3"),
    ("stub_empty_acceptance", "printf 'empty err\\n' >&2; false"),
    ("stub_skipping_acceptance", "echo 'skip: not applicable here'"),
)

# A group whose worker the fixture kills, a partner running beside it and a later group.
KILLED_DEFINITIONS = r'''
stub_partner_acceptance() {
  stub_publish_pid partner
  stub_wait @MARK@/released || { echo 'the partner group was never released'; return 0; }
  echo pass
}

stub_killed_acceptance() {
  stub_publish_pid killed
  stub_wait @MARK@/never
  echo 'the killed group outlived its worker'
}
'''
KILLED_GROUPS = (("stub_partner_acceptance", "stub_partner_acceptance"),
                 ("stub_killed_acceptance", "stub_killed_acceptance"),
                 ("stub_later_acceptance", "stub_alone later"))

# Groups keeping logs for the results file: the middle group writes no log.
LOGGED_DEFINITIONS = r'''
stub_one_acceptance() {
  printf 'one log\n' > "$ACCEPTANCE_GROUP_LOG"
}

stub_three_acceptance() {
  printf 'three log\n' > "$ACCEPTANCE_GROUP_LOG"
}
'''
LOGGED_GROUPS = (("stub_one_acceptance", "stub_one_acceptance && echo pass || echo 'one group must pass'"),
                 ("stub_unlogged_acceptance", "echo pass"),
                 ("stub_three_acceptance", "stub_three_acceptance && echo pass || echo 'three group must pass'"))

# A first group that finishes only after the second, which sleeps.
TIMED_DEFINITIONS = r'''
stub_waiting_acceptance() {
  stub_wait @MARK@/timed.done || { echo 'the timed group never finished'; return 0; }
  echo pass
}

stub_timed_acceptance() {
  sleep @SLEEP@
  : > @MARK@/timed.done
  echo pass
}
'''.replace("@SLEEP@", STUB_SLEEP)
TIMED_GROUPS = (("stub_waiting_acceptance", "stub_waiting_acceptance"),
                ("stub_timed_acceptance", "stub_timed_acceptance"))

# `wait` as bash before 5.1 has it, where `-p` is an invalid option, and groups held until
# the scheduler stops them; the unclassified last group would run alone after them.
OLD_WAIT_DEFINITIONS = r'''
wait() {
  if [ "${1-}" = -n ] && [ "${2-}" = -p ]; then
    printf '%s\n' 'bash: wait: -p: invalid option' >&2
    return 2
  fi
  builtin wait "$@"
}

stub_held() {
  : > @MARK@/"$1".started
  stub_wait @MARK@/never
  echo "the $1 group outlived its worker"
}
'''
HELD_GROUPS = (("stub_first_acceptance", "stub_held first"),
               ("stub_second_acceptance", "stub_held second"),
               ("stub_after_acceptance", "stub_alone after"))

# A group expression that passes only where the scheduler is expected to run it: in a
# worker when STUB_PLACE is `worker`, in the validator shell when it is empty.
PLACED_EXPRESSION = ('[ "${ORCHESTRAIL_ACCEPTANCE_WORKER+worker}" = "$STUB_PLACE" ] && echo pass'
                     ' || echo "ran outside ${STUB_PLACE:-the validator shell}"')


def stub_region(groups: Iterable[tuple[str, str]], parallel: Iterable[str]) -> str:
    """Return the scheduler form of an acceptance region: table, registrations and run."""
    lines = [f"{PARALLEL_TABLE}=({' '.join(shlex.quote(name) for name in parallel)})"]
    lines += [f"acceptance_group {shlex.quote(name)} {shlex.quote(expression)}" for name, expression in groups]
    lines.append("run_acceptance_groups")
    return "\n".join(lines) + "\n"


def stub_checks(groups: Iterable[tuple[str, str]]) -> str:
    """Return the sequential form of the same region: one check per expression, in order."""
    return "".join(f'check {shlex.quote(name)} "$({expression})"\n' for name, expression in groups)


def paired_groups(*names: str) -> tuple[tuple[str, str], ...]:
    """Return groups that each wait until the next name (cyclically) has started."""
    return tuple((f"stub_{name}_acceptance", f"stub_paired {name} {names[(index + 1) % len(names)]}")
                 for index, name in enumerate(names))


def counted_groups(count: int, needed: int) -> tuple[tuple[str, str], ...]:
    """Return `count` groups that each wait until `needed` groups have started."""
    return tuple((f"stub_g{index}_acceptance", f"stub_counted g{index} {needed}") for index in range(1, count + 1))


def saturating_groups(count: int, needed: int) -> tuple[tuple[str, str], ...]:
    """Return `count` groups that each wait until `needed` groups have started and then hold
    until one more has started, so more than `needed` running groups show in the journal."""
    return tuple((f"stub_g{index}_acceptance", f"stub_saturating g{index} {needed}")
                 for index in range(1, count + 1))


def unlimited_cgroup(base: Path) -> dict[str, str]:
    """Write stub cgroup files without a CPU quota under `base` and return the scheduler
    replacements that read them, so the host's own quota leaves the affinity alone."""
    proc_cgroup = base / "proc-self-cgroup"
    proc_cgroup.write_text("0::/stub.slice/stub.scope\n", encoding="utf-8")
    cgroup_root = base / "cgroup"
    (cgroup_root / "stub.slice" / "stub.scope").mkdir(parents=True)
    (cgroup_root / "stub.slice" / "stub.scope" / "cpu.max").write_text("max 100000\n", encoding="utf-8")
    return {"/proc/self/cgroup": str(proc_cgroup), "/sys/fs/cgroup": str(cgroup_root)}


def scheduler_block(test: unittest.TestCase, lines: list[str]) -> tuple[int, int]:
    """Return the indexes of the scheduler's two marker lines."""
    begins = [index for index, line in enumerate(lines) if line.rstrip("\n") == SCHEDULER_BEGIN]
    ends = [index for index, line in enumerate(lines) if line.rstrip("\n") == SCHEDULER_END]
    test.assertEqual(len(begins), 1, f"{VALIDATOR_REL} must hold the line {SCHEDULER_BEGIN!r} exactly once")
    test.assertEqual(len(ends), 1, f"{VALIDATOR_REL} must hold the line {SCHEDULER_END!r} exactly once")
    test.assertLess(begins[0], ends[0], "the scheduler's first marker precedes its last")
    return begins[0], ends[0]


def assemble_scheduler_validator(test: unittest.TestCase, root: Path, results: str,
                                 replacements: dict[str, str] | None = None) -> Path:
    """Write the validator prefix through its result helpers, its scheduler, the results and its summary.

    `replacements` substitutes text inside the scheduler only, such as a host path for a stub.
    """
    source = (SOURCE_ROOT / VALIDATOR_REL).read_text(encoding="utf-8")
    lines = source.splitlines(keepends=True)
    helpers = [index for index, line in enumerate(lines) if line.rstrip("\n") == RESULT_HELPERS_MARKER]
    test.assertEqual(len(helpers), 1, f"{VALIDATOR_REL} must hold the line {RESULT_HELPERS_MARKER!r} exactly once")
    begin, end = scheduler_block(test, lines)
    test.assertGreater(begin, helpers[0], "the scheduler follows the result helpers")
    summary = source.rfind(VALIDATOR_SUMMARY)
    test.assertNotEqual(summary, -1, f"{VALIDATOR_REL} has no summary block")
    block = "".join(lines[begin:end + 1])
    for old, new in (replacements or {}).items():
        block = block.replace(old, new)
    path = root / VALIDATOR_REL
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(lines[:helpers[0] + 1]) + block + results + "\n"
                    + source[summary:], encoding="utf-8")
    copy_tmpdir_helper(root)
    return path


def result_lines(stdout: bytes) -> list[bytes]:
    return [line for line in stdout.splitlines() if line.startswith(RESULT_LINE_PREFIXES)]


def completed_of(process: subprocess.Popen[bytes], stdout: bytes, stderr: bytes) -> subprocess.CompletedProcess[bytes]:
    return subprocess.CompletedProcess(process.args, process.returncode, stdout, stderr)


def stop_process_group(process: subprocess.Popen[bytes]) -> None:
    """Cleanup: kill a started validator's process group if it still runs, and close its pipes."""
    if process.poll() is None:
        with contextlib.suppress(OSError):
            os.killpg(process.pid, signal.SIGKILL)
    with contextlib.suppress(subprocess.TimeoutExpired, ValueError):
        process.communicate(timeout=WATCHDOG_SECONDS)


def ancestry(test: unittest.TestCase, pid: int, top: int) -> list[int]:
    """Return the process ids from `pid` up to and including its ancestor `top`."""
    chain = [pid]
    while chain[-1] != top:
        try:
            parent = int(subprocess.check_output(["ps", "-p", str(chain[-1]), "-o", "ppid="]))
        except (OSError, subprocess.CalledProcessError):
            test.fail(f"process {chain[-1]} ended while its ancestry was read: {chain}")
        if parent == 0:
            test.fail(f"process {pid} does not descend from the validator {top}: {chain}")
        chain.append(parent)
    return chain


class SchedulerFixture(ValidatorFixture):
    """A validator fixture whose stub groups journal and hand off through a marks directory."""

    def __init__(self, test: unittest.TestCase) -> None:
        super().__init__(test)
        self.marks = self.base / "marks"
        self.marks.mkdir()
        test.addCleanup(stop_leftover_processes, test, self.base)

    def text(self, body: str) -> str:
        return (STUB_SUPPORT + body).replace("@PYTHON@", shlex.quote(sys.executable)).replace(
            "@MARK@", shlex.quote(str(self.marks)))

    def assemble_scheduler(self, body: str, replacements: dict[str, str] | None = None) -> None:
        assemble_scheduler_validator(self.test, self.root, self.text(body), replacements)

    def assemble_reference(self, body: str) -> None:
        assemble_validator(self.test, self.root, self.text(body))

    def environment(self, **variables: str) -> dict[str, str]:
        environment = scrubbed_environment(
            HOME=str(self.home), XDG_CONFIG_HOME=str(self.home / ".config"), TMPDIR=str(self.tmp),
            **variables,
        )
        environment.pop("ORCHESTRAIL_HYGIENE_DENYLIST", None)
        environment.pop("ORCHESTRAIL_ACCEPTANCE_WORKER", None)
        return environment

    def execute(self, *arguments: str, merged: bool = False, cpus: list[int] | None = None,
                wrapper: Iterable[str] = (), **variables: str) -> subprocess.CompletedProcess[bytes]:
        """Run the script to its end; `merged` sends stderr into stdout, `cpus` sets its affinity,
        `wrapper` runs it through a launcher command."""
        preexec = None if cpus is None else (lambda: os.sched_setaffinity(0, cpus))
        completed = subprocess.run(
            [*wrapper, BASH, str(self.script), *arguments], cwd=self.base, env=self.environment(**variables),
            stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT if merged else subprocess.PIPE,
            timeout=WATCHDOG_SECONDS, preexec_fn=preexec,
        )
        if completed.stderr is None:
            completed.stderr = b""
        return completed

    def start(self, **variables: str) -> subprocess.Popen[bytes]:
        """Start the script in its own session and process group."""
        process = subprocess.Popen(
            [BASH, str(self.script)], cwd=self.base, env=self.environment(**variables),
            stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE, start_new_session=True,
        )
        self.test.addCleanup(stop_process_group, process)
        return process

    def journal(self) -> list[str]:
        path = self.marks / JOURNAL
        return path.read_text(encoding="utf-8").splitlines() if path.exists() else []

    def pid(self, name: str) -> int:
        return int((self.marks / f"{name}.pid").read_text(encoding="utf-8").strip())

    def stale_version_history(self) -> None:
        """Make the checkout a repository whose rules changed after its last VERSION change."""
        def git(*arguments: str) -> None:
            subprocess.run([GIT, *arguments], cwd=self.root, env=git_environment(), check=True,
                           capture_output=True, timeout=WATCHDOG_SECONDS)

        (self.root / "VERSION").write_text("0.9.0\n", encoding="utf-8")
        git("init", "-q")
        git("add", "VERSION")
        git("commit", "-q", "--no-gpg-sign", "-m", "version")
        (self.root / "rules").mkdir()
        (self.root / "rules" / "contract-fixture.md").write_text("Fixture rule.\n", encoding="utf-8")
        git("add", "rules")
        git("commit", "-q", "--no-gpg-sign", "-m", "rule change")


class ValidatorSchedulerSourceTest(unittest.TestCase):
    """The validator holds its scheduler between markers and reads the job count before any result."""

    def test_the_scheduler_lies_between_its_markers_after_the_result_helpers(self) -> None:
        lines = (SOURCE_ROOT / VALIDATOR_REL).read_text(encoding="utf-8").splitlines(keepends=True)
        begin, end = scheduler_block(self, lines)
        helpers = [index for index, line in enumerate(lines) if line.rstrip("\n") == RESULT_HELPERS_MARKER]
        self.assertEqual(len(helpers), 1)
        self.assertGreater(begin, helpers[0], "the scheduler follows the result helpers")
        block = "".join(lines[begin:end + 1])
        for name in ("acceptance_group", "run_acceptance_groups"):
            self.assertRegex(block, rf"(?m)^{name}\(\) \{{$", f"the scheduler defines {name}")

    def test_the_validator_reads_the_job_count_after_the_warning_and_before_the_first_result(self) -> None:
        lines = (SOURCE_ROOT / VALIDATOR_REL).read_text(encoding="utf-8").splitlines()
        warnings = [index for index, line in enumerate(lines) if line == WARNING_CALL]
        self.assertEqual(len(warnings), 1, "one standalone version-warning call")
        first_result = next(index for index, line in enumerate(lines) if line.startswith('check "'))
        readers = [index for index, line in enumerate(lines)
                   if JOBS_VARIABLE in line and not line.lstrip().startswith("#")]
        self.assertTrue(readers, f"the validator reads {JOBS_VARIABLE}")
        self.assertGreater(min(readers), warnings[0], f"{JOBS_VARIABLE} is read after the version warning")
        self.assertLess(min(readers), first_result, f"{JOBS_VARIABLE} is read before the first result")


class ValidatorJobCountTest(unittest.TestCase):
    """The default path validates ORCHESTRAIL_TEST_JOBS after the warning; focused flags ignore it."""

    BODY = (EARLIER_CHECK
            + stub_region(paired_groups("first", "second"), ["stub_first_acceptance", "stub_second_acceptance"])
            + LATER_CHECK)

    def test_an_invalid_job_count_exits_2_naming_the_variable_before_any_result(self) -> None:
        fixture = SchedulerFixture(self)
        fixture.assemble_scheduler(self.BODY)
        for value in INVALID_VALIDATOR_JOBS:
            with self.subTest(value=value):
                completed = fixture.execute(ORCHESTRAIL_TEST_JOBS=value)
                self.assertEqual(completed.returncode, 2, describe_run(completed))
                self.assertIn(JOBS_VARIABLE.encode(), completed.stderr, describe_run(completed))
                self.assertEqual(result_lines(completed.stdout), [], describe_run(completed))
                self.assertNotIn(SUMMARY_HEADER, completed.stdout)
                self.assertEqual(fixture.journal(), [], "no result or group ran")

    def test_the_job_count_error_follows_the_version_warning(self) -> None:
        fixture = SchedulerFixture(self)
        fixture.assemble_scheduler(self.BODY)
        fixture.stale_version_history()
        warned = fixture.execute(ORCHESTRAIL_TEST_JOBS="2")
        self.assertEqual(warned.returncode, 0, describe_run(warned))
        self.assertIn(VERSION_WARNING, warned.stderr.splitlines(), "the fixture's history makes the validator warn")
        (fixture.marks / JOURNAL).unlink()
        for path in fixture.marks.glob("*.started"):
            path.unlink()

        completed = fixture.execute(ORCHESTRAIL_TEST_JOBS="x")

        self.assertEqual(completed.returncode, 2, describe_run(completed))
        lines = completed.stderr.splitlines()
        self.assertIn(VERSION_WARNING, lines, describe_run(completed))
        errors = [index for index, line in enumerate(lines) if JOBS_VARIABLE.encode() in line]
        self.assertTrue(errors, describe_run(completed))
        self.assertLess(lines.index(VERSION_WARNING), errors[0], "the job count error follows the warning")
        self.assertEqual(result_lines(completed.stdout), [], describe_run(completed))
        self.assertEqual(fixture.journal(), [], "no result or group ran")

    def test_valid_job_counts_run_every_result_like_sequential_checks(self) -> None:
        groups = (("stub_first_acceptance", "stub_alone first"), ("stub_second_acceptance", "stub_alone second"))
        reference = SchedulerFixture(self)
        reference.assemble_reference(EARLIER_CHECK + stub_checks(groups) + LATER_CHECK)
        expected = reference.execute()
        self.assertEqual(expected.returncode, 0, describe_run(expected))
        fixture = SchedulerFixture(self)
        fixture.assemble_scheduler(EARLIER_CHECK + stub_region(groups, [name for name, _ in groups]) + LATER_CHECK)
        for value in VALID_VALIDATOR_JOBS:
            with self.subTest(value=value):
                with contextlib.suppress(FileNotFoundError):
                    (fixture.marks / JOURNAL).unlink()
                completed = fixture.execute(ORCHESTRAIL_TEST_JOBS=value)
                self.assertEqual(completed.stdout, expected.stdout, describe_run(completed))
                self.assertEqual(completed.stderr, expected.stderr, describe_run(completed))
                self.assertEqual(completed.returncode, expected.returncode, describe_run(completed))
                self.assertEqual(sorted(fixture.journal()),
                                 sorted(["start earlier", "end earlier", "start first", "end first",
                                         "start second", "end second"]), "every group ran once")

    def test_an_explicit_job_count_bounds_the_running_groups(self) -> None:
        groups = saturating_groups(3, 2)
        fixture = SchedulerFixture(self)
        fixture.assemble_scheduler(stub_region(groups, [name for name, _ in groups]))
        completed = fixture.execute(ORCHESTRAIL_TEST_JOBS="2")
        self.assertEqual(completed.returncode, 0, describe_run(completed))
        self.assertEqual(result_lines(completed.stdout), [f"[PASS] {name}".encode() for name, _ in groups])
        states = journal_states(self, fixture.journal())
        self.assertEqual(max(len(state) for state in states), 2, states)

    def test_the_default_job_count_follows_the_usable_cpus_up_to_four(self) -> None:
        try:
            os.sched_getaffinity(0)
        except (AttributeError, NotImplementedError):
            self.skipTest("CPU affinity unavailable (sched_getaffinity)")
        except OSError as error:
            if error.errno != errno.ENOSYS:
                raise
            self.skipTest("CPU affinity unavailable (sched_getaffinity)")
        cpus = sorted(os.sched_getaffinity(0))
        if len(cpus) < 2:
            self.skipTest("two usable CPUs are needed")
        cases = [(2, saturating_groups(3, 2), 2)]
        if len(cpus) >= 6:
            cases.append((6, saturating_groups(5, 4), 4))
        for usable, groups, expected in cases:
            with self.subTest(usable_cpus=usable):
                fixture = SchedulerFixture(self)
                fixture.assemble_scheduler(stub_region(groups, [name for name, _ in groups]),
                                           unlimited_cgroup(fixture.base))
                completed = fixture.execute(cpus=cpus[:usable])
                self.assertEqual(completed.returncode, 0, describe_run(completed))
                self.assertEqual(result_lines(completed.stdout), [f"[PASS] {name}".encode() for name, _ in groups])
                states = journal_states(self, fixture.journal())
                self.assertEqual(max(len(state) for state in states), expected, states)

    def test_the_default_job_count_follows_the_cgroup_cpu_quota(self) -> None:
        try:
            os.sched_getaffinity(0)
        except (AttributeError, NotImplementedError):
            self.skipTest("CPU affinity unavailable (sched_getaffinity)")
        except OSError as error:
            if error.errno != errno.ENOSYS:
                raise
            self.skipTest("CPU affinity unavailable (sched_getaffinity)")
        cpus = sorted(os.sched_getaffinity(0))
        if len(cpus) < 3:
            self.skipTest("three usable CPUs are needed")
        # (cpu.max, affinity CPUs, groups, expected running groups): the quota rounded up
        # bounds the affinity; no quota or a quota above the affinity leaves the affinity.
        cases = (("200000 100000\n", 3, saturating_groups(3, 2), 2),
                 ("150000 100000\n", 3, saturating_groups(3, 2), 2),
                 ("max 100000\n", 3, saturating_groups(4, 3), 3),
                 ("800000 100000\n", 2, saturating_groups(3, 2), 2))
        for quota, usable, groups, expected in cases:
            with self.subTest(cpu_max=quota.strip(), affinity_cpus=usable):
                fixture = SchedulerFixture(self)
                proc_cgroup = fixture.base / "proc-self-cgroup"
                proc_cgroup.write_text("1:net_cls:/\n0::/stub.slice/stub.scope\n", encoding="utf-8")
                cgroup_root = fixture.base / "cgroup"
                (cgroup_root / "stub.slice" / "stub.scope").mkdir(parents=True)
                (cgroup_root / "stub.slice" / "stub.scope" / "cpu.max").write_text(quota, encoding="utf-8")
                fixture.assemble_scheduler(stub_region(groups, [name for name, _ in groups]), {
                    "/proc/self/cgroup": str(proc_cgroup), "/sys/fs/cgroup": str(cgroup_root),
                })
                completed = fixture.execute(cpus=cpus[:usable])
                self.assertEqual(completed.returncode, 0, describe_run(completed))
                self.assertEqual(result_lines(completed.stdout), [f"[PASS] {name}".encode() for name, _ in groups])
                states = journal_states(self, fixture.journal())
                self.assertEqual(max(len(state) for state in states), expected, states)

    def test_the_default_job_count_follows_a_live_cgroup_cpu_quota(self) -> None:
        try:
            os.sched_getaffinity(0)
        except (AttributeError, NotImplementedError):
            self.skipTest("CPU affinity unavailable (sched_getaffinity)")
        except OSError as error:
            if error.errno != errno.ENOSYS:
                raise
            self.skipTest("CPU affinity unavailable (sched_getaffinity)")
        cpus = sorted(os.sched_getaffinity(0))
        if len(cpus) < 3:
            self.skipTest("three usable CPUs are needed")
        launcher = shutil.which("systemd-run")
        if launcher is None:
            self.skipTest("systemd-run is not available")
        wrapper = [launcher, "--user", "--scope", "--quiet", "--property=CPUQuota=200%", "--"]
        try:
            probe = subprocess.run(
                [*wrapper, "sh", "-c", 'cat "/sys/fs/cgroup$(sed -n "s/^0:://p" /proc/self/cgroup)/cpu.max"'],
                stdin=subprocess.DEVNULL, capture_output=True, timeout=WATCHDOG_SECONDS,
            )
        except (OSError, subprocess.TimeoutExpired) as error:
            self.skipTest(f"a user scope with a CPU quota cannot be started: {error}")
        if probe.returncode != 0 or probe.stdout.split() != [b"200000", b"100000"]:
            self.skipTest(f"a user scope with a CPU quota cannot be started: {describe_run(probe)}")
        groups = saturating_groups(3, 2)
        fixture = SchedulerFixture(self)
        fixture.assemble_scheduler(stub_region(groups, [name for name, _ in groups]))
        completed = fixture.execute(wrapper=wrapper, cpus=cpus)
        self.assertEqual(completed.returncode, 0, describe_run(completed))
        self.assertEqual(result_lines(completed.stdout), [f"[PASS] {name}".encode() for name, _ in groups])
        states = journal_states(self, fixture.journal())
        self.assertEqual(max(len(state) for state in states), 2, states)

    def test_focused_flags_ignore_an_invalid_job_count(self) -> None:
        flags = FOCUSED_FLAG.findall((SOURCE_ROOT / VALIDATOR_REL).read_text(encoding="utf-8"))
        self.assertIn("--git-rails-only", flags)
        fixture = ValidatorFixture(self)
        fixture.copy()
        for flag in flags:
            plain = fixture.run(flag)
            for value in ("x", "0"):
                with self.subTest(flag=flag, value=value):
                    completed = fixture.run(flag, ORCHESTRAIL_TEST_JOBS=value)
                    self.assertEqual(completed.stdout, plain.stdout, describe_run(completed))
                    self.assertEqual(completed.stderr, plain.stderr, describe_run(completed))
                    self.assertEqual(completed.returncode, plain.returncode, describe_run(completed))

    def test_the_version_warning_fixture_passes_with_its_prefix_digest_unchanged(self) -> None:
        source = (SOURCE_ROOT / VALIDATOR_REL).read_text(encoding="utf-8")
        calls = list(re.finditer(rf"^{WARNING_CALL}$", source, re.MULTILINE))
        self.assertEqual(len(calls), 1, "one standalone version-warning call")
        pinned = re.findall(r"expected_prefix_sha256='([0-9a-f]{64})'", source)
        self.assertEqual(len(pinned), 1, "the version-warning fixture pins one prefix digest")
        self.assertEqual(hashlib.sha256(source[:calls[0].end()].encode("utf-8")).hexdigest(), pinned[0],
                         "no byte before the version-warning call changed")
        lines = source.splitlines(keepends=True)
        start = lines.index(f"{VERSION_FIXTURE}() (\n")
        end = lines.index(")\n", start)
        fixture = ValidatorFixture(self)
        fixture.copy()
        rules = fixture.root / "rules"
        rules.mkdir()
        shutil.copy2(SOURCE_ROOT / "rules" / "contract-run-log.md", rules / "contract-run-log.md")
        script = ("".join(lines[start:end + 1]) + f"cd {shlex.quote(str(fixture.root))}\n"
                  + f"{VERSION_FIXTURE} && echo pass || echo 'the version-warning fixture failed'\n")
        environment = scrubbed_environment(HOME=str(fixture.home), TMPDIR=str(fixture.tmp))
        completed = subprocess.run([BASH, "-c", script], cwd=fixture.base, env=environment,
                                   stdin=subprocess.DEVNULL, capture_output=True, timeout=WATCHDOG_SECONDS)
        self.assertEqual(completed.stdout.splitlines()[-1:], [b"pass"], describe_run(completed))


class ValidatorSchedulerContainmentTest(unittest.TestCase):
    """The region follows earlier results, hygiene follows every group tree, signals stop every tree."""

    def test_the_region_follows_earlier_results_and_hygiene_follows_every_group_tree(self) -> None:
        fixture = SchedulerFixture(self)
        fixture.assemble_scheduler(
            EARLIER_CHECK + LEAKING_DEFINITIONS + stub_region(LEAKING_GROUPS, [name for name, _ in LEAKING_GROUPS])
            + 'check "stub hygiene" "$(stub_hygiene_probe)"\n'
        )

        completed = fixture.execute(ORCHESTRAIL_TEST_JOBS="4")

        self.assertEqual(completed.returncode, 0, describe_run(completed))
        self.assertEqual(result_lines(completed.stdout), [
            b"[PASS] stub earlier check", b"[PASS] stub_leaky_acceptance", b"[PASS] stub_steady_acceptance",
            b"[PASS] stub hygiene",
        ])
        journal = fixture.journal()
        journal_states(self, journal)
        earlier_end, hygiene_start = journal.index("end earlier"), journal.index("start hygiene")
        groups = [index for index, line in enumerate(journal) if line.split(" ", 1)[1] in ("leaky", "steady")]
        self.assertEqual(len(groups), 4, journal)
        self.assertTrue(all(earlier_end < index < hygiene_start for index in groups), journal)
        self.assertEqual((fixture.marks / "hygiene").read_text(encoding="utf-8"), "sleep gone\nstubborn gone\n",
                         "every group descendant ended before hygiene started")
        for name in ("sleep", "stubborn"):
            self.assertIn(process_state(fixture.pid(name)), STOPPED_STATES, f"no {name} process remains")
        self.assertEqual(fixture_processes(fixture.base), [])

    def test_a_signal_mid_region_stops_every_group_tree_without_a_summary(self) -> None:
        cases = (("SIGINT to the validator", signal.SIGINT, False, 130),
                 ("SIGTERM to the validator", signal.SIGTERM, False, 143),
                 ("SIGINT to its process group", signal.SIGINT, True, 130))
        for name, number, group, status in cases:
            with self.subTest(signal=name):
                fixture = SchedulerFixture(self)
                fixture.assemble_scheduler(
                    EARLIER_CHECK + LEAKING_DEFINITIONS + BLOCKED_DEFINITIONS
                    + stub_region(BLOCKED_GROUPS, [group_name for group_name, _ in BLOCKED_GROUPS]) + LATER_CHECK
                )
                process = fixture.start(ORCHESTRAIL_TEST_JOBS="4")
                wait_for_handshake(self, fixture.marks / "leaky.started", process)
                wait_for_handshake(self, fixture.marks / "blocked.started", process)
                sleepers = {name: fixture.pid(name) for name in ("sleep", "stubborn")}

                if group:
                    os.killpg(process.pid, number)
                else:
                    os.kill(process.pid, number)
                stdout, stderr = process.communicate(timeout=WATCHDOG_SECONDS)

                completed = completed_of(process, stdout, stderr)
                self.assertEqual(process.returncode, status, describe_run(completed))
                self.assertNotIn(SUMMARY_HEADER, stdout, describe_run(completed))
                self.assertNotIn(b"stub later check", stdout, describe_run(completed))
                for sleeper, pid in sleepers.items():
                    self.assertIn(process_state(pid), STOPPED_STATES, f"no {sleeper} process remains")
                self.assertEqual(fixture_processes(fixture.base), [])


class ValidatorSchedulerReplayTest(unittest.TestCase):
    """Worker groups replay their streams at their blocks; a missing worker record is a failure."""

    BODY = EARLIER_CHECK + REPLAY_DEFINITIONS + "@REGION@" + LATER_CHECK

    def reference_and_scheduled(self) -> tuple[SchedulerFixture, SchedulerFixture]:
        reference = SchedulerFixture(self)
        reference.assemble_reference(self.BODY.replace("@REGION@", stub_checks(REPLAY_GROUPS)))
        (reference.marks / "quiet.started").touch()
        scheduled = SchedulerFixture(self)
        scheduled.assemble_scheduler(self.BODY.replace(
            "@REGION@", stub_region(REPLAY_GROUPS, [name for name, _ in REPLAY_GROUPS])))
        return reference, scheduled

    def test_group_streams_replay_at_their_blocks_like_sequential_checks(self) -> None:
        reference, scheduled = self.reference_and_scheduled()
        expected = reference.execute()
        self.assertEqual(expected.returncode, 1, describe_run(expected))

        completed = scheduled.execute(ORCHESTRAIL_TEST_JOBS="4")

        self.assertTrue((scheduled.marks / "writer.overlapped").exists(), "the writer ran beside the quiet group")
        self.assertEqual(completed.stdout, expected.stdout, describe_run(completed))
        self.assertEqual(completed.stderr, expected.stderr, describe_run(completed))
        self.assertEqual(completed.returncode, 1, describe_run(completed))
        self.assertIn(b"[FAIL] stub_writer_acceptance: writer out 1\nwriter out 2\nwriter group must pass\n",
                      completed.stdout)
        self.assertIn(b"writer err 1\nwriter err 2\n", completed.stderr)
        self.assertIn(b"[PASS] stub_nonzero_acceptance\n", completed.stdout,
                      "a nonzero expression is an ordinary result")
        self.assertNotIn(RECORD_MISSING.encode(), completed.stdout)

    def test_merged_streams_keep_each_group_line_at_its_block(self) -> None:
        reference, scheduled = self.reference_and_scheduled()
        expected = reference.execute(merged=True)

        completed = scheduled.execute(merged=True, ORCHESTRAIL_TEST_JOBS="4")

        self.assertEqual(completed.stdout, expected.stdout, describe_run(completed))
        output = completed.stdout
        order = [b"[PASS] stub earlier check", b"writer err 1", b"[FAIL] stub_writer_acceptance", b"quiet err",
                 b"[PASS] stub_quiet_acceptance", b"empty err", b"[FAIL] stub_empty_acceptance"]
        positions = [output.find(text) for text in order]
        self.assertNotIn(-1, positions, describe_run(completed))
        self.assertEqual(positions, sorted(positions), describe_run(completed))

    def test_a_killed_worker_reports_a_missing_record_and_later_groups_run(self) -> None:
        fixture = SchedulerFixture(self)
        fixture.assemble_scheduler(EARLIER_CHECK + KILLED_DEFINITIONS
                                   + stub_region(KILLED_GROUPS, ["stub_partner_acceptance", "stub_killed_acceptance"])
                                   + LATER_CHECK)
        process = fixture.start(ORCHESTRAIL_TEST_JOBS="4")
        wait_for_handshake(self, fixture.marks / "partner.ready", process)
        wait_for_handshake(self, fixture.marks / "killed.ready", process)
        killed_chain = ancestry(self, fixture.pid("killed"), process.pid)
        shared = set(ancestry(self, fixture.pid("partner"), process.pid))
        index = next(index for index, pid in enumerate(killed_chain) if pid in shared)
        self.assertGreater(index, 0, f"the killed group runs in a process of its own: {killed_chain}")

        os.kill(killed_chain[index - 1], signal.SIGKILL)
        (fixture.marks / "released").touch()
        stdout, stderr = process.communicate(timeout=WATCHDOG_SECONDS)

        completed = completed_of(process, stdout, stderr)
        self.assertEqual(process.returncode, 1, describe_run(completed))
        self.assertEqual(result_lines(stdout), [
            b"[PASS] stub earlier check", b"[PASS] stub_partner_acceptance",
            f"[FAIL] stub_killed_acceptance: {RECORD_MISSING}".encode(), b"[PASS] stub_later_acceptance",
            b"[PASS] stub later check",
        ], describe_run(completed))
        self.assertIn(SUMMARY_HEADER + b"\n  Passed: 4\n  Failed: 1\n", stdout, describe_run(completed))
        self.assertIn("start later", fixture.journal())
        self.assertEqual(fixture_processes(fixture.base), [])

    def test_worker_groups_keep_results_records_and_group_logs_in_order(self) -> None:
        reference = SchedulerFixture(self)
        reference.assemble_reference(EARLIER_CHECK + LOGGED_DEFINITIONS + stub_checks(LOGGED_GROUPS) + LATER_CHECK)
        scheduled = SchedulerFixture(self)
        scheduled.assemble_scheduler(EARLIER_CHECK + LOGGED_DEFINITIONS
                                     + stub_region(LOGGED_GROUPS, [name for name, _ in LOGGED_GROUPS]) + LATER_CHECK)
        runs = {}
        for name, fixture, variables in (("reference", reference, {}),
                                         ("scheduled", scheduled, {JOBS_VARIABLE: "4"})):
            results = fixture.outputs / "results.bin"
            completed = fixture.execute(ORCHESTRAIL_TEST_RESULTS=str(results), **variables)
            self.assertEqual(completed.returncode, 0, describe_run(completed))
            groups = Path(f"{results}.groups")
            runs[name] = (completed.stdout, results.read_bytes(),
                          {path.name: path.read_bytes() for path in sorted(groups.iterdir())})

        self.assertEqual(runs["scheduled"], runs["reference"])
        self.assertEqual(runs["scheduled"][2], {
            "01.log": b"one log\n", "02.log": b"three log\n",
            "index.tsv": b"01\tstub_one_acceptance\n02\tstub_three_acceptance\n",
        })

    def test_a_worker_group_reports_its_own_duration(self) -> None:
        fixture = SchedulerFixture(self)
        fixture.assemble_scheduler('check "stub earlier check" "pass"\n' + TIMED_DEFINITIONS
                                   + stub_region(TIMED_GROUPS, [name for name, _ in TIMED_GROUPS]))

        completed = fixture.execute(ORCHESTRAIL_TEST_JOBS="4", ORCHESTRAIL_TEST_TIMINGS="1")

        self.assertEqual(completed.returncode, 0, describe_run(completed))
        plain = without_time_lines(completed.stdout)
        marked = [b"<time>" if TIME_MS_LINE.fullmatch(line) else line for line in completed.stdout.splitlines()]
        self.assertEqual(marked, expected_time_positions(plain), describe_run(completed))
        times = time_values(completed.stdout)
        self.assertEqual(len(times), 3, describe_run(completed))
        for index in (1, 2):
            self.assertGreaterEqual(times[index], STUB_MIN_TIME_MS,
                                    f"result {index} ran for at least {STUB_SLEEP} s but reports {times[index]} ms")


class ValidatorSchedulerWaitTest(unittest.TestCase):
    """Workers need `wait -n -p`: before bash 5.1 groups run inline; a failing wait ends the region."""

    def test_before_bash_5_1_every_group_runs_in_the_validator_shell(self) -> None:
        groups = (("stub_first_acceptance", PLACED_EXPRESSION), ("stub_second_acceptance", PLACED_EXPRESSION))
        for version, place in (((4, 4), ""), ((5, 0), ""), ((5, 1), "worker"), ((6, 0), "worker")):
            with self.subTest(bash=version):
                fixture = SchedulerFixture(self)
                fixture.assemble_scheduler(
                    f"STUB_BASH_VERSINFO=({version[0]} {version[1]} 0 1 release stub)\nSTUB_PLACE={place}\n"
                    + stub_region(groups, [name for name, _ in groups]),
                    {"BASH_VERSINFO": "STUB_BASH_VERSINFO"},
                )
                completed = fixture.execute(ORCHESTRAIL_TEST_JOBS="4")
                self.assertEqual(completed.returncode, 0, describe_run(completed))
                self.assertEqual(result_lines(completed.stdout), [f"[PASS] {name}".encode() for name, _ in groups],
                                 describe_run(completed))

    def test_a_persistent_wait_failure_fails_the_region_instead_of_spinning(self) -> None:
        fixture = SchedulerFixture(self)
        fixture.assemble_scheduler(EARLIER_CHECK + OLD_WAIT_DEFINITIONS
                                   + stub_region(HELD_GROUPS, ["stub_first_acceptance", "stub_second_acceptance"])
                                   + LATER_CHECK)
        process = fixture.start(ORCHESTRAIL_TEST_JOBS="4")
        try:
            stdout, stderr = process.communicate(timeout=WATCHDOG_SECONDS)
        except subprocess.TimeoutExpired:
            self.fail("watchdog: the acceptance region kept waiting for its workers after every wait failed")

        completed = completed_of(process, stdout, stderr)
        self.assertEqual(process.returncode, 1, describe_run(completed))
        self.assertEqual(result_lines(stdout), [
            b"[PASS] stub earlier check",
            *(f"[FAIL] {name}: {RECORD_MISSING}".encode() for name, _ in HELD_GROUPS),
            b"[PASS] stub later check",
        ], describe_run(completed))
        self.assertIn(SUMMARY_HEADER + b"\n  Passed: 2\n  Failed: 3\n", stdout, describe_run(completed))
        self.assertNotIn("start after", fixture.journal(), "no group starts after the wait failed")
        self.assertEqual(fixture_processes(fixture.base), [])


class ValidatorSchedulerClassificationTest(unittest.TestCase):
    """A group absent from the parallel table never runs beside another group."""

    def test_an_unclassified_group_never_runs_beside_another_group(self) -> None:
        paired = paired_groups("alpha", "beta")
        solo = ("stub_solo_acceptance", "stub_saturating solo 1")
        for order in ((*paired, solo), (solo, *paired)):
            with self.subTest(order=[name for name, _ in order]):
                fixture = SchedulerFixture(self)
                fixture.assemble_scheduler(stub_region(order, [name for name, _ in paired]))

                completed = fixture.execute(ORCHESTRAIL_TEST_JOBS="4")

                self.assertEqual(completed.returncode, 0, describe_run(completed))
                self.assertEqual(result_lines(completed.stdout), [f"[PASS] {name}".encode() for name, _ in order])
                states = journal_states(self, fixture.journal())
                self.assertTrue(overlapped(states, "alpha", "beta"), states)
                self.assertTrue(all(len(state) == 1 for state in states if "solo" in state), states)

    def test_without_classified_groups_every_group_runs_alone(self) -> None:
        groups = tuple((f"stub_{name}_acceptance", f"stub_saturating {name} 1") for name in ("one", "two", "three"))
        fixture = SchedulerFixture(self)
        fixture.assemble_scheduler(stub_region(groups, []))

        completed = fixture.execute(ORCHESTRAIL_TEST_JOBS="4")

        self.assertEqual(completed.returncode, 0, describe_run(completed))
        self.assertEqual(result_lines(completed.stdout), [f"[PASS] {name}".encode() for name, _ in groups])
        states = journal_states(self, fixture.journal())
        self.assertEqual(max(len(state) for state in states), 1, states)


FIRST_TABLE = "ACCEPTANCE_FIRST_GROUPS"

# Three groups of which the last is declared first. The earlier ones prove the start order
# through a handshake: alpha waits until the declared group has started, and beta passes only
# when it has, so with two jobs beta passes only if the declared group took a slot before it.
FIRST_DEFINITIONS = r'''
stub_first_alpha() {
  if stub_wait @MARK@/declared.started; then
    stub_alone alpha
  else
    echo 'alpha never saw the declared group start'
  fi
}

stub_first_beta() {
  if [ -e @MARK@/declared.started ]; then
    stub_alone beta
  else
    echo 'beta started before the declared group'
  fi
}

stub_first_declared() {
  stub_note start declared
  : > @MARK@/declared.started
  stub_note end declared
  echo pass
}
'''
FIRST_GROUPS = (("stub_alpha_acceptance", "stub_first_alpha"),
                ("stub_beta_acceptance", "stub_first_beta"),
                ("stub_declared_acceptance", "stub_first_declared"))
INVALID_FIRST_GROUPS = {
    "a name that is not registered": ["stub_missing_acceptance"],
    "a group named twice": ["stub_two_acceptance", "stub_two_acceptance"],
}


def first_region(groups: Iterable[tuple[str, str]], first: Iterable[str]) -> str:
    """Return the scheduler form of a region whose every group is parallel, with a first-groups list."""
    groups = tuple(groups)
    return (f"{FIRST_TABLE}=({' '.join(shlex.quote(name) for name in first)})\n"
            + stub_region(groups, [name for name, _ in groups]))


class ValidatorSchedulerFirstGroupTest(unittest.TestCase):
    """Groups declared first start before the other groups; results still print in registration order."""

    def test_a_declared_first_group_starts_before_earlier_registered_groups(self) -> None:
        reference = SchedulerFixture(self)
        reference.assemble_reference(EARLIER_CHECK + FIRST_DEFINITIONS + stub_checks(FIRST_GROUPS) + LATER_CHECK)
        (reference.marks / "declared.started").touch()
        expected = reference.execute()
        self.assertEqual(expected.returncode, 0, describe_run(expected))
        fixture = SchedulerFixture(self)
        fixture.assemble_scheduler(EARLIER_CHECK + FIRST_DEFINITIONS
                                   + first_region(FIRST_GROUPS, ["stub_declared_acceptance"]) + LATER_CHECK)

        completed = fixture.execute(ORCHESTRAIL_TEST_JOBS="2")

        self.assertEqual(result_lines(completed.stdout), [
            b"[PASS] stub earlier check", *(f"[PASS] {name}".encode() for name, _ in FIRST_GROUPS),
            b"[PASS] stub later check",
        ], describe_run(completed))
        self.assertEqual(completed.stdout, expected.stdout, describe_run(completed))
        self.assertEqual(completed.returncode, 0, describe_run(completed))
        journal = fixture.journal()
        self.assertLess(journal.index("start declared"), journal.index("start beta"), journal)

    def test_with_one_job_a_declared_first_group_runs_in_registration_order_in_the_validator_shell(self) -> None:
        groups = tuple((f"stub_{name}_acceptance", f"stub_note start {name}; stub_note end {name}; {PLACED_EXPRESSION}")
                       for name in ("one", "two", "three"))
        runs = {}
        for case, first in (("without a list", []), ("with the last group first", ["stub_three_acceptance"])):
            with self.subTest(case=case):
                fixture = SchedulerFixture(self)
                fixture.assemble_scheduler(EARLIER_CHECK + "STUB_PLACE=\n" + first_region(groups, first) + LATER_CHECK)
                completed = fixture.execute(ORCHESTRAIL_TEST_JOBS="1")
                self.assertEqual(completed.returncode, 0, describe_run(completed))
                self.assertEqual(fixture.journal(), ["start earlier", "end earlier",
                                                     "start one", "end one", "start two", "end two",
                                                     "start three", "end three"])
                runs[case] = completed.stdout
        self.assertEqual(runs["with the last group first"], runs["without a list"])

    def test_a_first_group_that_is_not_registered_or_named_twice_exits_2_before_any_group_runs(self) -> None:
        groups = tuple((f"stub_{name}_acceptance", f"stub_alone {name}") for name in ("one", "two"))
        for case, first in INVALID_FIRST_GROUPS.items():
            for jobs in ("1", "4"):
                with self.subTest(case=case, jobs=jobs):
                    fixture = SchedulerFixture(self)
                    fixture.assemble_scheduler(EARLIER_CHECK + first_region(groups, first) + LATER_CHECK)
                    completed = fixture.execute(ORCHESTRAIL_TEST_JOBS=jobs)
                    self.assertEqual(completed.returncode, 2, describe_run(completed))
                    self.assertIn(b"ERROR: ", completed.stderr, describe_run(completed))
                    self.assertIn(first[-1].encode(), completed.stderr, describe_run(completed))
                    self.assertEqual(result_lines(completed.stdout), [b"[PASS] stub earlier check"],
                                     describe_run(completed))
                    self.assertNotIn(SUMMARY_HEADER, completed.stdout, describe_run(completed))
                    self.assertEqual(fixture.journal(), ["start earlier", "end earlier"], "no group ran")




# A group written as its literal result text: the two lines a sequential region holds.
LITERAL_GROUPS = (
    'check "stub_quoted_acceptance" \\\n'
    '  "$(printf \'%s\\n\' \'a ) "b" $c\' | grep -qF \') "b" $c\' && stub_alone quoted || echo \'quotes must survive\')"\n',
    'check "stub_failing_acceptance" \\\n'
    '  "$(stub_alone failing >/dev/null; echo \'a failure: (kept) "as is"\')"\n',
)
MALFORMED_LITERAL_GROUPS = {
    "no line": "",
    "one line": 'check "stub_one_acceptance" \\\n',
    "three lines": 'check "stub_three_acceptance" \\\n  "$(echo pass)"\n  "$(echo pass)"\n',
    "an empty name": 'check "" \\\n  "$(echo pass)"\n',
    "a name with an expansion": 'check "stub_$HOME" \\\n  "$(echo pass)"\n',
    "no line continuation": 'check "stub_open_acceptance"\n  "$(echo pass)"\n',
    "an empty expression": 'check "stub_empty_acceptance" \\\n  "$()"\n',
    "an unquoted expression": 'check "stub_bare_acceptance" \\\n  $(echo pass)\n',
    "another command": 'echo "stub_other_acceptance" \\\n  "$(echo pass)"\n',
}


def literal_group(text: str) -> str:
    """Return the scheduler form of a literal result: its text unchanged in a quoted here-document."""
    return f"acceptance_literal_group <<'GROUP'\n{text}GROUP\n"


class ValidatorSchedulerLiteralGroupTest(unittest.TestCase):
    """A group registered from its literal result text runs that result unchanged; any other text stops the run."""

    def test_a_literal_group_prints_what_its_literal_result_prints(self) -> None:
        names = ["stub_quoted_acceptance", "stub_failing_acceptance"]
        reference = SchedulerFixture(self)
        reference.assemble_reference(EARLIER_CHECK + "".join(LITERAL_GROUPS) + LATER_CHECK)
        expected = reference.execute()
        self.assertEqual(result_lines(expected.stdout), [
            b"[PASS] stub earlier check", b"[PASS] stub_quoted_acceptance",
            b'[FAIL] stub_failing_acceptance: a failure: (kept) "as is"', b"[PASS] stub later check",
        ], describe_run(expected))
        for jobs in ("1", "4"):
            with self.subTest(jobs=jobs):
                fixture = SchedulerFixture(self)
                fixture.assemble_scheduler(EARLIER_CHECK + f"{PARALLEL_TABLE}=({' '.join(names)})\n"
                                           + "".join(map(literal_group, LITERAL_GROUPS))
                                           + "run_acceptance_groups\n" + LATER_CHECK)
                completed = fixture.execute(ORCHESTRAIL_TEST_JOBS=jobs)
                self.assertEqual(completed.stdout, expected.stdout, describe_run(completed))
                self.assertEqual(completed.returncode, expected.returncode, describe_run(completed))

    def test_malformed_literal_group_text_exits_2_before_any_group_runs(self) -> None:
        for case, text in MALFORMED_LITERAL_GROUPS.items():
            for jobs in ("1", "4"):
                with self.subTest(case=case, jobs=jobs):
                    fixture = SchedulerFixture(self)
                    fixture.assemble_scheduler(EARLIER_CHECK + literal_group(LITERAL_GROUPS[0]) + literal_group(text)
                                               + "run_acceptance_groups\n" + LATER_CHECK)
                    completed = fixture.execute(ORCHESTRAIL_TEST_JOBS=jobs)
                    self.assertEqual(completed.returncode, 2, describe_run(completed))
                    self.assertIn(b"ERROR: ", completed.stderr, describe_run(completed))
                    self.assertIn(b"acceptance group", completed.stderr, describe_run(completed))
                    self.assertEqual(result_lines(completed.stdout), [b"[PASS] stub earlier check"],
                                     describe_run(completed))
                    self.assertNotIn(SUMMARY_HEADER, completed.stdout, describe_run(completed))
                    self.assertNotIn("start quoted", fixture.journal(), "no group ran")


# The real acceptance region. Fixtures assemble the validator's prefix, its scheduler and its
# acceptance region, copied unchanged from the line after the end of the public identity
# checks up to the tracked hygiene result, and replace every test program that the region runs
# with a stub. A stub journals its run and then follows its plan: handshake files to await or
# create, bytes to print, its standard input to read and its exit status. The groups, their
# order and their programs come from a one-job run with a results file, in which each stub
# records how many results were written before it ran.

REGION_START = "# ── End public identity smoke checks"
REGION_END = "hygiene_tracked_tree_result() {"
REGION_PROGRAM = re.compile(r"tests/[A-Za-z0-9_.-]+\.(?:py|sh)")
REGION_FUNCTION = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*\(\) \{\n.*?^\}$", re.M | re.S)
REGION_TABLE = re.compile(rf"^{PARALLEL_TABLE}=\(([^)]*)\)$", re.M)
WORKER_VARIABLE = "ORCHESTRAIL_ACCEPTANCE_WORKER"
COVERAGE_BASELINE_REL = "scripts/test-coverage-baseline.json"
BASELINE_RECORD_REL = "docs/analysis/2026-12-04-test-suite-baseline.md"
PROPOSED_CLASSIFICATION = "## Proposed parallel classification of acceptance groups"
# Lines a failing stub prints; every wrapper excerpt is shorter.
FAILURE_LINES = tuple(f"stub failure line {number}".encode() for number in range(1, 81))
# Lines of every byte except NUL and newline, each with a numbered prefix.
NOISE_LINES = tuple(f"noise {number} ".encode() + bytes(value for value in range(1, 256) if value != 10)
                    for number in range(1, 41))
STDIN_BYTES = b"validator input\n" * 1024

# A stub test program. `$1` names the program; its plan files sit in the marks directory.
STUB_PROGRAM = r'''#!/bin/bash
program="$1"
plan=@MARK@/plan/"$program"
records=0
if [ -n "${ORCHESTRAIL_TEST_RESULTS-}" ] && [ -f "$ORCHESTRAIL_TEST_RESULTS" ]; then
  mapfile -d '' recorded < "$ORCHESTRAIL_TEST_RESULTS"
  records="${#recorded[@]}"
fi
place=inline
[ -z "${ORCHESTRAIL_ACCEPTANCE_WORKER+set}" ] || place=worker
supervised=no
runs=("${TMPDIR:-/tmp}"/validator-acceptance.*)
[ ! -e "${runs[0]}" ] || supervised=yes
printf '%s\t%s\t%s\t%s\n' "$program" "$records" "$place" "$supervised" >> @MARK@/runs
if [ -n "${STUB_ANCESTRY-}" ]; then
  pid=$$
  while [ "$pid" -gt 1 ]; do
    if [ -r /proc/self/stat ]; then
      { IFS= read -r stat < "/proc/$pid/stat"; } 2>/dev/null || break
      rest="${stat##*[)]}"
      read -r -a fields <<< "$rest"
      mapfile -d '' -t arguments < "/proc/$pid/cmdline"
      parent="${fields[1]}" group="${fields[2]}" command="${arguments[*]}"
    else
      read -r parent group command < <(ps -ww -p "$pid" -o ppid=,pgid=,command=) || break
    fi
    printf '%s\t%s\t%s\t%s\n' "$pid" "$parent" "$group" "$command" >> @MARK@/ancestry/"$program"
    pid="$parent"
  done
fi
printf 'start %s\n' "$program" >> @MARK@/journal
if [ -f "$plan.stdin" ]; then
  wc -c > @MARK@/"$program".stdin
fi
if [ -f "$plan.wait" ]; then
  while IFS= read -r awaited; do
    if [ -n "${STUB_NEEDS_WORKER-}" ] && [ "$place" != worker ]; then
      printf '%s waited for %s outside a worker\n' "$program" "${awaited##*/}"
      printf 'end %s\n' "$program" >> @MARK@/journal
      exit 1
    fi
    tries=0
    while [ ! -e "$awaited" ]; do
      tries=$((tries + 1))
      if [ "$tries" -gt 3000 ]; then
        printf '%s was never released by %s\n' "$program" "${awaited##*/}"
        printf 'end %s\n' "$program" >> @MARK@/journal
        exit 1
      fi
      sleep 0.02
    done
  done < "$plan.wait"
fi
[ ! -f @MARK@/every.stderr ] || cat -- @MARK@/every.stderr >&2
[ ! -f "$plan.stdout" ] || cat -- "$plan.stdout"
[ ! -f "$plan.stderr" ] || cat -- "$plan.stderr" >&2
printf 'end %s\n' "$program" >> @MARK@/journal
if [ -f "$plan.touch" ]; then
  while IFS= read -r path; do
    : > "$path"
  done < "$plan.touch"
fi
status=0
[ ! -f "$plan.status" ] || read -r status < "$plan.status"
exit "$status"
'''
PYTHON_STUB = "import os\nimport sys\n\nos.execv({bash!r}, [{bash!r}, {program!r}, os.path.basename(sys.argv[0])])\n"
SHELL_STUB = 'exec {bash} {program} "${{0##*/}}"\n'


def real_region(test: unittest.TestCase) -> str:
    """Return the validator's acceptance region: the lines between its two anchors."""
    lines = (SOURCE_ROOT / VALIDATOR_REL).read_text(encoding="utf-8").splitlines(keepends=True)
    starts = [index for index, line in enumerate(lines) if line.startswith(REGION_START)]
    ends = [index for index, line in enumerate(lines) if line.startswith(REGION_END)]
    test.assertEqual(len(starts), 1, f"{VALIDATOR_REL} must hold one line starting {REGION_START!r}")
    test.assertEqual(len(ends), 1, f"{VALIDATOR_REL} must hold one line starting {REGION_END!r}")
    test.assertLess(starts[0], ends[0], "the region's anchors are in order")
    return "".join(lines[starts[0] + 1:ends[0]])


def parallel_tables(region: str) -> list[list[str]]:
    """Return the names of every parallel table assignment in the region, comments removed."""
    tables = []
    for match in REGION_TABLE.finditer(region):
        text = "\n".join(line.split("#", 1)[0] for line in match.group(1).splitlines())
        tables.append(re.findall(r"[A-Za-z_][A-Za-z0-9_]*", text))
    return tables


def baseline_group_names() -> list[str]:
    baseline = json.loads((SOURCE_ROOT / COVERAGE_BASELINE_REL).read_text(encoding="utf-8"))
    return [group["name"] for group in baseline["validator_groups"]]


def result_names(stdout: bytes) -> list[str]:
    """Return the description of every result line, without a failure's message."""
    names = []
    for line in result_lines(stdout):
        text = line[len(b"[PASS] "):].decode("utf-8", "replace")
        names.append(text.split(": ", 1)[0] if line.startswith(b"[FAIL] ") else text)
    return names


def failure_block(stdout: bytes, name: str) -> list[bytes]:
    """Return the lines of the result block that starts with `[FAIL] <name>: `."""
    lines = stdout.split(b"\n")
    starts = [index for index, line in enumerate(lines) if line.startswith(f"[FAIL] {name}: ".encode())]
    if len(starts) != 1:
        return []
    block = [lines[starts[0]][len(f"[FAIL] {name}: "):]]
    for line in lines[starts[0] + 1:]:
        if line.startswith(RESULT_LINE_PREFIXES) or line in (b"", SUMMARY_HEADER):
            break
        block.append(line)
    return block


def excerpt_length(test: unittest.TestCase, region: str, program: str) -> int | None:
    """Return the `tail -n` length of the region function that runs `program`, if it keeps an excerpt."""
    for function in REGION_FUNCTION.finditer(region):
        if f"tests/{program}" in function.group(0):
            lengths = re.findall(r"tail -n (\d+)", function.group(0))
            test.assertLessEqual(len(set(lengths)), 1, function.group(0))
            return int(lengths[0]) if lengths else None
    return None


class RegionMap:
    """The groups of the real region in order, with the stub programs each runs in order."""

    def __init__(self, names: list[str], programs: list[list[str]]) -> None:
        self.names = names
        self.programs = programs

    def every_program(self) -> list[str]:
        return [program for group in self.programs for program in group]


class RealRegionFixture(SchedulerFixture):
    """A validator fixture holding the real acceptance region and a stub for each of its programs."""

    def __init__(self, test: unittest.TestCase) -> None:
        super().__init__(test)
        self.plans = self.marks / "plan"
        self.plans.mkdir()
        (self.marks / "ancestry").mkdir()
        self.program = self.base / "stub-program.sh"
        self.count = 0
        self.region = real_region(test)

    def assemble_region(self) -> None:
        assemble_scheduler_validator(self.test, self.root, self.region)
        self.program.write_text(STUB_PROGRAM.replace("@MARK@", shlex.quote(str(self.marks))), encoding="utf-8")
        self.program.chmod(0o755)
        programs = sorted(set(REGION_PROGRAM.findall(self.script.read_text(encoding="utf-8"))))
        self.test.assertTrue(programs, "the region runs test programs")
        for relative in programs:
            path = self.root / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            if relative.endswith(".py"):
                path.write_text(PYTHON_STUB.format(bash=BASH, program=str(self.program)), encoding="utf-8")
            else:
                path.write_text(SHELL_STUB.format(bash=shlex.quote(BASH), program=shlex.quote(str(self.program))),
                                encoding="utf-8")

    def plan(self, program: str, *, wait: Iterable[Path] = (), touch: Iterable[Path] = (),
             stdout: bytes | None = None, status: int | None = None, stdin: bool = False) -> None:
        """Add to a stub's plan: await files, create files at its end, print, read stdin, exit."""
        base = self.plans / program
        if wait:
            with open(f"{base}.wait", "a", encoding="utf-8") as handle:
                handle.writelines(f"{path}\n" for path in wait)
        if touch:
            with open(f"{base}.touch", "a", encoding="utf-8") as handle:
                handle.writelines(f"{path}\n" for path in touch)
        if stdout is not None:
            Path(f"{base}.stdout").write_bytes(stdout)
        if status is not None:
            Path(f"{base}.status").write_text(f"{status}\n", encoding="utf-8")
        if stdin:
            Path(f"{base}.stdin").touch()

    def fresh(self) -> None:
        """Remove the journals and handshakes of an earlier run; keep the plans."""
        for path in self.marks.iterdir():
            if path == self.plans:
                continue
            if path.is_dir():
                shutil.rmtree(path)
                path.mkdir()
            else:
                path.unlink()

    def run(self, jobs: str, *, stdin: bytes | None = None,
            **variables: str) -> tuple[subprocess.CompletedProcess[bytes], int, Path]:
        """Run the script with a fresh results file; return the run, the validator's pid and the file."""
        self.count += 1
        results = self.outputs / f"results-{self.count}.bin"
        process = subprocess.Popen(
            [BASH, str(self.script)], cwd=self.base,
            env=self.environment(ORCHESTRAIL_TEST_JOBS=jobs, ORCHESTRAIL_TEST_RESULTS=str(results), **variables),
            stdin=subprocess.DEVNULL if stdin is None else subprocess.PIPE,
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, start_new_session=True,
        )
        self.test.addCleanup(stop_process_group, process)
        try:
            stdout, stderr = process.communicate(stdin, timeout=WATCHDOG_SECONDS)
        except subprocess.TimeoutExpired:
            self.test.fail(f"watchdog: the validator with {jobs} jobs did not finish")
        return completed_of(process, stdout, stderr), process.pid, results

    def runs(self) -> list[list[str]]:
        """Return each stub run as [program, results written before it, inline|worker, supervised]."""
        path = self.marks / "runs"
        return [line.split("\t") for line in path.read_text(encoding="utf-8").splitlines()] if path.exists() else []

    def chain(self, program: str) -> list[tuple[int, int, int, str]]:
        """Return a stub's (pid, parent, process group, command line) from itself up to init."""
        path = self.marks / "ancestry" / program
        rows = []
        for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
            pid, parent, group, command = line.split("\t", 3)
            rows.append((int(pid), int(parent), int(group), command))
        return rows


_REGION_MAPS: dict[str, RegionMap] = {}


def region_map(test: unittest.TestCase) -> RegionMap:
    """Return the real region's groups and programs, read once per validator source from a one-job run."""
    digest = hashlib.sha256((SOURCE_ROOT / VALIDATOR_REL).read_bytes()).hexdigest()
    if digest not in _REGION_MAPS:
        fixture = RealRegionFixture(test)
        fixture.assemble_region()
        completed, _, results = fixture.run("1")
        test.assertEqual(completed.returncode, 0, describe_run(completed))
        records = results.read_bytes().split(b"\0")
        test.assertEqual(records[-1], b"", "every results record ends with NUL")
        names = [record.split(b"\t", 1)[1].decode("utf-8") for record in records[:-1]]
        test.assertEqual(names, baseline_group_names(), "the region runs the exact baseline group sequence")
        programs: list[list[str]] = [[] for _ in names]
        for program, before, _, _ in fixture.runs():
            programs[int(before)].append(program)
        test.assertTrue(all(programs), f"every group runs a stub program: {programs}")
        _REGION_MAPS[digest] = RegionMap(names, programs)
    return _REGION_MAPS[digest]


def parallel_window(test: unittest.TestCase, mapping: RegionMap, size: int) -> list[int]:
    """Return the first `size` consecutive groups in the parallel table, or the first `size` groups
    while the region holds no table (the table itself is checked on its own)."""
    tables = parallel_tables(real_region(test))
    if not tables:
        return list(range(size))
    parallel = set(tables[0])
    for start in range(len(mapping.names) - size + 1):
        if all(mapping.names[index] in parallel for index in range(start, start + size)):
            return list(range(start, start + size))
    test.fail(f"the parallel table holds no {size} consecutive groups: {tables[0]}")


def stub_counts(fixture: RealRegionFixture) -> dict[str, int]:
    counts: dict[str, int] = {}
    for row in fixture.runs():
        counts[row[0]] = counts.get(row[0], 0) + 1
    return counts


class ValidatorRealRegionTest(unittest.TestCase):
    """The real acceptance groups run through the scheduler: in order, once, and alike with one or four jobs."""

    def assert_same_runs(self, single: subprocess.CompletedProcess[bytes], single_results: Path,
                         multiple: subprocess.CompletedProcess[bytes], multiple_results: Path) -> None:
        self.assertEqual(multiple.stdout, single.stdout, describe_run(multiple))
        self.assertEqual(multiple.stderr, single.stderr, describe_run(multiple))
        self.assertEqual(multiple.returncode, single.returncode, describe_run(multiple))
        self.assertEqual(multiple_results.read_bytes(), single_results.read_bytes())

    def assert_workers(self, fixture: RealRegionFixture) -> None:
        places = {row[0]: row[2] for row in fixture.runs()}
        self.assertTrue(places, "stub programs ran")
        self.assertEqual(sorted(program for program, place in places.items() if place != "worker"), [],
                         "with four jobs every group runs in a worker")

    def test_groups_ending_in_reverse_order_print_in_order_like_one_job(self) -> None:
        mapping = region_map(self)
        window = parallel_window(self, mapping, 4)
        fixture = RealRegionFixture(self)
        fixture.assemble_region()
        failing = next((index for index in window
                        if excerpt_length(self, fixture.region, mapping.programs[index][-1])), None)
        self.assertIsNotNone(failing, "a group in the window keeps a wrapper excerpt")
        length = excerpt_length(self, fixture.region, mapping.programs[failing][-1])
        ended = {index: fixture.marks / f"group-{index}.ended" for index in window}
        for position, index in enumerate(window):
            later = [ended[window[position + 1]]] if position + 1 < len(window) else []
            fixture.plan(mapping.programs[index][-1], wait=later, touch=[ended[index]])
        fixture.plan(mapping.programs[failing][-1], stdout=b"\n".join(FAILURE_LINES) + b"\n", status=1)

        for path in ended.values():
            path.touch()
        single, _, single_results = fixture.run("1")
        single_counts = stub_counts(fixture)
        fixture.fresh()
        multiple, _, multiple_results = fixture.run("4", STUB_NEEDS_WORKER="1")

        self.assert_workers(fixture)
        self.assert_same_runs(single, single_results, multiple, multiple_results)
        self.assertEqual(multiple.returncode, 1, describe_run(multiple))
        self.assertEqual(result_names(multiple.stdout), mapping.names, describe_run(multiple))
        self.assertIn(SUMMARY_HEADER + f"\n  Passed: {len(mapping.names) - 1}\n  Failed: 1\n".encode(),
                      multiple.stdout, describe_run(multiple))
        block = failure_block(multiple.stdout, mapping.names[failing])
        self.assertEqual(block[:length], list(FAILURE_LINES[-length:]), describe_run(multiple))
        self.assertEqual(len(block), length + 1, f"the excerpt and one reason line: {block}")
        expected_counts = {program: 1 for program in mapping.every_program()}
        self.assertEqual(single_counts, expected_counts, "every stub ran once with one job")
        self.assertEqual(stub_counts(fixture), expected_counts, "every stub ran once with four jobs")
        journal = fixture.journal()
        ends = [journal.index(f"end {mapping.programs[index][-1]}") for index in window]
        self.assertEqual(ends, sorted(ends, reverse=True), f"the window's groups ended in reverse order: {journal}")

    def test_one_job_runs_every_group_in_the_validator_shell_with_the_four_job_stdout(self) -> None:
        mapping = region_map(self)
        fixture = RealRegionFixture(self)
        fixture.assemble_region()

        single, validator, single_results = fixture.run("1", STUB_ANCESTRY="1")

        self.assertEqual(single.returncode, 0, describe_run(single))
        rows = fixture.runs()
        self.assertEqual(sorted(row[0] for row in rows), sorted(mapping.every_program()))
        self.assertEqual([row for row in rows if row[2:] != ["inline", "no"]], [],
                         "with one job no group runs in a worker and no worker directory exists")
        for program in mapping.every_program():
            chain = fixture.chain(program)
            pids = [row[0] for row in chain]
            with self.subTest(program=program):
                self.assertIn(validator, pids, f"the stub descends from the validator: {chain}")
                top = chain[pids.index(validator)]
                between = chain[:pids.index(validator)]
                self.assertEqual([row for row in between if row[2] != validator], [],
                                 "every process from the stub up to the validator is in its process group")
                self.assertEqual([row for row in between[1:] if row[3] != top[3]], [],
                                 "every parent below the validator is the validator's shell forked")

        fixture.fresh()
        multiple, validator, multiple_results = fixture.run("4", STUB_ANCESTRY="1")

        self.assert_workers(fixture)
        self.assert_same_runs(single, single_results, multiple, multiple_results)
        for program in mapping.every_program():
            chain = fixture.chain(program)
            pids = [row[0] for row in chain]
            with self.subTest(program=program, jobs=4):
                self.assertIn(validator, pids, f"the stub descends from the validator: {chain}")
                self.assertTrue([row for row in chain[:pids.index(validator)] if row[2] != validator],
                                f"with four jobs the stub runs in a worker's process group: {chain}")

    def test_binary_noise_on_both_streams_replays_byte_for_byte(self) -> None:
        mapping = region_map(self)
        fixture = RealRegionFixture(self)
        fixture.assemble_region()
        failing = next((index for index, programs in enumerate(mapping.programs)
                        if excerpt_length(self, fixture.region, programs[-1])), None)
        self.assertIsNotNone(failing, "a group keeps a wrapper excerpt")
        length = excerpt_length(self, fixture.region, mapping.programs[failing][-1])
        (fixture.marks / "every.stderr").write_bytes(NOISE_LINES[0] + b"\n")
        fixture.plan(mapping.programs[failing][-1], stdout=b"\n".join(NOISE_LINES) + b"\n", status=1)

        single, _, single_results = fixture.run("1")
        noise = (fixture.marks / "every.stderr").read_bytes()
        fixture.fresh()
        (fixture.marks / "every.stderr").write_bytes(noise)
        multiple, _, multiple_results = fixture.run("4")

        self.assert_workers(fixture)
        self.assert_same_runs(single, single_results, multiple, multiple_results)
        self.assertEqual(failure_block(multiple.stdout, mapping.names[failing])[:length],
                         list(NOISE_LINES[-length:]), describe_run(multiple))
        self.assertIn(NOISE_LINES[0] + b"\n", multiple.stderr, "a streaming group's noise reaches stderr")

    def test_failing_programs_in_every_wrapper_form_keep_results_and_the_summary(self) -> None:
        mapping = region_map(self)
        fixture = RealRegionFixture(self)
        fixture.assemble_region()
        chosen: dict[int, str] = {}
        looped = next(index for index, programs in enumerate(mapping.programs) if len(programs) > 2)
        chosen[looped] = mapping.programs[looped][0]
        chained = next(index for index, programs in enumerate(mapping.programs)
                       if len(programs) > 2 and index not in chosen
                       and excerpt_length(self, fixture.region, programs[0]))
        chosen[chained] = mapping.programs[chained][len(mapping.programs[chained]) // 2]
        shell = next(index for index, programs in enumerate(mapping.programs)
                     if index not in chosen and programs[0].endswith(".sh"))
        chosen[shell] = mapping.programs[shell][0]
        last = len(mapping.programs) - 1
        self.assertNotIn(last, chosen)
        chosen[last] = mapping.programs[last][-1]
        for program in chosen.values():
            fixture.plan(program, stdout=b"\n".join(FAILURE_LINES) + b"\n", status=1)

        single, _, single_results = fixture.run("1")
        single_counts = stub_counts(fixture)
        fixture.fresh()
        multiple, _, multiple_results = fixture.run("4")

        self.assert_workers(fixture)
        self.assert_same_runs(single, single_results, multiple, multiple_results)
        self.assertEqual(multiple.returncode, 1, describe_run(multiple))
        failed = [name for line, name in zip(result_lines(multiple.stdout), result_names(multiple.stdout))
                  if line.startswith(b"[FAIL] ")]
        self.assertEqual(failed, [mapping.names[index] for index in sorted(chosen)], describe_run(multiple))
        self.assertEqual(result_names(multiple.stdout), mapping.names, describe_run(multiple))
        self.assertIn(SUMMARY_HEADER + f"\n  Passed: {len(mapping.names) - len(chosen)}\n  Failed: {len(chosen)}\n"
                      .encode(), multiple.stdout, describe_run(multiple))
        self.assertEqual(stub_counts(fixture), single_counts, "the same stubs ran once with one and four jobs")

    def test_groups_read_no_validator_input_with_one_or_four_jobs(self) -> None:
        mapping = region_map(self)
        fixture = RealRegionFixture(self)
        fixture.assemble_region()
        readers = (mapping.programs[0][0], mapping.programs[-1][-1])
        for program in readers:
            fixture.plan(program, stdin=True)

        single, _, single_results = fixture.run("1", stdin=STDIN_BYTES)
        single_reads = {program: (fixture.marks / f"{program}.stdin").read_text(encoding="utf-8").strip()
                        for program in readers}
        fixture.fresh()
        multiple, _, multiple_results = fixture.run("4", stdin=STDIN_BYTES)
        multiple_reads = {program: (fixture.marks / f"{program}.stdin").read_text(encoding="utf-8").strip()
                          for program in readers}

        self.assertEqual(single_reads, {program: "0" for program in readers},
                         "with one job a group reads no byte of the validator's input")
        self.assertEqual(multiple_reads, {program: "0" for program in readers},
                         "with four jobs a group reads no byte of the validator's input")
        self.assert_workers(fixture)
        self.assert_same_runs(single, single_results, multiple, multiple_results)

    def test_the_parallel_table_names_only_groups_the_baseline_record_classifies_parallel(self) -> None:
        tables = parallel_tables(real_region(self))
        self.assertEqual(len(tables), 1, f"the acceptance region assigns {PARALLEL_TABLE} once")
        table = tables[0]
        self.assertTrue(table, "the table names at least one group")
        self.assertEqual(len(table), len(set(table)), f"no group is named twice: {table}")
        groups = baseline_group_names()
        self.assertEqual([name for name in table if name not in groups], [], "the table names only acceptance groups")
        record = (SOURCE_ROOT / BASELINE_RECORD_REL).read_text(encoding="utf-8")
        self.assertEqual(record.count(PROPOSED_CLASSIFICATION), 1, BASELINE_RECORD_REL)
        section = record.split(PROPOSED_CLASSIFICATION, 1)[1].split("\n## ", 1)[0]
        proposed = set(re.findall(r"`(test_[a-z_]+)`", section))
        self.assertEqual([name for name in table if name not in proposed], [],
                         "the table names only groups the resource inventory classifies parallel")


FIRST_TABLE_ASSIGNMENT = re.compile(rf"^{FIRST_TABLE}=\(([^)]*)\)$", re.M)
GIT_RAILS_GROUP = "test_git_rails_acceptance"
STATE_TOOL_GROUP = "test_state_tool_acceptance"


def first_tables(region: str) -> list[list[str]]:
    """Return the names of every first-groups assignment in the region, comments removed."""
    tables = []
    for match in FIRST_TABLE_ASSIGNMENT.finditer(region):
        text = "\n".join(line.split("#", 1)[0] for line in match.group(1).splitlines())
        tables.append(re.findall(r"[A-Za-z_][A-Za-z0-9_]*", text))
    return tables


class ValidatorRealRegionFirstGroupTest(unittest.TestCase):
    """The real region starts git-rails and then the state tool before the other groups."""

    def test_the_region_declares_git_rails_then_the_state_tool_first_from_the_parallel_table(self) -> None:
        region = real_region(self)
        self.assertEqual(first_tables(region), [[GIT_RAILS_GROUP, STATE_TOOL_GROUP]],
                         f"the acceptance region assigns {FIRST_TABLE} once")
        tables = parallel_tables(region)
        self.assertEqual(len(tables), 1, f"the acceptance region assigns {PARALLEL_TABLE} once")
        self.assertEqual([name for name in (GIT_RAILS_GROUP, STATE_TOOL_GROUP) if name not in tables[0]], [],
                         "the groups declared first are parallel groups")

    def test_the_declared_groups_start_before_later_groups_and_print_in_registration_order(self) -> None:
        mapping = region_map(self)
        rails = mapping.names.index(GIT_RAILS_GROUP)
        state = mapping.names.index(STATE_TOOL_GROUP)
        involved = (0, 1, 2, rails, state)
        for index in involved:
            for program in mapping.programs[index]:
                self.assertEqual(sum(program in programs for programs in mapping.programs), 1,
                                 f"{program} belongs to {mapping.names[index]} alone")
        fixture = RealRegionFixture(self)
        fixture.assemble_region()
        # The first two registered groups and the state tool hold their slots until git-rails
        # has run, so with four jobs no third group can start before both declared groups did.
        released = fixture.marks / "git-rails.ended"
        fixture.plan(mapping.programs[rails][-1], touch=[released])
        for index in (0, 1, state):
            fixture.plan(mapping.programs[index][0], wait=[released])

        released.touch()
        single, _, single_results = fixture.run("1")
        fixture.fresh()
        multiple, _, multiple_results = fixture.run("4", STUB_NEEDS_WORKER="1")

        self.assertEqual(multiple.returncode, 0, describe_run(multiple))
        self.assertEqual(result_names(multiple.stdout), mapping.names, describe_run(multiple))
        self.assertEqual(multiple.stdout, single.stdout, describe_run(multiple))
        self.assertEqual(multiple.stderr, single.stderr, describe_run(multiple))
        self.assertEqual(multiple_results.read_bytes(), single_results.read_bytes())
        self.assertEqual(stub_counts(fixture), {program: 1 for program in mapping.every_program()},
                         "every stub ran once with four jobs")
        journal = fixture.journal()
        later = journal.index(f"start {mapping.programs[2][0]}")
        self.assertLess(journal.index(f"start {mapping.programs[rails][0]}"), later, journal)
        self.assertLess(journal.index(f"start {mapping.programs[state][0]}"), later, journal)


# A group that reads the controlling terminal while it runs in a worker.
TERMINAL_DEFINITIONS = r'''
stub_terminal_acceptance() {
  stub_publish_pid terminal
  if IFS= read -r line < /dev/tty; then
    printf 'read\n' > @MARK@/terminal.outcome
    echo "the terminal group read: $line"
  else
    printf 'failed\n' > @MARK@/terminal.outcome
    echo pass
  fi
}
'''
TERMINAL_GROUPS = (("stub_terminal_acceptance", "stub_terminal_acceptance"),
                   ("stub_other_acceptance", "stub_alone other"))


def claim_terminal(slave: int) -> Callable[[], None]:
    """Return a child setup that starts a session whose controlling terminal is `slave`."""
    def setup() -> None:
        os.setsid()
        fcntl.ioctl(slave, termios.TIOCSCTTY, 0)
    return setup


class ValidatorSchedulerTerminalTest(unittest.TestCase):
    """A worker group that reads the terminal fails instead of stopping the region."""

    def test_a_worker_group_reading_the_terminal_fails_instead_of_stopping(self) -> None:
        fixture = SchedulerFixture(self)
        fixture.assemble_scheduler(EARLIER_CHECK + TERMINAL_DEFINITIONS
                                   + stub_region(TERMINAL_GROUPS, [name for name, _ in TERMINAL_GROUPS])
                                   + LATER_CHECK)
        master, slave = os.openpty()
        self.addCleanup(os.close, master)
        try:
            process = subprocess.Popen(
                [BASH, str(fixture.script)], cwd=fixture.base, env=fixture.environment(ORCHESTRAIL_TEST_JOBS="4"),
                stdin=slave, stdout=subprocess.PIPE, stderr=subprocess.PIPE, pass_fds=(slave,),
                preexec_fn=claim_terminal(slave),
            )
        finally:
            os.close(slave)
        self.addCleanup(stop_process_group, process)
        wait_for_handshake(self, fixture.marks / "terminal.ready", process)
        group = fixture.pid("terminal")
        deadline = time.monotonic() + WATCHDOG_SECONDS
        while process.poll() is None:
            if process_state(group) == "T":
                self.fail("the worker group stopped on its terminal read and holds the region")
            if time.monotonic() > deadline:
                self.fail("watchdog: the region did not finish")
            time.sleep(0.02)
        stdout, stderr = process.communicate(timeout=WATCHDOG_SECONDS)

        completed = completed_of(process, stdout, stderr)
        self.assertEqual(process.returncode, 0, describe_run(completed))
        self.assertEqual((fixture.marks / "terminal.outcome").read_text(encoding="utf-8"), "failed\n")
        self.assertEqual(result_lines(stdout), [
            b"[PASS] stub earlier check", *(f"[PASS] {name}".encode() for name, _ in TERMINAL_GROUPS),
            b"[PASS] stub later check",
        ], describe_run(completed))
        self.assertEqual(fixture_processes(fixture.base), [])


RUNBOOK_REL = ".ai/context/runbook.md"
SCRIPTS_README_REL = "scripts/README.md"
USAGE_REL = "docs/USAGE.md"
GOLDEN_MANUAL_REL = "docs/GOLDEN-RUNS.md"

# The section of each operating document that describes the test runner.
RUNNER_SECTIONS = {
    RUNBOOK_REL: "### Run all tests",
    SCRIPTS_README_REL: "## Test runner",
    USAGE_REL: "### Run all tests",
    GOLDEN_MANUAL_REL: "## Offline suite and pytest provisioning",
}
CEILING_VERDICTS = (
    "within", "within-margin-warning", "exceeded", "exceeded-busy", "not-enforced", "not-applicable",
)
EXIT_CODES = ("0", "1", "2", "3", "4", "5", "6", "130", "143")
FORMER_RUNTIME_CLAIM = re.compile(r"\b34\s*(?:–|—|-|to)\s*52\b")
PLANNING_IDENTIFIER = re.compile(
    r"\b(?:T|REQ|AC|ADR|NFR|DM|D|A|C|U|Q)-\d+[a-z]?\b|\.ai/|\b(?:task|spec(?:ification)?)[ -]+\d+\b",
    re.IGNORECASE,
)
RUNBOOK_COMMAND_KEYS = (
    "test:      bash scripts/validate-contracts.sh",
    'lint:      for f in scripts/*.sh hooks/*.sh tests/*.sh; do bash -n "$f" || exit 1; done; '
    "command -v shellcheck >/dev/null && shellcheck -S warning scripts/*.sh hooks/*.sh tests/*.sh || true",
    'build:     bash scripts/sync.sh --from "$(pwd)"',
)


def document_text(test: unittest.TestCase, relative: str) -> str:
    path = SOURCE_ROOT / relative
    if not path.is_file():
        test.fail(f"the document {relative} does not exist")
    return path.read_text(encoding="utf-8")


def document_section(test: unittest.TestCase, relative: str) -> str:
    """Return the runner section of a document: its heading through the next heading of its level or above."""
    heading = RUNNER_SECTIONS[relative]
    level = len(heading) - len(heading.lstrip("#"))
    lines = document_text(test, relative).splitlines()
    if heading not in lines:
        test.fail(f"{relative} has no section {heading!r} documenting the test runner")
    start = lines.index(heading) + 1
    end = start
    while end < len(lines):
        marker = re.match(r"(#{1,6})[ \t]", lines[end])
        if marker and len(marker.group(1)) <= level:
            break
        end += 1
    return "\n".join(lines[start:end])


def prose(text: str) -> str:
    """Collapse line breaks and runs of blanks so phrases wrapped across lines match."""
    return " ".join(text.split())


def first_cells(text: str) -> set[str]:
    """Return the words of the first cell of every Markdown table row."""
    words: set[str] = set()
    for line in text.splitlines():
        cells = line.strip().split("|")
        if line.lstrip().startswith("|") and len(cells) > 2:
            words.update(re.findall(r"[\w-]+", cells[1]))
    return words


class OperatingDocumentationTest(unittest.TestCase):
    """The runbook, the scripts index, the operating manual and the golden-run manual document the runner."""

    def assert_names(self, relative: str, patterns: Iterable[str]) -> None:
        with self.subTest(document=relative):
            text = prose(document_section(self, relative))
            for pattern in patterns:
                with self.subTest(pattern=pattern):
                    self.assertRegex(text, pattern, msg=f"{relative} {RUNNER_SECTIONS[relative]!r} lacks it")

    def test_each_document_names_the_all_tests_command(self) -> None:
        for relative in RUNNER_SECTIONS:
            self.assert_names(relative, [re.escape("bash scripts/run-tests.sh")])

    def test_the_ceiling_and_every_verdict_with_the_busy_host_warning_are_stated(self) -> None:
        patterns = [
            r"\b900 s\b", r"\b810 s\b", re.escape("CEILING WARNING"), re.escape("CEILING EXCEEDED"),
            *(re.escape(f"`{verdict}`") for verdict in CEILING_VERDICTS),
        ]
        for relative in (RUNBOOK_REL, SCRIPTS_README_REL, USAGE_REL):
            self.assert_names(relative, patterns)

    def test_the_measurement_procedure_is_stated(self) -> None:
        patterns = [
            re.escape("/usr/bin/time -v"), re.escape("__pycache__"), r"\b6,?144 MiB\b",
            r"(?i)\bload\b", r"(?i)\bthree consecutive\b", r"(?i)\bseparate\b",
        ]
        for relative in (RUNBOOK_REL, USAGE_REL):
            self.assert_names(relative, patterns)

    def test_the_reference_host_and_both_reference_interpreters_are_named(self) -> None:
        host = [r"\b8 usable CPUs\b", r"\b14,?336 MiB\b"]
        interpreters = [
            re.escape("MISE_PYTHON_VERSION=3.12.16"), re.escape("/usr/bin/python3.14"),
            re.escape("ORCHESTRAIL_TEST_PYTHON"), re.escape("pytest"),
        ]
        for relative in (RUNBOOK_REL, USAGE_REL):
            self.assert_names(relative, [*host, *interpreters])
        self.assert_names(GOLDEN_MANUAL_REL, interpreters)

    def test_the_golden_manual_provisions_pytest_for_both_interpreters_and_places_the_suite(self) -> None:
        self.assert_names(GOLDEN_MANUAL_REL, [
            r"MISE_PYTHON_VERSION=3\.12\.16 python3 -m venv <dir>",
            re.escape("<dir>/bin/pip install pytest"),
            re.escape("ensurepip"),
            r"/usr/bin/python3\.14 .*(?:with_pip=False|--without-pip)",
            r"(?:PIP_PYTHON=|--python )<dir>/bin/python\b.* install pytest",
            re.escape("`golden-runs`"), r"\bshards\b",
        ])

    def test_the_sequential_fallback_is_stated(self) -> None:
        for relative in (RUNBOOK_REL, SCRIPTS_README_REL, USAGE_REL):
            self.assert_names(relative, [
                re.escape("--sequential"), re.escape("CEILING NOT ENFORCED: sequential fallback"),
            ])

    def test_an_effective_job_count_of_one_selects_the_sequential_fallback(self) -> None:
        for relative in (RUNBOOK_REL, SCRIPTS_README_REL, USAGE_REL):
            self.assert_names(relative, [
                r"`not-enforced`[^.]*\beffective job count of 1\b",
                re.escape("--jobs 1"), re.escape("ORCHESTRAIL_TEST_JOBS=1"),
                r"`not-applicable`[^.]*(?:`jobs-override`|jobs override)[^.]*\babove 1\b",
            ])
            with self.subTest(document=relative, claim="every given job count"):
                text = prose(document_section(self, relative))
                self.assertNotRegex(text, r"(?i)\b(?:any|a) given value makes the ceiling not applicable")

    def test_automatic_comparison_errors_and_external_pip_are_documented(self) -> None:
        for relative in (SCRIPTS_README_REL, USAGE_REL):
            with self.subTest(document=relative):
                section = document_section(self, relative)
                self.assertRegex(section, r"(?im)^\| 2 \|[^\n]*comparison[^\n]*\|$")
                self.assertIn("ERROR: coverage not compared", section)
                self.assertRegex(prose(section), r"(?i)missing baseline[^.]*no comparison")
        self.assert_names(USAGE_REL, [
            r"(?i)separate environment[^.]*pip", r"MISE_PYTHON_VERSION=3\.12\.16 python3 -m venv",
            r"/usr/bin/python3\.14 -m venv --without-pip",
            r"pip --python \S+/bin/python install pytest",
        ])

    def test_every_runner_option_and_exit_code_is_documented(self) -> None:
        result = subprocess.run(
            [BASH, LAUNCHER_REL, "--help"], cwd=SOURCE_ROOT, env=scrubbed_environment(),
            stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=WATCHDOG_SECONDS,
        )
        self.assertEqual(result.returncode, 0, msg=f"stderr={result.stderr!r}")
        options = sorted(set(re.findall(r"(?<![\w-])--[a-z][a-z-]*", result.stdout)) - {"--help"})
        self.assertIn("--sequential", options)
        for relative in (SCRIPTS_README_REL, USAGE_REL):
            self.assert_names(relative, [
                *(rf"(?<![\w-]){re.escape(option)}\b" for option in options),
                re.escape("ORCHESTRAIL_TEST_JOBS"), re.escape("ORCHESTRAIL_TEST_PYTHON"),
            ])
            with self.subTest(document=relative, table="exit codes"):
                codes = first_cells(document_section(self, relative))
                for code in EXIT_CODES:
                    with self.subTest(exit_code=code):
                        self.assertIn(code, codes, msg=f"{relative} has no exit-code row for {code}")

    def test_the_coverage_baseline_approved_changes_and_review_obligation_are_stated(self) -> None:
        engine = load_engine(self)
        kinds = [re.escape(f"`{kind}`") for kind in engine.CHANGE_KINDS]
        patterns = [
            re.escape("scripts/test-coverage-baseline.json"), re.escape("--write-baseline"),
            re.escape("--previous"), re.escape("--compare-coverage"), re.escape("approved_changes"),
            re.escape("`owner`"), re.escape("`independent-review`"), *kinds,
            r"(?i)\bindependent review", re.escape("subTest"), r"(?i)\bassertion", r"(?i)\bweakened\b",
        ]
        for relative in (SCRIPTS_README_REL, USAGE_REL):
            self.assert_names(relative, patterns)
        self.assert_names(RUNBOOK_REL, [re.escape("scripts/test-coverage-baseline.json")])

    def test_the_two_previously_undocumented_suites_are_named(self) -> None:
        for relative in (RUNBOOK_REL, SCRIPTS_README_REL, USAGE_REL):
            self.assert_names(relative, [
                re.escape("scripts/check-inventory-amendment.py"),
                re.escape("scripts/check-knowledge-inventory.py"),
            ])

    def test_the_runbook_states_measured_times_and_keeps_its_command_keys(self) -> None:
        self.assert_names(RUNBOOK_REL, [
            r"\b\d{3,4}(?:\.\d+)? s under CPython 3\.12\.16\b", r"\b\d{3,4}(?:\.\d+)? s under CPython 3\.14\b",
        ])
        lines = document_text(self, RUNBOOK_REL).splitlines()
        for key in RUNBOOK_COMMAND_KEYS:
            with self.subTest(key=key.split(":", 1)[0]):
                self.assertIn(key, lines)

    def test_no_document_claims_the_former_runtime(self) -> None:
        for relative in RUNNER_SECTIONS:
            with self.subTest(document=relative):
                found = FORMER_RUNTIME_CLAIM.findall(prose(document_text(self, relative)))
                self.assertEqual(found, [], msg=f"{relative} still claims the former 34–52 minute runtime")

    def test_the_runner_sections_carry_no_planning_identifiers(self) -> None:
        for relative in RUNNER_SECTIONS:
            with self.subTest(document=relative):
                found = PLANNING_IDENTIFIER.findall(document_section(self, relative))
                self.assertEqual(found, [], msg=f"{relative} {RUNNER_SECTIONS[relative]!r}")


if __name__ == "__main__":
    unittest.main(verbosity=2)
