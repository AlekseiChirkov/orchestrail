"""Capture a finished golden workspace and its open-test evidence."""

from __future__ import annotations

import importlib
import os
import shutil
import subprocess
import sys
import tempfile
import time
from collections.abc import Iterator, Mapping, Sequence
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING, cast

from golden_cases import (
    CASE_CATALOG_PATH, CONTEXT_DIRECTORY, PYTEST_PROVISIONING, CaseInputError, EnvironmentUnavailable,
    JsonValue, WorkspaceLocationError, _git, _project_files, _tree_files, _versioned_document,
    canonical_json, load_case, seed_digest, tree_digest,
)


if TYPE_CHECKING:
    from golden_normalize import AttemptCandidate


WORKSPACE_STAGES = ("launch", "capture", "extract", "assert", "evaluate", "normalize", "compare")

_TEST_ENV_NAMES = {"LANG", "LOGNAME", "SHELL", "TERM", "USER"}


class SourceError(ValueError):
    """Describe a source that could not be captured or interpreted."""

    def __init__(self, source: str, reason: str) -> None:
        self.source = source
        self.reason = reason
        super().__init__(f"{source}: {reason}")


@contextmanager
def reading(source: str) -> Iterator[None]:
    """Attach a source name to filesystem, decoding and parsing failures."""
    try:
        yield
    except (SourceError, EnvironmentUnavailable):
        raise
    except (OSError, ValueError, SyntaxError) as error:
        raise SourceError(source, str(error)) from error


def output_directory(output: Path | None, inputs: Sequence[Path]) -> Path:
    """Reserve a clean destination without overlapping an input tree."""
    destination = output if output is not None else Path(tempfile.gettempdir())
    try:
        path = destination.resolve()
        if any(path.is_relative_to(source.resolve()) for source in inputs):
            raise WorkspaceLocationError(f"Put the check output outside its input directories: {path}")
        if output is None:
            return Path(tempfile.mkdtemp(prefix="golden-check-", dir=path))
        if output.is_symlink() or (path.exists() and (not path.is_dir() or any(path.iterdir()))):
            raise CaseInputError("output-exists", f"check output must be absent or empty: {path}")
        path.mkdir(parents=True, exist_ok=True)
        return path
    except (OSError, RuntimeError) as error:
        raise SourceError(str(destination), f"cannot create check output: {error}") from error


def evaluator_git_paths(source: Path) -> list[Path]:
    """Locate evaluator Git metadata, including the stores of a linked checkout."""
    marker = source / ".git"
    if not marker.exists():
        return [marker]
    paths = [marker]
    for option in ("--git-dir", "--git-common-dir"):
        location = _git(source, "rev-parse", "--path-format=absolute", option)
        paths.append(Path(os.fsdecode(location.removesuffix(b"\n"))))
    return paths


def _copy_tree(source: Path, destination: Path) -> None:
    source = source.resolve(strict=True)
    links = []
    for name, target in _tree_files(source, source, ignored_directories={".git"}):
        relative = Path(os.fsdecode(name))
        if (source / relative).is_symlink():
            links.append((relative, target.relative_to(source)))
    shutil.copytree(source, destination, symlinks=True)
    for relative, target in links:
        copy = destination / relative
        if copy.resolve() != destination / target:
            copy.unlink()
            copy.symlink_to(os.path.relpath(destination / target, copy.parent))


def _require_local_git(workspace: Path) -> None:
    git_dir = workspace / ".git"
    if git_dir.is_symlink() or not git_dir.is_dir():
        raise ValueError("workspace needs a self-contained .git directory")
    external_metadata = ("commondir", "gitdir", "shallow", "objects/info/alternates", "objects/info/http-alternates")
    if (any((git_dir / name).exists() for name in external_metadata)
            or any((git_dir / "objects" / "pack").glob("*.promisor"))):
        raise ValueError("workspace Git metadata depends on another repository")
    if os.path.lexists(git_dir / "info" / "grafts"):
        raise ValueError("workspace Git history grafts prevent verification of the real seed commit")
    if any(path.is_symlink() for path in git_dir.rglob("*")):
        raise ValueError("workspace Git metadata contains a symbolic link")


def _git_read(workspace: Path, *args: str) -> bytes:
    return _git(workspace, "-c", "core.fsmonitor=false", "-c", "protocol.allow=never",
                "--no-replace-objects", "--git-dir=.git", "--work-tree=.", *args)


def git_tree(workspace: Path, revision: str) -> dict[str, tuple[str, str]]:
    """Read each Git path with its tracked mode and object ID."""
    entries = _git_read(workspace, "ls-tree", "-rz", revision)
    tree = {}
    for entry in entries.rstrip(b"\0").split(b"\0"):
        if entry:
            metadata, name = entry.split(b"\t", 1)
            mode, _, object_id = metadata.decode("ascii").split()
            tree[name.decode("utf-8")] = (mode, object_id)
    return tree


def git_blob(workspace: Path, object_id: str) -> bytes:
    """Read an object by the blob ID reported by the Git tree."""
    return _git_read(workspace, "cat-file", "blob", object_id)


def _verify_seed(workspace: Path, seed_commit: str, seed: Path, *, recorded: bool = False) -> None:
    files = {path: source for path, source in _project_files(seed.resolve(strict=True)).items()
             if path.split("/", 1)[0] != CONTEXT_DIRECTORY}
    tracked = git_tree(workspace, seed_commit)
    if recorded:
        tracked = {path: entry for path, entry in tracked.items() if path.split("/", 1)[0] != CONTEXT_DIRECTORY}
    for path in sorted(files.keys() | tracked.keys()):
        if path not in files or path not in tracked:
            raise ValueError(f"seed commit differs from the case project at {path}")
        mode, object_id = tracked[path]
        expected_mode = "100755" if files[path].stat().st_mode & 0o111 else "100644"
        if mode != expected_mode or git_blob(workspace, object_id) != files[path].read_bytes():
            raise ValueError(f"seed commit differs from the case project at {path}")


def _seed_commit(workspace: Path) -> str:
    roots = _git_read(workspace, "rev-list", "--max-parents=0", "HEAD").decode("ascii").splitlines()
    if len(roots) != 1:
        raise ValueError(f"expected a single seed commit reachable from HEAD, found {len(roots)}")
    return roots[0]


def verify_recorded_seed(workspace: Path, case_root: Path) -> None:
    """Refuse incomparable recorded source evidence before reserving an attempt."""
    with reading("seed comparison"):
        _require_local_git(workspace)
        _verify_seed(workspace, _seed_commit(workspace), case_root / "project", recorded=True)


def _git_snapshot(workspace: Path) -> dict[str, JsonValue]:
    head = _git_read(workspace, "rev-parse", "HEAD").decode("ascii").strip()
    seed = _seed_commit(workspace)
    refs = dict(line.split(" ", 1) for line in _git_read(
        workspace, "for-each-ref", "--format=%(refname) %(objectname)",
    ).decode("utf-8").splitlines())
    history = _git_read(workspace, "rev-list", "--all", "--topo-order", "--reverse")
    commits: list[JsonValue] = []
    for sha in history.decode("ascii").splitlines():
        entry = _git_read(workspace, "show", "-s", "--format=%P%x00%s", sha).decode("utf-8")
        parents, subject = entry.removesuffix("\n").split("\0", 1)
        paths = _git_read(workspace, "diff-tree", "--root", "-m", "--no-renames",
                          "--no-commit-id", "--name-only", "-r", "-z", sha)
        changed = {path for path in paths.decode("utf-8").split("\0") if path}
        commits.append({"sha": sha, "parents": parents.split(), "subject": subject,
                        "changed_paths": sorted(changed)})
    return {"schema_version": 1, "head": head, "seed_commit": seed, "refs": refs, "commits": commits}


@contextmanager
def private_test_workspace(
    parent: Path, *, prefix: str, test_python: str | None = None,
) -> Iterator[tuple[Path, dict[str, str]]]:
    """Allocate a disposable test workspace path and an allowlisted child environment."""
    interpreter_directory = str(Path(test_python or sys.executable).absolute().parent)
    env = {name: value for name, value in os.environ.items()
           if name in _TEST_ENV_NAMES or name.startswith("LC_")}
    env["PATH"] = os.pathsep.join((interpreter_directory, os.environ.get("PATH", os.defpath)))
    with tempfile.TemporaryDirectory(prefix=prefix, dir=parent) as scratch:
        root = Path(scratch)
        home = root / "home"
        temporary = root / "tmp"
        home.mkdir()
        temporary.mkdir()
        env.update(HOME=str(home), TMPDIR=str(temporary))
        yield root / "workspace", env


def _run_open_tests(
    capture: Path, argv: list[str], *, pytest_available: bool, test_python: str | None = None,
) -> None:
    if test_python is not None:
        argv = [test_python, *argv[1:]]
    command: dict[str, JsonValue] = {"argv": argv, "exit_code": None, "duration_ms": None,
                                    "stdout": None, "stderr": None, "status": "skipped"}
    if pytest_available:
        with private_test_workspace(capture.parent, prefix=".open-tests-", test_python=test_python) as (workspace, env):
            env["PYTEST_DISABLE_PLUGIN_AUTOLOAD"] = "1"
            _copy_tree(capture / "workspace", workspace)
            with ((capture / "open-tests.stdout").open("wb") as stdout,
                  (capture / "open-tests.stderr").open("wb") as stderr):
                started = time.monotonic_ns()
                command.update(stdout="open-tests.stdout", stderr="open-tests.stderr")
                try:
                    result = subprocess.run(argv, cwd=workspace, stdout=stdout, stderr=stderr,
                                            stdin=subprocess.DEVNULL, env=env, check=False)
                except OSError as error:
                    command.update(status="error", reason=f"could not start open tests: {error}")
                else:
                    command.update(status="failed" if result.returncode else "passed", exit_code=result.returncode)
                command["duration_ms"] = (time.monotonic_ns() - started) // 1_000_000
    else:
        command["reason"] = "pytest-unavailable"
    (capture / "commands.json").write_bytes(canonical_json({"schema_version": 1, "open_tests": command}))


def record_test_command(capture: Path, name: str, command: dict[str, JsonValue]) -> None:
    """Publish a completed subprocess record alongside the existing capture evidence."""
    with reading("capture/commands.json"):
        path = capture / "commands.json"
        document = _versioned_document(path)
        document[name] = command
        with tempfile.TemporaryDirectory(prefix=".commands-", dir=capture) as temporary:
            pending = Path(temporary) / path.name
            pending.write_bytes(canonical_json(document))
            pending.replace(path)


def capture_workspace(
    capture: Path, workspace: Path, run_log: Path | None, case_root: Path,
    test_command: list[str], *, pytest_available: bool, live_seed_digest: str | None = None,
    test_python: str | None = None, recorded: bool = False,
) -> None:
    """Write the immutable workspace, Git, run-log and open-test evidence."""
    with reading("capture directory"):
        if live_seed_digest is None:
            capture.mkdir(mode=0o700 if recorded else 0o777)
            if recorded:
                capture.chmod(0o700, follow_symlinks=False)
    errors: list[JsonValue] = []
    metadata: dict[str, JsonValue] = {"schema_version": 1, "tree_digest": None, "seed_digest": None,
                                     "errors": errors}
    try:
        snapshot = capture / "workspace"
        with reading("workspace"):
            _require_local_git(workspace)
            _copy_tree(workspace, snapshot)
            metadata["tree_digest"] = tree_digest(snapshot)
        with reading("git.json"):
            git = _git_snapshot(snapshot)
            (capture / "git.json").write_bytes(canonical_json(git))
        with reading("seed comparison"):
            expected_seed = seed_digest(case_root)
            metadata["seed_digest"] = expected_seed if live_seed_digest is None else live_seed_digest
            if live_seed_digest is not None and live_seed_digest != expected_seed:
                raise ValueError("the workspace seed digest differs from the case project")
            _verify_seed(snapshot, str(git["seed_commit"]), case_root / "project", recorded=recorded)
        with reading("run-log"):
            if run_log is None or not run_log.exists():
                (capture / "run-log").mkdir()
            else:
                _copy_tree(run_log, capture / "run-log")
        with reading("commands.json"):
            _run_open_tests(capture, test_command, pytest_available=pytest_available, test_python=test_python)
    except SourceError as error:
        errors.append({"source": error.source, "reason": error.reason})
        raise
    finally:
        with reading("capture.json"):
            (capture / "capture.json").write_bytes(canonical_json(metadata))


@dataclass(frozen=True)
class WorkspaceEvaluation:
    source: Path
    case_root: Path
    workflow: str
    workspace: Path
    run_log: Path | None
    out: Path | None
    update: bool = False
    live_seed_digest: str | None = None
    attempt_candidate: AttemptCandidate | None = None
    test_python: str | None = None
    hidden_command_prefix: tuple[str, ...] = ()
    hidden_temporary_parent: Path | None = None
    overlay: Mapping[bytes, bytes] | None = None
    recorded: bool = False


def initial_steps() -> dict[str, JsonValue]:
    return {stage: {"status": "not-run", "reason": None} for stage in WORKSPACE_STAGES}


def _offline_output(args: WorkspaceEvaluation) -> Path:
    inputs = [args.source / CASE_CATALOG_PATH, args.source / "tests" / "expected",
              args.source / "output" / "golden" / "candidates",
              *evaluator_git_paths(args.source), args.case_root, args.workspace]
    if args.run_log is not None:
        inputs.append(args.run_log)
    return output_directory(args.out, inputs)


def evaluate_workspace(args: WorkspaceEvaluation) -> tuple[int, dict[str, JsonValue]]:
    """Capture and evaluate either an offline workspace or the workspace of a live attempt."""
    from golden_hidden import evaluate_hidden_checks, prepare_hidden_checks
    from golden_normalize import _path_normalizer, _physical_absolute, compare_projection, write_projection
    from golden_semantics import (
        derive_check_outcome, evaluate_assertions, extract_facts, unavailable_assertions, write_assertions,
    )

    case_root = args.case_root
    case = load_case(case_root)
    workflows = cast(dict[str, dict[str, JsonValue]], case["workflows"])
    if args.workflow not in workflows:
        raise CaseInputError("unknown-workflow", f"case {case_root.name} has no workflow {args.workflow!r}")
    workflow = workflows[args.workflow]

    steps = initial_steps()
    record: dict[str, JsonValue] = {"schema_version": 1, "case": case_root.name, "workflow": args.workflow,
                                   "out": str(args.out) if args.out is not None else None, "steps": steps,
                                   "workflow_claimed_success": None, "golden": {
                                       "status": "not-run", "expected_sha256": None, "projection_sha256": None,
                                   }}

    def mark_error(stage: str, error: SourceError) -> None:
        steps[stage] = {"status": "error", "source": error.source, "reason": error.reason}
        print(error, file=sys.stderr)

    stage = "capture"
    pytest_available = True
    out: Path | None = None
    evidence = None
    extraction = None
    try:
        out = args.out if args.live_seed_digest is not None else _offline_output(args)
        assert out is not None
        record["out"] = str(out)
        if args.test_python is None:
            try:
                importlib.import_module("pytest")
            except ImportError:
                pytest_available = False
                print(f"pytest is unavailable. Provision it with {PYTEST_PROVISIONING}", file=sys.stderr)

        capture_workspace(out / "capture", args.workspace, args.run_log, case_root,
                          cast(list[str], case["test_command"]), pytest_available=pytest_available,
                          live_seed_digest=args.live_seed_digest, test_python=args.test_python, recorded=args.recorded)
        steps[stage] = {"status": "passed", "reason": None}
        stage = "extract"
        extraction = extract_facts(
            out, case_root, cast(list[str], case["test_globs"]),
            workflow_entry=cast(str, workflow["entry"]), commits=cast(bool, workflow["commits"]),
            expect_flow=cast(str, workflow["expect_flow"]), overlay=args.overlay,
        )
        if extraction.first_error is None:
            steps[stage] = {"status": "passed", "reason": None}
        else:
            mark_error(stage, extraction.first_error)
    except SourceError as error:
        mark_error(stage, error)
        evidence = unavailable_assertions(case, workflow, error)

    prepared_hidden = None
    preparation_error = None
    if out is not None and extraction is not None and extraction.first_error is None:
        try:
            prepared_hidden = prepare_hidden_checks(
                out, case_root, pytest_available=pytest_available, test_python=args.test_python,
                command_prefix=args.hidden_command_prefix, temporary_parent=args.hidden_temporary_parent,
            )
        except SourceError as error:
            preparation_error = error
    if out is not None and extraction is not None:
        try:
            evidence = evaluate_assertions(
                out, case_root, case, workflow, pytest_available=pytest_available,
                normalize_path=_path_normalizer(args.workspace.absolute(), _physical_absolute),
                extraction=extraction,
                seed_replay=dict(prepared_hidden.seed_replay) if prepared_hidden is not None else {},
            )
        except SourceError as error:
            mark_error("assert", error)
            evidence = unavailable_assertions(case, workflow, error)

    assertion_statuses: dict[str, JsonValue] = {}
    if out is not None and evidence is not None:
        phases_status = evidence["SA-02"]["status"]
        if phases_status in {"passed", "failed"}:
            record["workflow_claimed_success"] = phases_status == "passed"
        try:
            assertion_statuses = write_assertions(out, evidence)
            record["assertions"] = assertion_statuses
            first_error = next((value for value in evidence.values() if value["status"] == "error"), None)
            if first_error is not None:
                steps["assert"] = {key: first_error[key] for key in ("status", "reason", "source")
                                   if key in first_error}
            elif "failed" in assertion_statuses.values():
                steps["assert"] = {"status": "failed", "reason": None}
            elif "skipped" in assertion_statuses.values():
                steps["assert"] = {"status": "skipped", "reason": "pytest-unavailable"}
            else:
                steps["assert"] = {"status": "passed", "reason": None}
        except SourceError as error:
            mark_error("assert", error)

    hidden: dict[str, JsonValue] = {}
    if preparation_error is not None:
        mark_error("evaluate", preparation_error)
    elif out is not None and prepared_hidden is not None and assertion_statuses:
        try:
            evaluation, error = evaluate_hidden_checks(
                out, case_root, prepared_hidden, pytest_available=pytest_available, test_python=args.test_python,
                command_prefix=args.hidden_command_prefix, temporary_parent=args.hidden_temporary_parent,
            )
            record.update(evaluation)
            hidden = cast(dict[str, JsonValue], evaluation["hidden"])
            if error is not None:
                raise error
            if pytest_available:
                steps["evaluate"] = {"status": "failed" if "failed" in hidden.values() else "passed",
                                     "reason": None}
            else:
                steps["evaluate"] = {"status": "skipped", "reason": "pytest-unavailable"}
        except SourceError as error:
            mark_error("evaluate", error)

    if out is not None and cast(dict[str, JsonValue], steps["evaluate"])["status"] in {"passed", "failed", "skipped"}:
        if not pytest_available:
            steps["normalize"] = {"status": "skipped", "reason": "pytest-unavailable"}
        else:
            try:
                write_projection(out, case=case_root.name, workflow=args.workflow, workspace=args.workspace)
                steps["normalize"] = {"status": "passed", "reason": None}
            except SourceError as error:
                mark_error("normalize", error)

    outcome = derive_check_outcome(steps, assertion_statuses, hidden)
    record["outcome"] = outcome
    if out is not None and cast(dict[str, JsonValue], steps["normalize"])["status"] == "passed":
        try:
            comparison, golden, candidate = compare_projection(
                args.source, out, case_root, args.workflow, workspace=args.workspace,
                run_log=args.run_log, steps=steps, update=args.update, attempt=args.attempt_candidate,
            )
            steps["compare"] = comparison
            record["golden"] = golden
            if candidate is not None:
                record["candidate"] = str(candidate)
        except SourceError as error:
            mark_error("compare", error)
            cast(dict[str, JsonValue], record["golden"])["status"] = "error"
    comparison_status = cast(dict[str, JsonValue], steps["compare"])["status"]
    if not pytest_available:
        return 3, record
    if outcome == "technically-incomplete" or comparison_status == "error":
        return 8, record
    if outcome == "independently-accepted" and comparison_status == "passed":
        return 0, record
    return 1, record
