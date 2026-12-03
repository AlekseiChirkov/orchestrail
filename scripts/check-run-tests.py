#!/usr/bin/env python3
"""Acceptance suite for the test runner and its test-set definition.

Covers the launcher `scripts/run-tests.sh`, the engine `scripts/run-tests.py`, the unit
bootstrap `scripts/run_tests_unit.py` and the tracked definition `scripts/test-set.json`:
definition validation, the command line, the delivered unit list, the completeness of the
definition against the tracked suites of the repository, and the bootstrap's parity with
direct execution, its test records and its shard selection.

Every fixture runs in its own temporary git checkout holding a copy of the runner and a
synthetic definition whose units only write marker files, in an environment from which
every `ORCHESTRAIL_TEST_*` variable is removed. Bootstrap fixtures add small unittest
programs that run once directly and once through the bootstrap with the same interpreter
flags. No fixture starts the contract validator or touches the checkout that runs this
suite.

Usage: python3 -I scripts/check-run-tests.py [-v] [unittest arguments]
Exit 0 = every check passed, 1 = at least one failure.
Standalone; Python 3.11+ standard library and git.
"""

from __future__ import annotations

import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
from types import ModuleType
from typing import Any
import unittest


SOURCE_ROOT = Path(__file__).resolve().parents[1]
DEFINITION_REL = "scripts/test-set.json"
LAUNCHER_REL = "scripts/run-tests.sh"
ENGINE_REL = "scripts/run-tests.py"
BOOTSTRAP_REL = "scripts/run_tests_unit.py"
RUNNER_FILES = (LAUNCHER_REL, ENGINE_REL, BOOTSTRAP_REL)
BASH = shutil.which("bash") or "/bin/bash"
GIT = shutil.which("git") or "git"
TEST_VARIABLE_PREFIX = "ORCHESTRAIL_TEST_"
WATCHDOG_SECONDS = 120

EXCLUDED_MATRIX = {
    "path": "scripts/audit-git-matrix/run.sh",
    "reason": "needs Docker and network access; standalone container matrix",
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
                         [unit_id for unit_id, *_ in STARTING_UNITS])
        for line, (unit_id, kind, *_rest) in zip(lines, STARTING_UNITS):
            unit = by_id[unit_id]
            self.assertEqual(line, " ".join((
                unit_id, kind, str(unit["expected_seconds"]),
                str(unit.get("slots", 1)), str(unit.get("shards", 1)),
            )))

    def test_units_match_the_initial_commands(self) -> None:
        definition = read_real_definition(self)

        self.assertEqual([unit["id"] for unit in definition["units"]],
                         [unit_id for unit_id, *_ in STARTING_UNITS])
        for unit, (unit_id, kind, argv, requires, _overrides) in zip(definition["units"], STARTING_UNITS):
            with self.subTest(unit_id):
                self.assertEqual(unit["kind"], kind)
                self.assertEqual(unit["argv"], list(argv))
                self.assertEqual(unit["requires"], list(requires))
                self.assertIn(unit["source"], argv)
                self.assertTrue((SOURCE_ROOT / unit["source"]).is_file())

    def test_provisional_units_hold_the_starting_values(self) -> None:
        definition = read_real_definition(self)

        for unit, (unit_id, _kind, _argv, _requires, overrides) in zip(definition["units"], STARTING_UNITS):
            if not unit.get("provisional", False):
                continue
            with self.subTest(unit_id):
                expected = starting_values(overrides)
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

        self.assertEqual(definition["excluded"], [EXCLUDED_MATRIX])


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


if __name__ == "__main__":
    unittest.main(verbosity=2)
