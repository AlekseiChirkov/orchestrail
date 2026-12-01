"""Read golden case fixtures and compute their reproducible digests."""

from __future__ import annotations

import ast
import hashlib
import json
import os
import re
import shlex
import stat
import subprocess
from collections import Counter
from collections.abc import Iterator, Sequence
from pathlib import Path
from typing import NoReturn, TypeAlias, cast

JsonValue: TypeAlias = "None | bool | int | str | list[JsonValue] | dict[str, JsonValue]"

CONTEXT_DIRECTORY = ".ai"
IGNORED_DIRECTORIES = {".git", "__pycache__"}
OPEN_TEST_COMMAND = ["python3", "-m", "pytest", "-q", "tests"]
OPEN_TEST_GLOBS = ["tests/**/*.py"]
PYTEST_PROVISIONING = "python3 -m venv <dir> && <dir>/bin/pip install pytest"

_CASE_FIELDS = {
    "schema_version", "case", "test_command", "test_globs", "workflows", "acceptance_ids",
    "allowed_paths", "forbidden_paths", "pinned_tests", "dependency_chain",
    "max_changed_files", "published",
}
_WORKFLOW_FIELDS = {"entry", "prompt", "commits", "expect_flow"}
_WORKFLOW_ENTRIES = {"spec-run", "pipeline", "bugfix"}
_DEFECT_SEVERITIES = {"critical", "important", "optional"}


def _object_pairs(pairs: list[tuple[str, JsonValue]]) -> dict[str, JsonValue]:
    result: dict[str, JsonValue] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON key: {key!r}")
        result[key] = value
    return result


def _reject_number(value: str) -> NoReturn:
    raise ValueError(f"invalid JSON number: {value}")


def loads_json(text: str) -> JsonValue:
    """Decode JSON with unique keys and integers as the only number type."""
    return json.loads(
        text, object_pairs_hook=_object_pairs, parse_float=_reject_number,
        parse_constant=_reject_number,
    )


def read_json(path: Path) -> JsonValue:
    """Decode a UTF-8 file and include its path in parse errors."""
    try:
        return loads_json(path.read_text(encoding="utf-8"))
    except ValueError as error:
        raise ValueError(f"{path}: {error}") from error


def canonical_json(value: JsonValue) -> bytes:
    """Return the canonical UTF-8 bytes of a JSON value."""
    return json.dumps(
        value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False,
    ).encode("utf-8")


def _tree_files(directory: Path, root: Path) -> Iterator[tuple[bytes, Path]]:
    for entry in directory.iterdir():
        mode = entry.lstat().st_mode
        if stat.S_ISDIR(mode):
            if entry.name not in IGNORED_DIRECTORIES:
                yield from _tree_files(entry, root)
            continue

        relative = os.fsencode(entry.relative_to(root).as_posix())
        if stat.S_ISLNK(mode):
            try:
                target = entry.resolve(strict=True)
            except (OSError, RuntimeError) as error:
                raise ValueError(f"invalid tree symlink: {entry}") from error
            if not target.is_relative_to(root) or not target.is_file():
                raise ValueError(f"tree symlink must resolve to a file inside its root: {entry}")
            yield relative, target
        elif stat.S_ISREG(mode):
            yield relative, entry
        else:
            raise ValueError(f"unsupported tree entry: {entry}")


def tree_digest(root: Path) -> str:
    """Hash sorted POSIX paths and file contents, independent of the tree location."""
    base = root.resolve(strict=True)
    if not base.is_dir():
        raise ValueError(f"tree root is not a directory: {root}")
    digest = hashlib.sha256()
    for relative, path in sorted(_tree_files(base, base)):
        with path.open("rb") as source:
            content_hash = hashlib.file_digest(source, "sha256").hexdigest()
        digest.update(content_hash.encode("ascii") + b"  " + relative + b"\n")
    return digest.hexdigest()


def case_digest(case_root: Path) -> str:
    """Hash the entire case, including hidden checks and any reference data."""
    return tree_digest(case_root)


def seed_digest(case_root: Path) -> str:
    """Hash the project seed alone."""
    return tree_digest(case_root / "project")


def _versioned_document(path: Path) -> dict[str, JsonValue]:
    document = read_json(path)
    if not isinstance(document, dict):
        raise ValueError(f"{path}: expected a JSON object")
    version = document.get("schema_version")
    if type(version) is not int or version != 1:
        raise ValueError(f"{path}: unsupported schema_version {version!r}")
    return document


def _strings(value: JsonValue, field: str) -> list[str]:
    if not isinstance(value, list) or any(not isinstance(item, str) or not item for item in value):
        raise ValueError(f"{field}: expected a list of nonempty strings")
    return cast(list[str], value)


def _relative_path(value: str) -> bool:
    return not (
        "\\" in value
        or ":" in value
        or "\x00" in value
        or any(part in {"", ".", ".."} for part in value.split("/"))
    )


def _test_identifier(value: str, *, qualified: bool = False) -> bool:
    path, separator, target = value.partition("::")
    names = target.split("::") if qualified else [target]
    return bool(
        separator and _relative_path(path) and path.endswith(".py")
        and all(name.isidentifier() for name in names)
    )


def _validate_workflow(case: str, name: str, workflow: JsonValue) -> None:
    label = f"case {case}, workflow {name}"
    if not isinstance(workflow, dict):
        raise ValueError(f"{label}: expected an object")
    parallel = workflow.get("parallel", 1)
    if type(parallel) is not int or parallel != 1:
        raise ValueError(f"parallel-unsupported: {label} declares {parallel!r}")
    if set(workflow) - {"parallel"} != _WORKFLOW_FIELDS:
        raise ValueError(f"{label}: invalid fields")

    entry = workflow["entry"]
    if not isinstance(entry, str) or entry not in _WORKFLOW_ENTRIES:
        raise ValueError(f"{label}: invalid entry")
    if (name != entry and not name.startswith(f"{entry}-")) or not re.fullmatch(r"[a-z0-9-]+", name):
        raise ValueError(f"{label}: key must use its entry as the name or prefix")
    if workflow["commits"] is not (entry == "spec-run"):
        raise ValueError(f"{label}: commits must be true only for spec-run")
    if workflow["expect_flow"] not in ("full", "quick"):
        raise ValueError(f"{label}: expect_flow must be full or quick")

    prompt = workflow["prompt"]
    if not isinstance(prompt, str):
        raise ValueError(f"{label}: expected a prompt string")
    try:
        words = shlex.split(prompt)
    except ValueError as error:
        raise ValueError(f"{label}: malformed prompt") from error
    if not words or words[0] != f"/{entry}":
        raise ValueError(f"{label}: prompt must invoke /{entry}")
    if any(word.partition("=")[0] in {"--allow-pr", "--repo"} for word in words[1:]):
        raise ValueError(f"{label}: prompt may only operate on the current workspace")


def load_case(case_root: Path) -> dict[str, JsonValue]:
    """Read and validate a case document before its workflow is used."""
    path = case_root / "case.json"
    document = _versioned_document(path)
    if set(document) != _CASE_FIELDS:
        raise ValueError(f"{path}: invalid case fields")
    case = case_root.name
    if document["case"] != case:
        raise ValueError(f"{path}: case must match directory name {case!r}")
    if document["test_command"] != OPEN_TEST_COMMAND:
        raise ValueError(f"{path}: unsupported test_command")
    if document["test_globs"] != OPEN_TEST_GLOBS:
        raise ValueError(f"{path}: unsupported test_globs")

    workflows = document["workflows"]
    if not isinstance(workflows, dict) or not workflows:
        raise ValueError(f"{path}: workflows must be a nonempty object")
    for name, workflow in workflows.items():
        _validate_workflow(case, name, workflow)

    allowed = _strings(document["allowed_paths"], "allowed_paths")
    for field, paths in (
        ("allowed_paths", allowed),
        ("forbidden_paths", _strings(document["forbidden_paths"], "forbidden_paths")),
        ("dependency_chain", _strings(document["dependency_chain"], "dependency_chain")),
    ):
        if not all(_relative_path(value) for value in paths):
            raise ValueError(f"{path}: {field} must contain relative POSIX paths")
    if f"{CONTEXT_DIRECTORY}/**" not in allowed:
        raise ValueError(f"{path}: allowed_paths must include the local project context")
    criteria = _strings(document["acceptance_ids"], "acceptance_ids")
    if not all(re.fullmatch(r"AC-[0-9]+", criterion) for criterion in criteria):
        raise ValueError(f"{path}: acceptance_ids must contain criterion identifiers")
    if not all(_test_identifier(test) for test in _strings(document["pinned_tests"], "pinned_tests")):
        raise ValueError(f"{path}: pinned_tests must contain path::function identifiers")
    limit = document["max_changed_files"]
    if limit is not None and (type(limit) is not int or limit < 0):
        raise ValueError(f"{path}: max_changed_files must be a nonnegative integer or null")
    if type(document["published"]) is not bool:
        raise ValueError(f"{path}: published must be a boolean")
    return document


def _dotted_name(node: ast.expr) -> str:
    if isinstance(node, ast.Name):
        return node.id
    if isinstance(node, ast.Attribute):
        parent = _dotted_name(node.value)
        if parent:
            return f"{parent}.{node.attr}"
    return ""


def _unittest_base_names(body: list[ast.stmt]) -> set[str]:
    names: set[str] = set()
    for statement in body:
        if isinstance(statement, ast.Import):
            for imported in statement.names:
                if imported.name in {"unittest", "unittest.case"}:
                    module = imported.asname or "unittest"
                    names.add(f"{module}.TestCase")
                    if imported.name == "unittest" or not imported.asname:
                        names.add(f"{module}.case.TestCase")
        elif isinstance(statement, ast.ImportFrom) and statement.level == 0:
            if statement.module in {"unittest", "unittest.case"}:
                for imported in statement.names:
                    if imported.name == "TestCase":
                        names.add(imported.asname or imported.name)
                    elif statement.module == "unittest" and imported.name == "case":
                        names.add(f"{imported.asname or imported.name}.TestCase")
    return names


def _declared_test_nodes(
    body: list[ast.stmt], prefix: str, imported_bases: set[str] | None = None,
    outer_classes: dict[str, tuple[bool, set[str]]] | None = None,
) -> Iterator[str]:
    """Find declared pytest functions and unittest methods without importing test code."""
    unittest_bases = (imported_bases or set()) | _unittest_base_names(body)
    classes = dict(outer_classes or {})
    for member in body:
        if isinstance(member, (ast.FunctionDef, ast.AsyncFunctionDef)):
            if member.name.startswith("test"):
                yield f"{prefix}::{member.name}"
            continue
        if not isinstance(member, ast.ClassDef):
            continue

        bases = [_dotted_name(base) for base in member.bases]
        local_bases = [classes[base] for base in bases if base in classes]
        is_unittest = any(base in unittest_bases for base in bases) or any(
            base_is_unittest for base_is_unittest, _ in local_bases
        )
        declared = [
            item.name for item in member.body
            if isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef))
        ]
        inherited = {name for _, methods in local_bases for name in methods}
        classes[member.name] = is_unittest, inherited | set(declared)
        class_prefix = f"{prefix}::{member.name}"
        if is_unittest:
            methods = [
                name for name in (*sorted(inherited - set(declared)), *declared)
                if name.startswith("test")
            ]
            if not methods and "runTest" in classes[member.name][1]:
                methods = ["runTest"]
            for name in methods:
                yield f"{class_prefix}::{name}"
        elif member.name.startswith("Test") and not {"__init__", "__new__"}.intersection(declared):
            yield from _declared_test_nodes(member.body, class_prefix, unittest_bases, classes)


def _hidden_tests(hidden: Path) -> set[str]:
    tests: set[str] = set()
    for path in sorted((hidden / "tests").glob("*.py")):
        if not (path.match("test_*.py") or path.match("*_test.py")):
            continue
        try:
            source = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        except (SyntaxError, UnicodeError) as error:
            raise ValueError(f"invalid hidden test source: {path}") from error
        relative = path.relative_to(hidden).as_posix()
        for identifier in _declared_test_nodes(source.body, relative):
            if identifier in tests:
                raise ValueError(f"duplicate hidden test definition: {identifier}")
            tests.add(identifier)
    return tests


def load_defects(case_root: Path) -> dict[str, JsonValue]:
    """Read the defect map and check that it covers every hidden test exactly once."""
    hidden = case_root / "hidden"
    path = hidden / "defects.json"
    document = _versioned_document(path)
    defects = document.get("defects")
    if set(document) != {"schema_version", "defects"} or not isinstance(defects, list):
        raise ValueError(f"{path}: invalid defect document")

    identifiers: set[str] = set()
    coverage: Counter[str] = Counter()
    for defect in defects:
        if not isinstance(defect, dict) or set(defect) != {"defect_id", "severity", "detected_by"}:
            raise ValueError(f"{path}: invalid defect fields")
        identifier = defect["defect_id"]
        if not isinstance(identifier, str) or not re.fullmatch(r"D-[0-9]+", identifier):
            raise ValueError(f"{path}: invalid defect identifier")
        if identifier in identifiers:
            raise ValueError(f"{path}: duplicate defect {identifier}")
        identifiers.add(identifier)
        severity = defect["severity"]
        if not isinstance(severity, str) or severity not in _DEFECT_SEVERITIES:
            raise ValueError(f"{path}: invalid severity for {identifier}")
        tests = _strings(defect["detected_by"], "detected_by")
        if not tests or not all(_test_identifier(test, qualified=True) for test in tests):
            raise ValueError(f"{path}: detected_by must contain test identifiers for {identifier}")
        coverage.update(tests)

    expected = _hidden_tests(hidden)
    missing = expected - coverage.keys()
    unknown = coverage.keys() - expected
    repeated = {test for test, count in coverage.items() if count > 1}
    if missing or unknown or repeated:
        raise ValueError(
            f"{path}: every hidden test must map to one defect "
            f"(missing={sorted(missing)}, unknown={sorted(unknown)}, repeated={sorted(repeated)})"
        )
    return document


def run_command(argv: Sequence[str], *, cwd: Path) -> subprocess.CompletedProcess[str]:
    """Run an offline check with an explicit working directory and captured output."""
    env = None
    if argv and argv[0] == "git":
        env = {name: value for name, value in os.environ.items() if not name.startswith("GIT_")}
        env.update(GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull)
    return subprocess.run(
        argv, cwd=cwd, env=env, capture_output=True, text=True, encoding="utf-8", check=False,
    )
