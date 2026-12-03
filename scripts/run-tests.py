#!/usr/bin/env python3
"""Engine of the repository test runner, launched by scripts/run-tests.sh.

Loads and validates the test-set definition scripts/test-set.json (schema version 1),
lists its units, and checks that every tracked suite is accounted for by the definition.

A definition problem is reported as one stderr line naming the file, the JSON path of
the first violation and the rule:
    ERROR: scripts/test-set.json: <JSON path>: <rule>: <detail>
and exits 2 before any unit starts.

Exit codes: 0 success, 2 usage or definition error.
Python 3.11+ standard library only.
"""

from __future__ import annotations

import argparse
from collections.abc import Iterable, Sequence
import json
import os
from pathlib import Path
import re
import subprocess
import sys
from typing import Any, NoReturn


ROOT = Path(__file__).resolve().parents[1]
DEFINITION = "scripts/test-set.json"
VALIDATOR_SOURCE = "scripts/validate-contracts.sh"
GOLDEN_SUITE = "tests/golden-runs.py"
EXIT_USAGE = 2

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
    """The first violation of the test-set definition."""

    def __init__(self, path: str, rule: str, detail: str) -> None:
        super().__init__(f"{DEFINITION}: {path}: {rule}: {detail}")
        self.path = path
        self.rule = rule
        self.detail = detail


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


def read_definition(root: Path) -> Any:
    """Read and parse the definition file under root."""
    path = root / DEFINITION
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
    parser.add_argument(
        "--list", action="store_true",
        help="print `id kind expected_seconds slots shards` per unit and exit",
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    arguments = build_parser().parse_args(argv)
    try:
        definition, _tracked = load_definition(ROOT)
    except DefinitionError as error:
        print(f"ERROR: {error}", file=sys.stderr)
        return EXIT_USAGE
    if arguments.list:
        for line in list_lines(definition):
            print(line)
        return 0
    print("ERROR: starting units is not available in this version of the runner", file=sys.stderr)
    return EXIT_USAGE


if __name__ == "__main__":
    sys.exit(main())
