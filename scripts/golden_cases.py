"""Read golden case fixtures and build reproducible reference workspaces."""

from __future__ import annotations

import ast
import hashlib
import json
import os
import re
import shlex
import shutil
import stat
import subprocess
import tempfile
from collections import Counter
from collections.abc import Callable, Iterator, Sequence, Set
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import NoReturn, TypeAlias, cast

JsonValue: TypeAlias = "None | bool | int | str | list[JsonValue] | dict[str, JsonValue]"

CONTEXT_DIRECTORY = ".ai"
CASE_CATALOG_PATH = Path("tests") / "golden" / "cases"
REFERENCE_RECEIPT = "reference.json"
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
RETIRED_WORKFLOW_ENTRIES = frozenset({"pipeline", "phase-pipeline"})
_WORKFLOW_ENTRIES = {"spec-run", "bugfix"} | RETIRED_WORKFLOW_ENTRIES
_DEFECT_SEVERITIES = {"critical", "important", "optional"}
_GIT_CONFIG = (
    "-c", "commit.gpgsign=false",
    "-c", f"core.hooksPath={os.devnull}",
    "-c", "core.autocrlf=false",
    "-c", "core.filemode=true",
    "-c", f"core.excludesFile={os.devnull}",
    "-c", f"core.attributesFile={os.devnull}",
)
_SEED_IDENTITY = ("Golden Seed", "seed@example.invalid")
_REFERENCE_IDENTITY = ("Golden Reference", "reference@example.invalid")
_SEED_DATE = datetime(2000, 1, 1, tzinfo=timezone.utc)
_HISTORY_FIELDS = {
    "branch": {"name", "from"},
    "switch": {"name"},
    "commit": {"type", "subject", "paths"},
    "merge": {"branch", "into", "message"},
    "log": {"event", "args"},
    "finalize": set(),
}
_COMMIT_PLACEHOLDER = re.compile(rb"\{([Cc])([1-9][0-9]*)\}")
_HELPER_EXCLUSIONS = {"tests", CONTEXT_DIRECTORY, "docs"}
_LOG_ENV_NAMES = {
    "PATH", "HOME", "USER", "LOGNAME", "SHELL", "LANG", "TERM", "TMPDIR",
    "XDG_CONFIG_HOME", "XDG_DATA_HOME", "XDG_STATE_HOME", "XDG_CACHE_HOME",
}


class CaseInputError(ValueError):
    """An invalid golden input with a stable machine-readable reason."""

    def __init__(self, reason: str, message: str) -> None:
        super().__init__(message)
        self.reason = reason


class EnvironmentUnavailable(OSError):
    """A required local executable is unavailable."""


class WorkspaceLocationError(ValueError):
    """An output path overlaps evaluator-only case files."""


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


def _tree_files(
    directory: Path, root: Path, *, ignored_directories: Set[str] = IGNORED_DIRECTORIES,
    check_source: Callable[[Path], None] | None = None,
) -> Iterator[tuple[bytes, Path]]:
    for entry in directory.iterdir():
        mode = entry.lstat().st_mode
        if stat.S_ISDIR(mode):
            if entry.name not in ignored_directories:
                yield from _tree_files(entry, root, ignored_directories=ignored_directories, check_source=check_source)
            continue

        relative = os.fsencode(entry.relative_to(root).as_posix())
        if stat.S_ISLNK(mode):
            try:
                target = entry.resolve(strict=True)
            except (OSError, RuntimeError) as error:
                raise ValueError(f"invalid tree symlink: {entry}") from error
            if check_source is not None:
                check_source(target)
            if not target.is_relative_to(root) or not target.is_file():
                raise ValueError(f"tree symlink must resolve to a file inside its root: {entry}")
            yield relative, target
        elif stat.S_ISREG(mode):
            if check_source is not None:
                check_source(entry)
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
        raise CaseInputError("parallel-unsupported", f"parallel-unsupported: {label} declares {parallel!r}")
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
    env = _git_environment() if argv and argv[0] == "git" else None
    return subprocess.run(
        argv, cwd=cwd, env=env, capture_output=True, text=True, encoding="utf-8", check=False,
    )


def _git_environment() -> dict[str, str]:
    env = {name: value for name, value in os.environ.items() if not name.startswith("GIT_")}
    env.update(GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull)
    return env


def _git(
    cwd: Path, *args: str, identity: tuple[str, str] | None = None, date: datetime | None = None,
) -> bytes:
    env = _git_environment()
    if identity is not None and date is not None:
        name, email = identity
        # Git stores commit timestamps at whole-second precision.
        stamp = date.isoformat(timespec="seconds")
        env.update(
            GIT_AUTHOR_NAME=name, GIT_AUTHOR_EMAIL=email, GIT_AUTHOR_DATE=stamp,
            GIT_COMMITTER_NAME=name, GIT_COMMITTER_EMAIL=email, GIT_COMMITTER_DATE=stamp,
        )
    try:
        result = subprocess.run(
            ["git", "--literal-pathspecs", *_GIT_CONFIG, *args],
            cwd=cwd, env=env, capture_output=True, check=False,
        )
    except FileNotFoundError as error:
        raise EnvironmentUnavailable("Git is required to build a reference") from error
    if result.returncode:
        raise OSError(f"git {args[0]} failed: {result.stderr.decode(errors='replace').strip()}")
    return result.stdout


def _file_mode(executable: bool) -> int:
    return 0o755 if executable else 0o644


def _write_file(target: Path, data: bytes, mode: int) -> None:
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(data)
    target.chmod(mode)


def _project_files(root: Path, *, check_source: Callable[[Path], None] | None = None) -> dict[str, Path]:
    files = {}
    for relative, source in _tree_files(root, root, check_source=check_source):
        name = os.fsdecode(relative)
        if not _relative_path(name) or any(part.casefold() == ".git" for part in name.split("/")):
            raise ValueError(f"unsafe file path: {name!r}")
        files[name] = source
    return files


def _copy_project_file(workspace: Path, name: str, source: Path, data: bytes) -> None:
    _write_file(workspace / name, data, _file_mode(bool(source.stat().st_mode & 0o111)))


def _claim_builder_directory(destination: Path, *, precreated: bool) -> None:
    if not precreated:
        destination.mkdir()
    elif destination.is_symlink() or not destination.is_dir() or any(destination.iterdir()):
        raise ValueError(f"expected an empty private build directory: {destination}")


def create_seed_workspace(case_root: Path, workspace: Path, *, precreated: bool = False) -> None:
    """Copy the seed and initialize its fixed, local Git history."""
    files = _project_files((case_root / "project").resolve(strict=True))
    _claim_builder_directory(workspace, precreated=precreated)
    for name, source in sorted(files.items()):
        _copy_project_file(workspace, name, source, source.read_bytes())
    _git(workspace, "init", "-b", "main", "--object-format=sha1", "--template=")
    _git(workspace, "add", "-A")
    _git(workspace, "commit", "-m", "seed: initial project", identity=_SEED_IDENTITY, date=_SEED_DATE)


def copy_helper_home(source: Path, revision: str, destination: Path, *, precreated: bool = False) -> None:
    """Copy helper files and their Git modes from one committed source revision."""
    _claim_builder_directory(destination, precreated=precreated)
    tree = _git(source, "ls-tree", "-r", "-z", revision)
    for record in tree.split(b"\0"):
        if not record:
            continue
        metadata, name = record.split(b"\t", 1)
        mode, kind, _ = metadata.split()
        relative = os.fsdecode(name)
        if relative.split("/", 1)[0] in _HELPER_EXCLUSIONS:
            continue
        if kind != b"blob" or not _relative_path(relative):
            raise ValueError(f"unsupported helper-home entry: {relative!r}")
        content = _git(source, "show", f"{revision}:{relative}")
        _write_file(destination / relative, content, _file_mode(mode == b"100755"))


def _date_base(value: str) -> datetime:
    timestamp = (r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}"
                 r"(?:\.[0-9]{3})?(?:Z|[+-][0-9]{2}:[0-9]{2})")
    if not re.fullmatch(timestamp, value):
        raise ValueError(f"invalid date base: {value!r}; expected a timestamp with a UTC offset")
    return datetime.fromisoformat(value).astimezone(timezone.utc)


def _history_text(step: dict[str, JsonValue], field: str) -> str:
    value = step.get(field)
    if not isinstance(value, str) or not value or "\x00" in value:
        raise ValueError(f"history {step.get('op')!r} requires a nonempty {field}")
    return value


def _history_ref(step: dict[str, JsonValue], field: str) -> str:
    value = _history_text(step, field)
    if not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9._/-]*", value):
        raise ValueError(f"invalid history ref: {value!r}")
    return value


def _load_history(
    reference: Path, overlay: dict[str, Path], override: str | None,
) -> tuple[datetime, list[dict[str, JsonValue]]]:
    history = _versioned_document(reference / "history.json")
    raw_steps = history.get("steps")
    default = history.get("date_base")
    if set(history) != {"schema_version", "date_base", "steps"} or not isinstance(raw_steps, list):
        raise ValueError(f"{reference}: invalid history fields")
    if not isinstance(default, str):
        raise ValueError(f"{reference}: date_base must be a timestamp")
    date = _date_base(default)
    if override is not None:
        date = _date_base(override)

    steps = []
    for step in raw_steps:
        if not isinstance(step, dict):
            raise ValueError(f"{reference}: expected history step object")
        operation = _history_text(step, "op")
        if operation not in _HISTORY_FIELDS or set(step) - {"op"} != _HISTORY_FIELDS[operation]:
            raise ValueError(f"{reference}: invalid {operation!r} history step")
        if operation == "branch":
            _history_ref(step, "name")
            _history_ref(step, "from")
        elif operation == "switch":
            _history_ref(step, "name")
        elif operation == "merge":
            _history_ref(step, "branch")
            _history_ref(step, "into")
            _history_text(step, "message")
        elif operation == "commit":
            paths = _strings(step["paths"], "paths")
            if not paths or len(set(paths)) != len(paths) or any(path not in overlay for path in paths):
                raise ValueError(f"{reference}: commit must name distinct overlay files")
            if not re.fullmatch(r"[a-z]+", _history_text(step, "type")):
                raise ValueError(f"{reference}: invalid commit type")
            _history_text(step, "subject")
        elif operation == "log":
            if _history_text(step, "event") not in {"run-start", "step", "run-end"}:
                raise ValueError(f"{reference}: invalid log event")
            args = _strings(step["args"], "args")
            if any("\x00" in arg or arg.split("=", 1)[0] == "--run" for arg in args):
                raise ValueError(f"{reference}: invalid log arguments")
        steps.append(step)
    return date, steps


def _log_event(
    helper: Path, log_root: Path, project: Path, event: str, args: list[str], run_id: str | None,
) -> str | None:
    if (event == "run-start") != (run_id is None):
        raise ValueError(f"log event {event} is out of order")
    options = list(args)
    if event == "run-start" and "--project" not in options:
        options.extend(("--project", str(project)))
    if run_id is not None:
        options.extend(("--run", run_id))
    env = {name: value for name, value in os.environ.items()
           if name in _LOG_ENV_NAMES or name.startswith("LC_")}
    env.update(ORCHESTRAIL_HOME=str(helper), ORCHESTRAIL_LOG_ROOT=str(log_root))
    try:
        result = subprocess.run(
            [str(helper / "scripts" / "log-step.sh"), event, *options],
            cwd=helper, env=env, capture_output=True, text=True, encoding="utf-8", check=False,
        )
    except FileNotFoundError as error:
        raise EnvironmentUnavailable("The reference run-log helper requires Bash") from error
    if result.returncode or result.stderr:
        raise OSError(f"log helper {event} failed: {result.stderr.strip()}")
    if event == "run-start":
        run_id = result.stdout.strip()
        if not run_id:
            raise OSError("log helper did not create a run")
    return None if event == "run-end" else run_id


def _render_content(content: bytes, commits: list[bytes]) -> bytes:
    def substitute(match: re.Match[bytes]) -> bytes:
        index = int(match[2]) - 1
        if index >= len(commits):
            raise ValueError(f"unknown commit placeholder: {match[0].decode('ascii')}")
        commit = commits[index]
        return commit[:7] if match[1] == b"c" else commit

    return _COMMIT_PLACEHOLDER.sub(substitute, content)


def _apply_history(
    workspace: Path, helper: Path, log_root: Path, project: Path, date: datetime,
    overlay: dict[str, Path], steps: list[dict[str, JsonValue]],
) -> None:
    remaining = dict(overlay)
    commits: list[bytes] = []
    run_id = None
    for step in steps:
        operation = cast(str, step["op"])
        if operation == "branch":
            _git(workspace, "switch", "-c", cast(str, step["name"]), cast(str, step["from"]))
        elif operation == "switch":
            _git(workspace, "switch", cast(str, step["name"]))
        elif operation in {"commit", "merge"}:
            stamp = date + timedelta(seconds=len(commits) + 1)
            if operation == "commit":
                paths = cast(list[str], step["paths"])
                for name in paths:
                    source = overlay[name]
                    _copy_project_file(workspace, name, source, source.read_bytes())
                    remaining.pop(name, None)
                _git(workspace, "add", "-f", "--", *paths)
                subject = f"{step['type']}: {step['subject']}"
                _git(workspace, "commit", "-m", subject, identity=_REFERENCE_IDENTITY, date=stamp)
                commit = _git(workspace, "rev-parse", "HEAD").strip()
            else:
                _git(workspace, "switch", cast(str, step["into"]))
                parent = _git(workspace, "rev-parse", "HEAD").strip()
                _git(workspace, "merge", "--no-ff", "-m", cast(str, step["message"]),
                     cast(str, step["branch"]), identity=_REFERENCE_IDENTITY, date=stamp)
                commit = _git(workspace, "rev-parse", "HEAD").strip()
                if commit == parent:
                    raise ValueError("the history merge did not create a commit")
            commits.append(commit)
        elif operation == "log":
            run_id = _log_event(helper, log_root, project, cast(str, step["event"]),
                                cast(list[str], step["args"]), run_id)
        else:
            for name, source in sorted(remaining.items()):
                _copy_project_file(workspace, name, source, _render_content(source.read_bytes(), commits))
            remaining.clear()
    if run_id is not None:
        raise ValueError("history ended before closing its run log")


def build_reference(
    source: Path, case_root: Path, workflow: str, output: Path, date_base: str | None = None,
) -> dict[str, JsonValue]:
    """Build and publish a reference workspace, helper home and run-log store."""
    case = load_case(case_root)
    workflows = cast(dict[str, JsonValue], case["workflows"])
    if workflow not in workflows:
        raise CaseInputError("unknown-workflow", f"case {case_root.name} has no workflow {workflow!r}")

    try:
        out = output.resolve()
    except RuntimeError as error:
        raise CaseInputError("invalid-output", f"cannot resolve reference output: {output}") from error
    catalog = (source / CASE_CATALOG_PATH).resolve()
    if out.is_relative_to(case_root.resolve()) or out.is_relative_to(catalog):
        raise WorkspaceLocationError(f"Put the reference output outside the case and catalog: {out}")
    if out.is_relative_to((source / "tests" / "expected").resolve()):
        raise WorkspaceLocationError(f"Put the reference output outside the expected-result store: {out}")
    if output.is_symlink() or (out.exists() and (not out.is_dir() or any(out.iterdir()))):
        raise CaseInputError("output-exists", f"reference output must be absent or empty: {out}")

    reference = case_root / "reference" / workflow
    overlay = _project_files((reference / "overlay").resolve(strict=True))
    date, steps = _load_history(reference, overlay, date_base)
    source_revision = _git(source, "rev-parse", "--verify", "HEAD^{commit}").strip().decode("ascii")
    out.parent.mkdir(parents=True, exist_ok=True)
    workspace = out / "workspace"
    with tempfile.TemporaryDirectory(prefix=".golden-reference-", dir=out.parent) as temporary:
        staging = Path(temporary)
        build = staging / "output"
        build.mkdir()
        helper = build / "helper-home"
        log = build / "run-log"
        log.mkdir()
        project = build / "workspace"
        create_seed_workspace(case_root, project)
        copy_helper_home(source, source_revision, helper)
        _apply_history(project, helper, log, workspace, date, overlay, steps)
        refs = _git(project, "for-each-ref", "--format=%(refname) %(objectname)").decode("utf-8")
        receipt = {
            "schema_version": 1, "case": case_root.name, "workflow": workflow,
            "source_revision": source_revision, "case_sha256": case_digest(case_root),
            "workspace_sha256": tree_digest(project), "run_log_sha256": tree_digest(log),
            "head": _git(project, "rev-parse", "HEAD").strip().decode("ascii"),
            "refs": dict(line.split(" ", 1) for line in refs.splitlines()),
        }
        (build / REFERENCE_RECEIPT).write_bytes(canonical_json(receipt))
        build.rename(out)
    return {
        "schema_version": 1, "case": case_root.name, "workflow": workflow,
        "source_revision": source_revision, "workspace": str(workspace),
        "helper_home": str(out / "helper-home"), "run_log": str(out / "run-log"),
    }
