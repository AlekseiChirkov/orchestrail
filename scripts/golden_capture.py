"""Capture a finished golden workspace and its open-test evidence."""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
import tempfile
import time
from collections.abc import Iterator, Sequence
from contextlib import contextmanager
from pathlib import Path

from golden_cases import (
    CONTEXT_DIRECTORY, CaseInputError, EnvironmentUnavailable, JsonValue, WorkspaceLocationError,
    _git, _project_files, _tree_files, _versioned_document, canonical_json, seed_digest, tree_digest,
)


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


def _verify_seed(workspace: Path, seed_commit: str, seed: Path) -> None:
    files = {path: source for path, source in _project_files(seed.resolve(strict=True)).items()
             if path.split("/", 1)[0] != CONTEXT_DIRECTORY}
    tracked = git_tree(workspace, seed_commit)
    for path in sorted(files.keys() | tracked.keys()):
        if path not in files or path not in tracked:
            raise ValueError(f"seed commit differs from the case project at {path}")
        mode, object_id = tracked[path]
        expected_mode = "100755" if files[path].stat().st_mode & 0o111 else "100644"
        if mode != expected_mode or git_blob(workspace, object_id) != files[path].read_bytes():
            raise ValueError(f"seed commit differs from the case project at {path}")


def _git_snapshot(workspace: Path) -> dict[str, JsonValue]:
    head = _git_read(workspace, "rev-parse", "HEAD").decode("ascii").strip()
    roots = _git_read(workspace, "rev-list", "--max-parents=0", "HEAD").decode("ascii").splitlines()
    if len(roots) != 1:
        raise ValueError(f"expected a single seed commit reachable from HEAD, found {len(roots)}")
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
    return {"schema_version": 1, "head": head, "seed_commit": roots[0], "refs": refs, "commits": commits}


@contextmanager
def private_test_workspace(parent: Path, *, prefix: str) -> Iterator[tuple[Path, dict[str, str]]]:
    """Allocate a disposable test workspace path and an allowlisted child environment."""
    interpreter_directory = str(Path(sys.executable).absolute().parent)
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


def _run_open_tests(capture: Path, argv: list[str], *, pytest_available: bool) -> None:
    command: dict[str, JsonValue] = {"argv": argv, "exit_code": None, "duration_ms": None,
                                    "stdout": None, "stderr": None, "status": "skipped"}
    if pytest_available:
        with private_test_workspace(capture.parent, prefix=".open-tests-") as (workspace, env):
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
    test_command: list[str], *, pytest_available: bool,
) -> None:
    """Write the immutable workspace, Git, run-log and open-test evidence."""
    with reading("capture directory"):
        capture.mkdir()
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
            metadata["seed_digest"] = seed_digest(case_root)
            _verify_seed(snapshot, str(git["seed_commit"]), case_root / "project")
        with reading("run-log"):
            if run_log is None or not run_log.exists():
                (capture / "run-log").mkdir()
            else:
                _copy_tree(run_log, capture / "run-log")
        with reading("commands.json"):
            _run_open_tests(capture, test_command, pytest_available=pytest_available)
    except SourceError as error:
        errors.append({"source": error.source, "reason": error.reason})
        raise
    finally:
        with reading("capture.json"):
            (capture / "capture.json").write_bytes(canonical_json(metadata))
