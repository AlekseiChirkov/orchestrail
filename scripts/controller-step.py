#!/usr/bin/env python3
"""Observe deterministic checkpoint facts without changing the repository.

Usage: python3 -I scripts/controller-step.py <command> [options].
Commands: version, inspect, attempt, compose, render, receipt, reconcile, summary.
Exit 0: completed; 1: rejected or incomplete facts; 2: invalid invocation;
3: unavailable runtime. JSON is canonical UTF-8; diagnostics contain no inputs.
"""

import sys


class ControllerError(Exception):
    """A public failure with a stable exit status and safe diagnostic."""

    code: str
    status: int
    detail: str

    def __init__(self, code: str, status: int, detail: str) -> None:
        self.code = code
        self.status = status
        self.detail = detail
        super().__init__(code + ": " + detail)


def require_python(version: tuple) -> None:
    if version < (3, 11):
        raise ControllerError("unavailable", 3, "python-unsupported")


try:
    require_python(tuple(sys.version_info))
except ControllerError as runtime_error:
    sys.stderr.write(str(runtime_error) + "\n")
    raise SystemExit(runtime_error.status)

# Keep syntax above and below the version guard parseable by older Python 3.
import difflib
import hashlib
import json
import os
from pathlib import Path
import re
import selectors
import shutil
import signal
import stat
import subprocess
import time
from dataclasses import dataclass, field
from typing import Callable, TypeVar


INPUT_LIMIT = 1_048_576
GIT_LIMIT = 16 * INPUT_LIMIT
GIT_TIMEOUT = 10
LEAF_PATTERN = r"T-[0-9]{2,}[a-z]?(?:-fix-[a-z0-9]+(?:-[a-z0-9]+)*)?"
ATTEMPT_PATTERN = LEAF_PATTERN + r"\.(?:implementer|validator)\.[1-9][0-9]*"
EVENT_PATTERN = ATTEMPT_PATTERN + r"\.(?:red|pinned|green|review)"
CHECKPOINT_KINDS = ("red", "pinned", "green", "review")
ROLES = ("implementer", "validator")
JOURNAL_DIRS = ("attempts", "reports", "messages", "proposals", "receipts")
STOP_CODES = (
    "checkpoint-mismatch", "worktree-changed", "block-invalid", "red-not-established",
    "report-form-unexpected", "report-contains-marker", "delta-truncated", "delta-invalid",
    "event-exists", "conflict", "op-not-allowed", "transition-not-allowed",
    "protected-field", "target-missing", "not-applied", "partial", "diverged",
    "commit-mismatch", "commit-missing", "manual-unconfirmed", "proposal-missing",
    "journal-record-invalid", "input-too-large", "file-missing", "invalid-arguments",
    "unknown-command",
)
RECORD_SCHEMAS = {name: 1 for name in (
    "checkpoint_attempt", "checkpoint_message", "checkpoint_proposal", "checkpoint_receipt",
    "checkpoint_reconciliation", "checkpoint_summary", "controller_inspection",
)}
BODY_FIELDS = {
    "last_action", "target_files", "blocker", "notes", "repo", "branch", "base_branch",
    "base_commit", "commits", "pr", "children",
}
HEADER_FIELDS = {
    "atomic-tests", "atomic-execution", "atomic-validation", "rollup", "integration-validation",
}
T = TypeVar("T")


def canonical(value: object, *, newline: bool = True) -> bytes:
    text = json.dumps(value, sort_keys=True, ensure_ascii=False,
                      separators=(",", ":"), allow_nan=False)
    return (text + ("\n" if newline else "")).encode("utf-8")


def digest(data: bytes) -> str:
    return "sha256:" + hashlib.sha256(data).hexdigest()


def safe_detail(value: object) -> str:
    return "".join(character if character.isprintable() else "?" for character in str(value))


class ReadError(Exception):
    """An isolated fact read failed; other reads remain useful."""

    code: str
    source: str
    partial: dict | None

    def __init__(self, code: str, source: object) -> None:
        self.code = code
        self.source = str(source)
        self.partial = None
        super().__init__(code + ": " + safe_detail(source))


def contained(path: Path, root: Path) -> bool:
    return path == root or root in path.parents


def checked_path(path: Path, root: Path) -> Path:
    try:
        physical = path.resolve()
    except (OSError, RuntimeError) as error:
        raise ReadError("unreadable", path) from error
    if not contained(physical, root.resolve()):
        raise ReadError("unreadable", path)
    return physical


def read_bytes(path: Path, *, root: Path | None = None, limit: int = INPUT_LIMIT) -> bytes:
    """Read one bounded regular file, rejecting links outside its declared root."""
    try:
        target = checked_path(path, root) if root is not None else path
        info = target.stat()
        if not stat.S_ISREG(info.st_mode) or not info.st_mode & 0o444:
            raise ReadError("unreadable", path)
        if info.st_size > limit:
            raise ReadError("too-large", path)
        descriptor = os.open(target, os.O_RDONLY | os.O_NONBLOCK | getattr(os, "O_NOFOLLOW", 0))
        with os.fdopen(descriptor, "rb") as stream:
            opened = os.fstat(stream.fileno())
            if not stat.S_ISREG(opened.st_mode) or opened.st_size > limit:
                raise ReadError("too-large" if opened.st_size > limit else "unreadable", path)
            data = stream.read(limit + 1)
        if len(data) > limit:
            raise ReadError("too-large", path)
        return data
    except FileNotFoundError as error:
        raise ReadError("missing", path) from error
    except OSError as error:
        raise ReadError("unreadable", path) from error


def decode(data: bytes, source: object) -> str:
    try:
        text = data.decode("utf-8")
    except UnicodeError as error:
        raise ReadError("invalid-utf8", source) from error
    if "\x00" in text:
        raise ReadError("parse-error", source)
    return text


def strict_object(pairs: list[tuple[str, object]]) -> dict:
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate key")
        result[key] = value
    return result


def invalid_constant(value: str) -> None:
    raise ValueError("nonfinite constant")


def parse_json(data: bytes, source: object) -> dict:
    try:
        result = json.loads(decode(data, source), object_pairs_hook=strict_object,
                            parse_constant=invalid_constant)
        # JSON decoding accepts escaped lone surrogates and overflowing floats.
        # Require a canonical UTF-8 representation before using any payload.
        canonical(result, newline=False)
    except (ValueError, RecursionError) as error:
        raise ReadError("parse-error", source) from error
    if not isinstance(result, dict):
        raise ReadError("parse-error", source)
    return result


def git_environment() -> dict[str, str]:
    environment = {key: os.environ[key] for key in ("PATH", "HOME") if key in os.environ}
    environment.update({
        "GIT_OPTIONAL_LOCKS": "0", "GIT_TERMINAL_PROMPT": "0", "LC_ALL": "C",
        "GIT_CONFIG_NOSYSTEM": "1", "GIT_CONFIG_GLOBAL": os.devnull,
        "GIT_ATTR_NOSYSTEM": "1", "GIT_NO_REPLACE_OBJECTS": "1",
        "GIT_NO_LAZY_FETCH": "1", "GIT_PAGER": "cat", "PAGER": "cat",
    })
    return environment


def capture_process(argv: list[str], cwd: Path, environment: dict[str, str],
                    data: bytes | None = None, *, hash_stdout: bool = False) -> tuple[int, bytes]:
    """Bound captured output and lifetime, or stream product stdout into its digest."""
    try:
        process = subprocess.Popen(argv, cwd=cwd, env=environment, stdin=subprocess.PIPE,
                                   stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                   start_new_session=True)
    except OSError as error:
        raise ReadError("git-failed", cwd) from error
    output = bytearray()
    hasher = hashlib.sha256() if hash_stdout else None
    total = 0
    pending = memoryview(data or b"")
    deadline = time.monotonic() + GIT_TIMEOUT
    completed = False
    try:
        with selectors.DefaultSelector() as selector:
            for stream in (process.stdout, process.stderr):
                os.set_blocking(stream.fileno(), False)
                selector.register(stream, selectors.EVENT_READ)
            if pending:
                os.set_blocking(process.stdin.fileno(), False)
                selector.register(process.stdin, selectors.EVENT_WRITE)
            else:
                process.stdin.close()
            while selector.get_map():
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    raise ReadError("git-failed", cwd)
                for key, _ in selector.select(remaining):
                    stream = key.fileobj
                    if stream is process.stdin:
                        count = os.write(stream.fileno(), pending[:65536])
                        pending = pending[count:]
                        if not pending:
                            selector.unregister(stream)
                            stream.close()
                        continue
                    chunk = os.read(stream.fileno(), 65536)
                    if not chunk:
                        selector.unregister(stream)
                        stream.close()
                        continue
                    if stream is process.stdout and hasher is not None:
                        hasher.update(chunk)
                        continue
                    total += len(chunk)
                    if total > GIT_LIMIT:
                        raise ReadError("too-large", "git output")
                    if stream is process.stdout:
                        output.extend(chunk)
            status = process.wait(timeout=max(0.01, deadline - time.monotonic()))
            completed = True
        result = ("sha256:" + hasher.hexdigest()).encode("ascii") if hasher is not None else bytes(output)
        return status, result
    except (OSError, subprocess.TimeoutExpired) as error:
        raise ReadError("git-failed", cwd) from error
    finally:
        if not completed:
            try:
                os.killpg(process.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            process.wait()
        for stream in (process.stdin, process.stdout, process.stderr):
            if not stream.closed:
                stream.close()


@dataclass
class Git:
    work: Path
    executable: str
    environment: dict[str, str] = field(default_factory=git_environment)

    def run(self, *args: str, data: bytes | None = None,
            config: tuple[str, ...] = (), allow_failure: bool = False,
            hash_stdout: bool = False) -> tuple[int, bytes]:
        allowed = {"rev-parse", "status", "merge-base", "cat-file", "diff-tree", "ls-files", "check-attr"}
        if (not args or args[0] not in allowed
                or hash_stdout and (len(args) != 3 or args[:2] != ("cat-file", "blob"))):
            raise ReadError("git-failed", self.work)
        options = ("core.fsmonitor=false", "core.untrackedCache=false", "core.hooksPath=" + os.devnull,
                   "core.pager=cat", "gc.auto=0", "maintenance.auto=false", "submodule.recurse=false")
        argv = [self.executable, "--no-pager", "--literal-pathspecs"]
        for option in options + config:
            argv.extend(("-c", option))
        status, output = capture_process(argv + list(args), self.work, self.environment, data,
                                         hash_stdout=hash_stdout)
        if status and not allow_failure:
            raise ReadError("git-failed", "git " + args[0])
        return status, output

    def output(self, *args: str) -> bytes:
        return self.run(*args)[1]

    def repository(self) -> tuple[dict, bytes]:
        top = self.output("rev-parse", "--show-toplevel")
        top_path = self.repository_path(top)
        observed = {"worktree_id": digest(str(top_path).encode("utf-8")), "top_level": str(top_path)}
        try:
            common = self.output("rev-parse", "--path-format=absolute", "--git-common-dir")
            common_path = self.repository_path(common)
        except ReadError as error:
            error.partial = observed
            raise
        observed["repository_id"] = digest(str(common_path).encode("utf-8"))
        return observed, top + common

    def repository_path(self, data: bytes) -> Path:
        try:
            path = Path(data.decode("utf-8").removesuffix("\n"))
            if not path.is_absolute():
                raise ValueError("repository path must be absolute")
            return path.resolve()
        except (ValueError, UnicodeError, OSError, RuntimeError) as error:
            raise ReadError("git-failed", self.work) from error

    def head(self) -> tuple[dict, bytes]:
        head = self.output("rev-parse", "--verify", "HEAD")
        branch = self.output("rev-parse", "--symbolic-full-name", "HEAD")
        try:
            revision, name = head.decode("ascii").strip(), branch.decode("utf-8").strip()
        except UnicodeError as error:
            raise ReadError("git-failed", self.work) from error
        return {"branch": None if name == "HEAD" else name.removeprefix("refs/heads/"), "head_revision": revision}, head + branch

    def status(self) -> tuple[list[str], bytes]:
        tracked = self.output("ls-files", "-z", "--cached")
        drivers = set()
        if tracked:
            attributes = self.run("check-attr", "-z", "--stdin", "filter", data=tracked)[1]
            parts = attributes.split(b"\x00")
            if parts[-1] != b"" or (len(parts) - 1) % 3:
                raise ReadError("git-failed", "git check-attr")
            for name in parts[2:-1:3]:
                # Sentinel spellings can also name real configured drivers.
                # Disabling all returned names is harmless for sentinel states.
                if not re.fullmatch(rb"[A-Za-z0-9][A-Za-z0-9._-]*", name):
                    raise ReadError("git-failed", "unsupported filter attribute")
                drivers.add(name.decode("ascii"))
        overrides = tuple(option for name in sorted(drivers) for option in (
            "filter." + name + ".clean=", "filter." + name + ".process=",
            "filter." + name + ".required=false"))
        # Recursive submodule status may run the nested repository's filters.
        # Observe changed gitlink revisions without launching those worktree scans.
        raw = self.run("status", "--ignore-submodules=dirty", "--porcelain=v1", "-z",
                       "--untracked-files=all", "--no-renames", config=overrides)[1]
        prefix = decode(self.output("rev-parse", "--show-prefix"), "git rev-parse").removesuffix("\n")
        paths = []
        for item in raw.split(b"\x00"):
            if not item:
                continue
            if len(item) < 4 or item[2:3] != b" ":
                raise ReadError("git-failed", "git status")
            try:
                path = item[3:].decode("utf-8")
                paths.append(os.path.relpath(path, prefix) if prefix else path)
            except UnicodeError as error:
                raise ReadError("invalid-utf8", "git status") from error
        return sorted(set(paths)), raw


def require_environment() -> tuple[str, dict[str, list[str]]]:
    executable = shutil.which("git", path=os.environ.get("PATH", os.defpath))
    if executable is None:
        raise ControllerError("unavailable", 3, "git-unavailable")
    try:
        probe = Git(Path.cwd(), executable)
        probe.run("rev-parse", "--local-env-vars")
    except ReadError as error:
        raise ControllerError("unavailable", 3, "git-unavailable") from error
    source = Path(os.environ.get("ORCHESTRAIL_HOME") or Path(__file__).resolve().parent.parent)
    path = source / "rules/contract-reports.md"
    try:
        text = decode(read_bytes(path), path)
        forms = {}
        for form in ("RED", "GREEN", "Check", "Completion"):
            matches = re.findall(r"^Report fields — " + form + r": (.+)$", text, re.M)
            if len(matches) != 1:
                raise ReadError("parse-error", path)
            names = matches[0].split(" | ")
            if not all(names) or len(names) != len(set(names)) or names[0] != "Boundary":
                raise ReadError("parse-error", path)
            forms[form] = names
    except ReadError as error:
        raise ControllerError("unavailable", 3, "report-contract-unavailable") from error
    return executable, forms


def version_document() -> dict:
    return {"schema_version": 1, "kind": "controller_version", "record_schemas": RECORD_SCHEMAS,
            "registries": {"checkpoint_kinds": list(CHECKPOINT_KINDS),
                           "delta_operations": ["plan-status", "block-field", "block-notes-append",
                                                "section-append", "request"],
                           "disable": "ORCHESTRAIL_CONTROLLER_STEP=off",
                           "exit_codes": {"0": "completed", "1": "rejected",
                                          "2": "invalid-invocation", "3": "unavailable"},
                           "journal": list(JOURNAL_DIRS), "stop_codes": list(STOP_CODES)}}


def lf_lines(text: str) -> list[str]:
    """Preserve physical LF lines and every other UTF-8 character verbatim."""
    pieces = text.split("\n")
    return [line + "\n" for line in pieces[:-1]] + ([pieces[-1]] if pieces[-1] else [])


def section_lines(text: str, heading: str) -> list[str]:
    """Select one exact section outside fences, preserving its original line bytes."""
    result = []
    found = 0
    active = False
    fence = None
    for line in lf_lines(text):
        marker = re.match(r"^ {0,3}(```|~~~)", line)
        if marker:
            if fence is None:
                fence = marker[1]
            elif marker[1] == fence:
                fence = None
            if active:
                result.append(line)
            continue
        if fence is None:
            if line.rstrip("\n") == heading:
                found += 1
                active = True
                continue
            if re.match(r"^#{1,2} ", line):
                active = False
        if active:
            result.append(line)
    if found != 1:
        raise ReadError("parse-error", heading)
    return result


def unfenced_lines(lines: list[str]) -> list[str]:
    result = []
    fence = None
    for line in lines:
        marker = re.match(r"^ {0,3}(```|~~~)", line)
        if marker:
            if fence is None:
                fence = marker[1]
            elif marker[1] == fence:
                fence = None
        elif fence is None:
            result.append(line)
    return result


@dataclass
class FieldGroup:
    name: str
    lines: list[str]


@dataclass
class Block:
    leaf_id: str
    composite: bool
    header: dict[str, str]
    groups: list[FieldGroup] = field(default_factory=list)
    raw: list[str] = field(default_factory=list)
    invalid: bool = False

    def values(self, name: str) -> list[str]:
        return [line for group in self.groups if group.name == name for line in group.lines]

    def value(self, name: str) -> str | None:
        values = self.values(name)
        return "\n".join(values).strip() or None if values else None


def block_header(line: str) -> Block | None:
    match = re.fullmatch(r"(?:(\[[^\]]+\]) )?(" + LEAF_PATTERN + r") \| ([^|]+?) \|(.+)", line.rstrip("\n"))
    if match is None:
        return None
    fields = {}
    invalid = False
    for part in match[4].split("|"):
        value = re.fullmatch(r" ([a-z][a-z-]*): ?([^|]*?) *", part)
        if value is None or value[1] in fields:
            invalid = True
        else:
            fields[value[1]] = value[2]
    return Block(match[2], match[1] == "[composite]", fields, raw=[line], invalid=invalid)


def parse_blocks(text: str) -> dict[str, Block]:
    lines = section_lines(text, "## Subtask Progress")
    blocks = {}
    current = None
    fence = None
    group = None
    for index, line in enumerate(lines):
        marker = re.match(r"^( {0,3})(```|~~~)", line)
        if fence is not None:
            if current is not None:
                current.raw.append(line)
            if marker and marker[2] == fence:
                fence = None
            continue
        if marker:
            if not marker[1]:
                current, group = None, None
            fence = marker[2]
            if current is not None:
                current.raw.append(line)
            continue
        header = block_header(line)
        if header:
            current, group = header, None
            if header.leaf_id in blocks:
                blocks[header.leaf_id].invalid = True
                current.invalid = True
            else:
                blocks[header.leaf_id] = header
            continue
        if current is None:
            continue
        if line == "\n":
            next_line = next((item for item in lines[index + 1:] if item != "\n"), "")
            if not (next_line.startswith("   ") or re.match(r"^ {1,3}(```|~~~)", next_line)):
                current, group = None, None
                continue
        elif line and not line[0].isspace():
            current, group = None, None
            continue
        current.raw.append(line)
        named = re.fullmatch(r"  ([a-z][a-z0-9_-]*):( .*)?\n?", line)
        if named:
            if named[1] in BODY_FIELDS - {"notes"} and any(item.name == named[1] for item in current.groups):
                current.invalid = True
            group = FieldGroup(named[1], [(named[2] or "").strip()])
            current.groups.append(group)
        elif line.startswith("   ") or line == "\n":
            if group is None:
                current.invalid = True
            else:
                group.lines.append(line.strip())
        else:
            current.invalid = True
    if fence is not None and current is not None:
        current.invalid = True
    return blocks


def note_entries(block: Block) -> list[str]:
    entries = []
    for line in block.values("notes"):
        pieces = []
        for piece in line.split("; "):
            piece = piece.strip()
            if not piece:
                continue
            digest_continuation = (pieces and pieces[-1].startswith("tdd: red digest —")
                                   and not piece.startswith(("tdd:", "context-", "verification:"))
                                   and re.fullmatch(r".+ → test_\w+(, test_\w+)*", piece))
            if digest_continuation:
                pieces[-1] += "; " + piece
            else:
                pieces.append(piece)
        entries.extend(pieces)
    return entries


def comma_values(value: str | None) -> list[str]:
    return [item.strip() for item in (value or "").split(",") if item.strip()]


def commit_revisions(value: str | None) -> list[str]:
    """Read `commits:`: full revisions, each with an optional summary that can hold commas.

    An entry that names no full revision is returned as written, so that boundaries refuse
    it instead of reading it as part of the previous summary.
    """
    if value in (None, "none", "\u2014"):
        return []
    revisions, titled = [], False
    for piece in comma_values(value):
        match = re.fullmatch(r"([0-9a-f]{64}|[0-9a-f]{40})(?:\s+(\S.*))?", piece)
        if match:
            revisions.append(match[1])
            titled = match[2] is not None
        elif not titled or re.match(r"[0-9a-fA-F]{7,64}\s+[a-z]+(?:\([^)]*\))?!?: ", piece):
            revisions.append(piece)
            titled = False
    return revisions


def leaf_document(block: Block, blocks: dict[str, Block]) -> dict:
    result = {"id": block.leaf_id,
              "atomic_tests": block.header.get("atomic-tests"),
              "atomic_execution": block.header.get("atomic-execution"),
              "atomic_validation": block.header.get("atomic-validation")}
    for name in ("last_action", "blocker", "repo", "branch", "base_branch", "base_commit", "pr"):
        result[name] = block.value(name)
    result["target_files"] = comma_values(block.value("target_files"))
    result["commits"] = commit_revisions(block.value("commits"))
    result["notes"] = note_entries(block)
    result["unknown_fields"] = sorted({item.name for item in block.groups if item.name not in BODY_FIELDS}
                                      | (set(block.header) - HEADER_FIELDS))
    result["composite_parent"] = next((parent.leaf_id for parent in blocks.values()
                                       if parent.composite and block.leaf_id in comma_values(parent.value("children"))), None)
    result["description_path"] = None
    return result


def task_document(text: str, task: Path) -> dict:
    front = text.split("\n## ", 1)[0]
    flows = re.findall(r"^flow: (.+)$", front, re.M)
    if len(flows) > 1:
        raise ReadError("parse-error", "flow")
    phases = {}
    for line in unfenced_lines(section_lines(text, "## Phases")):
        match = re.fullmatch(r"- ([a-z][a-z-]*): (\S+)\n?", line)
        if match:
            if match[1] in phases:
                raise ReadError("parse-error", "phases")
            phases[match[1]] = match[2]
    if not phases:
        raise ReadError("parse-error", "phases")
    return {"task_id": task.name, "flow": flows[0] if flows else None, "phases": phases}


def parse_plan(text: str) -> list[dict]:
    lines = unfenced_lines(section_lines(text, "## Subtasks"))
    tables = []
    current = []
    for line in lines + [""]:
        if line.startswith("|"):
            current.append([cell.strip() for cell in line.strip().strip("|").split("|")])
        elif current:
            tables.append(current)
            current = []
    matching = [table for table in tables if "ID" in table[0]]
    if len(matching) != 1:
        raise ReadError("parse-error", "plan table")
    table = matching[0]
    header = table[0]
    if (len(header) != len(set(header)) or not {"ID", "Status", "Depends On"} <= set(header)
            or len(table) < 2 or len(table[1]) != len(header)
            or any(not re.fullmatch(r":?-+:?", cell) for cell in table[1])):
        raise ReadError("parse-error", "plan table")
    rows = []
    identifiers = set()
    for cells in table[2:]:
        if len(cells) != len(header):
            raise ReadError("parse-error", "plan row")
        record = dict(zip(header, cells))
        leaf = record["ID"]
        kind = record.get("Type", "leaf")
        if not re.fullmatch(LEAF_PATTERN, leaf) or leaf in identifiers or kind not in ("leaf", "composite"):
            raise ReadError("parse-error", "plan row")
        identifiers.add(leaf)
        dependencies = [] if record["Depends On"] in ("—", "-", "") else comma_values(record["Depends On"])
        rows.append({"id": leaf, "type": kind, "status": record["Status"],
                     "depends_on": dependencies, "dependencies_satisfied": False})
    return rows


def dependency_facts(rows: list[dict], blocks: dict[str, Block]) -> set[str]:
    indexed = {row["id"]: row for row in rows}
    obstacles = set()
    counts = {}
    dependents = {leaf: [] for leaf in indexed}
    for row in rows:
        dependencies = row["depends_on"]
        if any(leaf not in indexed for leaf in dependencies):
            obstacles.add("dependency-unknown")
        row["dependencies_satisfied"] = all(
            leaf in indexed and indexed[leaf]["status"] in ("done", "reviewed")
            and (indexed[leaf]["type"] != "composite"
                 or (leaf in blocks and not blocks[leaf].invalid
                     and blocks[leaf].header.get("integration-validation") == "complete"))
            for leaf in dependencies)
        counts[row["id"]] = sum(leaf in indexed for leaf in dependencies)
        for leaf in dependencies:
            if leaf in indexed:
                dependents[leaf].append(row["id"])
    ready = [leaf for leaf, count in counts.items() if count == 0]
    visited = 0
    while ready:
        leaf = ready.pop()
        visited += 1
        for dependent in dependents[leaf]:
            counts[dependent] -= 1
            if counts[dependent] == 0:
                ready.append(dependent)
    if visited < len(indexed):
        obstacles.add("dependency-cycle")
    return obstacles


def description_path(task: Path, leaf: str) -> Path:
    try:
        paths = sorted(path for path in task.rglob("description.md")
                       if path.parent.name == leaf or path.parent.name.startswith(leaf + "-"))
    except OSError as error:
        raise ReadError("unreadable", "leaf-description") from error
    if len(paths) != 1:
        raise ReadError("missing" if not paths else "parse-error", "leaf-description")
    return paths[0]


@dataclass
class Journal:
    files: dict[str, bytes] = field(default_factory=dict)
    records: dict[str, dict] = field(default_factory=dict)

    def sha256(self) -> str:
        return digest(canonical({name: digest(data) for name, data in self.files.items()}))


def read_journal(task: Path, *, parse_records: bool = True) -> Journal:
    root = checked_path(task / "checkpoints", task)
    journal = Journal()
    if not root.exists():
        return journal
    try:
        for directory in JOURNAL_DIRS:
            parent = checked_path(root / directory, task)
            if not parent.exists():
                continue
            for path in sorted(parent.iterdir()):
                if path.name.endswith(".tmp"):
                    continue
                data = read_bytes(path, root=task)
                name = directory + "/" + path.name
                journal.files[name] = data
                if not parse_records:
                    continue
                if path.suffix == ".json":
                    record = parse_json(data, path)
                    expected = {"attempts": "checkpoint_attempt", "messages": "checkpoint_message",
                                "proposals": "checkpoint_proposal", "receipts": "checkpoint_receipt"}.get(directory)
                    if (type(record.get("schema_version")) is not int or record["schema_version"] != 1
                            or record.get("kind") != expected):
                        raise ReadError("parse-error", path)
                    if directory in ("messages", "proposals"):
                        key = "payload_digest" if directory == "messages" else "proposal_id"
                        payload = {name: value for name, value in record.items() if name != key}
                        if record.get(key) != digest(canonical(payload, newline=False)):
                            raise ReadError("parse-error", path)
                    journal.records[name] = record
                elif directory == "reports" and path.suffix == ".md":
                    # Composition classifies report decoding failures as a boundary
                    # fallback. Inspection must retain those same raw observations.
                    pass
                elif directory != "proposals" or path.suffix != ".patch":
                    raise ReadError("parse-error", path)
    except OSError as error:
        raise ReadError("unreadable", root) from error
    return journal


def journal_document(journal: Journal, leaf: str | None, context: "Context | None" = None) -> dict | None:
    if leaf is None:
        return None
    active = {role: None for role in ROLES}
    for record in journal.records.values():
        if record.get("kind") != "checkpoint_attempt" or record.get("leaf_id") != leaf:
            continue
        role, attempt = record.get("role"), record.get("attempt")
        if role not in ROLES or type(attempt) is not int or attempt < 1:
            raise ReadError("parse-error", "journal attempt")
        identifier = leaf + "." + role + "." + str(attempt)
        if record.get("attempt_id") != identifier:
            raise ReadError("parse-error", "journal attempt")
        if active[role] is None or int(active[role].rsplit(".", 1)[1]) < attempt:
            active[role] = identifier
    projected = {}
    if any(re.match(r"(?:reports|messages|proposals|receipts)/" + re.escape(leaf) + r"\.", name)
           for name in journal.files):
        try:
            _, schemas = require_environment()
            document = recovery_document(context, schemas, journal)[0]
            for event in document["events"]:
                if event["event_id"] is None or event["attempt_id"].rsplit(".", 2)[0] != leaf:
                    continue
                if event["state"] == "invalid":
                    raise ReadError("parse-error", "checkpoint event")
                kind = event["expected"]
                previous = projected.get(kind)
                if previous is None or int(event["attempt_id"].rsplit(".", 1)[1]) > int(previous["event_id"].rsplit(".", 2)[1]):
                    projected[kind] = {"event_id": event["event_id"], "state": event["state"]}
        except (CheckpointRejected, ControllerError) as error:
            raise ReadError("parse-error", "checkpoint event") from error
    return {"active_attempts": active, "events": projected}


@dataclass
class Inspection:
    reads: list[dict] = field(default_factory=list)
    obstacles: set[str] = field(default_factory=set)

    def has_error(self, name: str) -> bool:
        return any(read["name"] == name and read["status"] == "error" for read in self.reads)

    def observe(self, name: str, source: str, reader: Callable[[], tuple[T, bytes | None]],
                default: T) -> T:
        record = {"name": name, "status": "ok", "source": source, "sha256": None, "error_code": None}
        try:
            result, data = reader()
            record["sha256"] = digest(data) if data is not None else None
        except ReadError as error:
            record.update(status="error", error_code=error.code)
            result = error.partial if error.partial is not None else default
        self.reads.append(record)
        return result


def file_reader(path: Path, task: Path, parser: Callable[[str], T]) -> tuple[T, bytes]:
    data = read_bytes(path, root=task)
    return parser(decode(data, path)), data


@dataclass
class Context:
    work: Path
    task: Path
    git: Git


def observe_repository(facts: Inspection, context: Context) -> dict:
    work, task, git = context.work, context.task, context.git
    repository = {"repository_id": None, "worktree_id": None, "top_level": None,
                  "branch": None, "head_revision": None, "dirty_paths": []}
    repository.update(facts.observe("git-repository", "git:" + str(work) + ":repository", git.repository, {}))
    if repository["top_level"] and not contained(task, Path(repository["top_level"])):
        raise ControllerError("target-outside-repository", 2, "task directory")
    repository.update(facts.observe("git-head", "git:" + str(work) + ":HEAD", git.head, {}))
    repository["dirty_paths"] = facts.observe("git-status", "git:" + str(work) + ":status", git.status, [])
    return repository


def read_task_blocks(task: Path) -> dict[str, Block]:
    return parse_blocks(decode(read_bytes(task / "state.md", root=task), "task:state.md"))


def read_leaf_block(task: Path, leaf: str) -> tuple[dict, bytes]:
    blocks = read_task_blocks(task)
    block = blocks.get(leaf)
    if block is None or block.invalid or block.composite:
        raise ReadError("parse-error", "leaf-block")
    return leaf_document(block, blocks), "".join(block.raw).encode("utf-8")


def read_description(task: Path, leaf: str) -> tuple[str, bytes]:
    path = description_path(task, leaf)
    data = read_bytes(path, root=task)
    decode(data, path)
    return "task:" + path.relative_to(task).as_posix(), data


def observe_leaf(facts: Inspection, task: Path, leaf: str) -> dict | None:
    selected = facts.observe("leaf-block", "task:state.md#" + leaf,
                             lambda: read_leaf_block(task, leaf), None)
    if facts.has_error("leaf-block"):
        facts.obstacles.add("block-invalid")
    description = facts.observe("leaf-description", "task:" + leaf + "*/description.md",
                                lambda: read_description(task, leaf), None)
    if selected is not None:
        selected["description_path"] = description
    if description is not None:
        facts.reads[-1]["source"] = description
    if facts.reads[-1]["error_code"] == "missing":
        facts.obstacles.add("description-missing")
    elif facts.reads[-1]["error_code"] == "parse-error":
        facts.obstacles.add("description-ambiguous")
    return selected


def branch_obstacles(git: Git, selected: dict | None, repository: dict) -> set[str]:
    obstacles = set()
    if selected is None:
        return obstacles
    if selected["branch"] and repository["branch"] != selected["branch"]:
        obstacles.add("branch-mismatch")
    base = selected["base_commit"]
    if not base:
        return obstacles
    try:
        if not re.fullmatch(r"[0-9a-f]{40}|[0-9a-f]{64}", base):
            raise ReadError("git-failed", "base_commit")
        status = git.run("merge-base", "--is-ancestor", base, "HEAD", allow_failure=True)[0]
        if status:
            obstacles.add("base-commit-not-ancestor")
    except ReadError:
        obstacles.add("base-commit-not-ancestor")
    return obstacles


def observe_journal(facts: Inspection, task: Path, leaf: str | None, context: Context) -> dict | None:
    def read_events() -> tuple[dict | None, bytes | None]:
        journal = read_journal(task)
        inventory = canonical({name: digest(data) for name, data in journal.files.items()})
        return journal_document(journal, leaf, context), inventory if (task / "checkpoints").exists() else None
    events = facts.observe("journal", "task:checkpoints", read_events, None)
    if facts.has_error("journal"):
        facts.obstacles.add("journal-record-invalid")
    return events


def observe_plan(facts: Inspection, task: Path, leaf: str | None) -> list[dict]:
    rows = facts.observe("plan", "task:plan.md", lambda: file_reader(task / "plan.md", task, parse_plan), [])
    if facts.reads[-1]["error_code"] == "parse-error":
        facts.obstacles.add("plan-table-invalid")
    if leaf is not None and not facts.has_error("plan") and not any(row["id"] == leaf for row in rows):
        facts.obstacles.add("plan-row-missing")
    try:
        blocks = read_task_blocks(task)
    except ReadError:
        blocks = {}
    facts.obstacles.update(dependency_facts(rows, blocks))
    return rows


def mark_task_unreadable(facts: Inspection, leaf: str | None) -> None:
    sources = [("task-state", "task:state.md"), ("plan", "task:plan.md")]
    if leaf is not None:
        sources.extend((("leaf-block", "task:state.md#" + leaf),
                        ("leaf-description", "task:" + leaf + "*/description.md")))
    sources.append(("journal", "task:checkpoints"))
    for name, source in sources:
        facts.reads.append({"name": name, "status": "error", "source": source,
                            "sha256": None, "error_code": "unreadable"})


def inspect_document(context: Context, leaf: str | None) -> tuple[dict, int]:
    facts = Inspection()
    task = context.task
    repository = observe_repository(facts, context)
    task_info = {"task_id": task.name, "flow": None, "phases": {}}
    rows, selected, events = [], None, None
    if repository["top_level"] is None:
        mark_task_unreadable(facts, leaf)
    else:
        task_info = facts.observe("task-state", "task:state.md",
                                  lambda: file_reader(task / "state.md", task, lambda text: task_document(text, task)),
                                  task_info)
        rows = observe_plan(facts, task, leaf)
        selected = observe_leaf(facts, task, leaf) if leaf is not None else None
        facts.obstacles.update(branch_obstacles(context.git, selected, repository))
        events = observe_journal(facts, task, leaf, context)
    sufficient = all(read["status"] == "ok" for read in facts.reads)
    document = {"schema_version": 1, "kind": "controller_inspection", "reads": facts.reads,
                "repository": repository, "task": task_info, "plan_rows": rows, "leaf": selected,
                "journal": events, "obstacles": sorted(facts.obstacles), "sufficient": sufficient}
    return document, 0 if sufficient else 1


DIGEST_PATTERN = r"sha256:[0-9a-f]{64}"
REVISION_PATTERN = r"[0-9a-f]{40}|[0-9a-f]{64}"
ATTEMPT_FIELDS = {
    "schema_version", "kind", "attempt_id", "leaf_id", "role", "attempt", "supersedes",
    "dispatched", "packet_digest", "task_contract_hash", "input_handoff_digest", "telemetry_ref",
}
DISPATCH_FIELDS = {
    "repository_id", "worktree_id", "branch", "head_revision", "state_sha256", "plan_sha256",
    "description_sha256", "untracked",
}
MESSAGE_FIELDS = {
    "schema_version", "kind", "event_id", "attempt_id", "leaf_id", "role", "attempt", "checkpoint",
    "task_id", "repository_id", "worktree_id", "branch", "head_revision", "base_commit", "block",
    "test_mode", "verdict", "test_paths", "changed_paths", "stage_paths", "expected_parent",
    "frozen_tests", "source_digests", "description_sha256", "report_sha256", "report_forms",
    "acceptance_criteria", "findings", "blockers", "decisions_needed", "evidence", "empty_reasons",
    "next_gate", "proposed_delta", "manual_deltas", "packet_digest", "task_contract_hash",
    "context_receipt", "input_handoff_digest", "telemetry_ref", "payload_digest",
}
PROPOSAL_FIELDS = {
    "schema_version", "kind", "event_id", "payload_digest", "proposal_seq", "derived",
    "operations", "files", "requests", "manual_deltas", "patch_sha256", "apply_root", "proposal_id",
}
DELTA_FIELDS = {
    "plan-status": {"row", "from", "to"},
    "block-field": {"block", "field", "from", "to"},
    "block-notes-append": {"block", "text"},
    "section-append": {"section", "lines"},
    "request": {"action"},
}
PLAN_STATUSES = {"not-started", "pending", "in-progress", "done", "reviewed", "blocked"}
BLOCK_STATUSES = {
    "rollup": {"not-started", "in-progress", "done", "blocked"},
    "integration-validation": {"not-started", "in-progress", "complete", "failed"},
}


def reason(code: str, detail: object, index: int | None = None) -> dict:
    return {"code": code, "detail": safe_detail(detail), "index": index}


class CheckpointRejected(Exception):
    """A checked boundary cannot produce a message or attempt."""

    def __init__(self, reasons: list[dict]) -> None:
        self.reasons = reasons
        super().__init__(", ".join(item["code"] for item in reasons))


def refuse(code: str, detail: object) -> None:
    raise CheckpointRejected([reason(code, detail)])


def single_line(value: object, *, empty: bool = False) -> bool:
    return (isinstance(value, str) and (empty or bool(value))
            and not any(character in value for character in "\r\n\x00")
            and not any(0xD800 <= ord(character) <= 0xDFFF for character in value))


def matches(value: object, pattern: str, *, nullable: bool = False) -> bool:
    return (nullable and value is None) or (isinstance(value, str) and re.fullmatch(pattern, value) is not None)


def relative_path(value: object, *, reference: bool = False) -> str | None:
    if not single_line(value):
        return None
    if reference:
        if not value.startswith("work:"):
            return None
        value = value[5:]
    if (not value or value.startswith("/") or "\\" in value
            or any(part in ("", ".", "..") for part in value.split("/"))):
        return None
    return value


def path_records(value: object, *, reference: bool, nullable: bool) -> bool:
    if not isinstance(value, list):
        return False
    paths = []
    for item in value:
        if (not isinstance(item, dict) or set(item) != {"path", "sha256"}
                or relative_path(item["path"], reference=reference) is None
                or not matches(item["sha256"], DIGEST_PATTERN, nullable=nullable)):
            return False
        paths.append(item["path"])
    return paths == sorted(set(paths))


def required_bytes(path: Path, root: Path, *, failure: str = "journal-record-invalid") -> bytes:
    try:
        return read_bytes(path, root=root)
    except ReadError as error:
        if error.code == "too-large":
            raise ControllerError("input-too-large", 2, path.name) from error
        if error.code == "missing":
            raise ControllerError("file-missing", 2, path.name) from error
        refuse(failure, path.name)


def checkpoint_journal(task: Path) -> Journal:
    """Observe all journal sizes before interpreting any identity or report."""
    try:
        return read_journal(task, parse_records=False)
    except ReadError as error:
        if error.code == "too-large":
            raise ControllerError("input-too-large", 2, "checkpoint journal") from error
        refuse("journal-record-invalid", "checkpoint journal")


def journal_object(data: bytes, name: str, *, kind: str, fields: set[str] | None = None,
                   self_digest: str | None = None) -> dict:
    try:
        record = parse_json(data, name)
    except ReadError:
        refuse("journal-record-invalid", name)
    if (type(record.get("schema_version")) is not int or record["schema_version"] != 1
            or record.get("kind") != kind or (fields is not None and set(record) != fields)):
        refuse("journal-record-invalid", name)
    if self_digest:
        payload = {key: value for key, value in record.items() if key != self_digest}
        if record.get(self_digest) != digest(canonical(payload, newline=False)):
            refuse("journal-record-invalid", name)
    return record


def attempts_in(journal: Journal) -> dict[str, dict]:
    records = {}
    for name, data in journal.files.items():
        if not name.startswith("attempts/"):
            continue
        record = journal_object(data, name, kind="checkpoint_attempt", fields=ATTEMPT_FIELDS)
        identifier = record["attempt_id"]
        number, leaf, role = record["attempt"], record["leaf_id"], record["role"]
        valid = (type(number) is int and number >= 1 and matches(leaf, LEAF_PATTERN)
                 and role in ROLES and isinstance(identifier, str)
                 and identifier == f"{leaf}.{role}.{number}" and name == "attempts/" + identifier + ".json")
        if not valid:
            refuse("journal-record-invalid", name)
        if record["supersedes"] != (f"{leaf}.{role}.{number - 1}" if number > 1 else None):
            refuse("journal-record-invalid", name)
        dispatched = record["dispatched"]
        if (not isinstance(dispatched, dict) or set(dispatched) != DISPATCH_FIELDS
                or any(not matches(dispatched[key], DIGEST_PATTERN) for key in
                       ("repository_id", "worktree_id", "state_sha256", "plan_sha256", "description_sha256"))
                or not matches(dispatched["head_revision"], REVISION_PATTERN)
                or not (dispatched["branch"] is None or single_line(dispatched["branch"]))
                or not path_records(dispatched["untracked"], reference=False, nullable=False)
                or any(not matches(record[key], DIGEST_PATTERN, nullable=True)
                       for key in ("packet_digest", "task_contract_hash"))
                or not matches(record["input_handoff_digest"], r"[0-9a-f]{64}", nullable=True)
                or not matches(record["telemetry_ref"], r"[A-Za-z0-9][A-Za-z0-9._:-]{0,127}", nullable=True)):
            refuse("journal-record-invalid", name)
        records[identifier] = record
    return records


def active_attempt(records: dict[str, dict], leaf: str, role: str) -> dict | None:
    return max((record for record in records.values() if record["leaf_id"] == leaf and record["role"] == role),
               key=lambda record: record["attempt"], default=None)


def boundary_repository(context: Context) -> dict:
    try:
        observed = context.git.repository()[0]
    except ReadError as error:
        raise ControllerError("unavailable", 3, "git-unavailable") from error
    if not contained(context.task, Path(observed["top_level"])):
        raise ControllerError("target-outside-repository", 2, "task directory")
    observed.update(context.git.head()[0])
    return observed


def bookkeeping_path(path: Path, context: Context) -> bool:
    return contained(path, context.task) or contained(path, context.work / ".ai")


def content_digest(path: Path, work: Path, *, check_cr: bool = False) -> tuple[str | None, bool]:
    """Hash ordinary source files without applying the journal/report size bound."""
    try:
        if not contained(path.parent.resolve(), work):
            return None, False
        info = path.lstat()
        if not stat.S_ISREG(info.st_mode) or not info.st_mode & 0o444:
            return None, False
        descriptor = os.open(path, os.O_RDONLY | os.O_NONBLOCK | getattr(os, "O_NOFOLLOW", 0))
        result, has_cr = hashlib.sha256(), False
        with os.fdopen(descriptor, "rb") as stream:
            if not stat.S_ISREG(os.fstat(stream.fileno()).st_mode):
                return None, False
            while chunk := stream.read(65536):
                result.update(chunk)
                has_cr |= check_cr and b"\r" in chunk
        return "sha256:" + result.hexdigest(), not has_cr
    except FileNotFoundError:
        return None, True
    except (OSError, RuntimeError):
        return None, False


def untracked_digest(path: Path, work: Path) -> tuple[str | None, bool]:
    """Observe a scratch symlink's stored target, never the referenced file."""
    try:
        if not contained(path.parent.resolve(), work):
            return None, False
        if stat.S_ISLNK(path.lstat().st_mode):
            return digest(os.readlink(os.fsencode(path))), True
    except FileNotFoundError:
        return None, True
    except (OSError, RuntimeError):
        return None, False
    return content_digest(path, work)


def untracked_paths(raw: bytes, context: Context, repository: dict) -> list[str]:
    paths = []
    for item in raw.split(b"\x00"):
        if not item.startswith(b"?? "):
            continue
        try:
            path = Path(repository["top_level"]) / item[3:].decode("utf-8")
        except UnicodeError:
            refuse("unsupported-content", "untracked path encoding")
        if contained(path, context.work) and not bookkeeping_path(path, context):
            paths.append(path.relative_to(context.work).as_posix())
    return sorted(set(paths))


def source_block(data: bytes, leaf: str) -> tuple[dict | None, list[dict]]:
    try:
        blocks = parse_blocks(decode(data, "task:state.md"))
        block = blocks.get(leaf)
        if block is None or block.invalid or block.composite:
            raise ReadError("parse-error", "leaf block")
        selected = leaf_document(block, blocks)
        return selected, []
    except ReadError:
        return None, [reason("block-invalid", leaf)]


def exact_fields(value: object, fields: set[str]) -> bool:
    return isinstance(value, dict) and set(value) == fields


def manifest_absolute(value: object) -> bool:
    return (isinstance(value, str) and "\x00" not in value and os.path.isabs(value)
            and os.path.abspath(value) == value)


def manifest_relative(value: object) -> bool:
    return (isinstance(value, str) and bool(value) and "\x00" not in value
            and not Path(value).is_absolute() and ".." not in Path(value).parts
            and Path(value).as_posix() == value and value != ".")


def packet_roots(records: object) -> dict[str, dict] | None:
    if not isinstance(records, list):
        return None
    roots = {}
    for record in records:
        if (not exact_fields(record, {"name", "path", "real_path", "present"})
                or not isinstance(record["name"], str) or not manifest_absolute(record["path"])
                or type(record["present"]) is not bool):
            return None
        if (not manifest_absolute(record["real_path"]) if record["present"] else record["real_path"] is not None):
            return None
        if record["name"] in roots:
            return None
        roots[record["name"]] = record
    required = {"local", "umbrella", "task", "work"}
    if list(roots) != sorted(roots) or not required <= roots.keys():
        return None
    extras = set(roots) - required
    if extras != {"allowed-" + str(number) for number in range(1, len(extras) + 1)}:
        return None
    if not all(roots[name]["present"] for name in ("local", "task", "work")):
        return None
    if roots["umbrella"]["path"] != os.path.abspath(Path(roots["local"]["path"]) / "../../.ai"):
        return None
    allowed = [roots["allowed-" + str(number)] for number in range(1, len(extras) + 1)]
    if not all(root["present"] for root in allowed):
        return None
    if allowed != sorted(allowed, key=lambda root: (root["real_path"], root["path"])):
        return None
    return roots


def packet_role_metadata(manifest: dict) -> bool:
    task, git = manifest["task"], manifest["git"]
    if (manifest["role"] not in ROLES
            or not exact_fields(task, {"leaf", "description"})
            or not matches(task["leaf"], r"[A-Za-z0-9][A-Za-z0-9._-]*")
            or not isinstance(task["description"], str) or not task["description"].startswith("task:")
            or not manifest_relative(task["description"][5:])
            or manifest["design_basis"] not in ("current", "changed", "unrecorded", "malformed")
            or not matches(manifest["predecessor"], DIGEST_PATTERN, nullable=True)
            or not exact_fields(git, {"head", "branch", "base_commit", "changed_paths"})
            or not matches(git["head"], REVISION_PATTERN)
            or not (git["branch"] is None or single_line(git["branch"]))
            or not matches(git["base_commit"], REVISION_PATTERN, nullable=True)):
        return False
    if manifest["role"] == "implementer":
        return git["changed_paths"] is None
    if git["base_commit"] is None or not isinstance(git["changed_paths"], list):
        return False
    paths = []
    for change in git["changed_paths"]:
        if (not exact_fields(change, {"status", "path"})
                or not matches(change["status"], r"[ADMTUXB][0-9]*")
                or not manifest_relative(change["path"])):
            return False
        paths.append(change["path"])
    return len(paths) == len(set(paths))


def packet_sources(records: object, roots: dict[str, dict], task: dict) -> bool:
    if not isinstance(records, list):
        return False
    stable_paths = ("principles/architecture.md", "principles/coding.md", "principles/domain.md",
                    "memory/architecture.md", "adr/index.md", "context/runbook.md")
    layers = [root for name, root in roots.items() if name in ("local", "umbrella") and root["present"]]
    expected = {("stable", root["name"] + ":" + relative): os.path.abspath(Path(root["path"]) / relative)
                for root in layers for relative in stable_paths}
    task_path = Path(roots["task"]["path"])
    expected.update({("contract", task["description"]): os.path.abspath(task_path / task["description"][5:]),
                     ("contract", "task:state.md"): str(task_path / "state.md"),
                     ("view", "task:state.md"): str(task_path / "state.md"),
                     ("view", "task:plan.md"): str(task_path / "plan.md")})
    expected.update({("view", root["name"] + ":memory/state.md"): str(Path(root["path"]) / "memory/state.md")
                     for root in layers})
    optional_counts = {"spec": 0, "parent": 0}
    identities = []
    for record in records:
        if (not exact_fields(record, {"label", "path", "part", "present", "sha256"})
                or not isinstance(record["label"], str) or not isinstance(record["part"], str)):
            return False
        key = record["part"], record["label"]
        identities.append(key)
        if key not in expected and record["part"] == "contract":
            label, path = record["label"], record["path"]
            if label.startswith("spec:"):
                if not manifest_absolute(path) or label != "spec:" + Path(path).name:
                    return False
                optional_counts["spec"] += 1
                expected[key] = path
            elif label.startswith("task:"):
                relative = label[5:]
                if not manifest_relative(relative) or len(Path(relative).parts) != 2 or Path(relative).name != "description.md":
                    return False
                optional_counts["parent"] += 1
                expected[key] = os.path.abspath(task_path / relative)
        if key not in expected or record["path"] != expected[key] or type(record["present"]) is not bool:
            return False
        if not (matches(record["sha256"], r"[0-9a-f]{64}") if record["present"] else record["sha256"] is None):
            return False
    return identities == sorted(expected) and all(count <= 1 for count in optional_counts.values())


def packet_manifest_valid(manifest: dict) -> bool:
    """Validate manifest schema only; do not inspect the packet body or its sources."""
    fields = {"schema_version", "kind", "derivation", "hash", "roots", "sources", "parts",
              "body_sha256", "role", "task", "git", "design_basis", "predecessor"}
    if (not exact_fields(manifest, fields) or type(manifest["schema_version"]) is not int
            or manifest["schema_version"] != 1 or manifest["kind"] != "role-packet"
            or manifest["derivation"] != "verbatim-sections@1" or manifest["hash"] != "sha256"
            or not matches(manifest["body_sha256"], r"[0-9a-f]{64}")
            or not packet_role_metadata(manifest)):
        return False
    parts = manifest["parts"]
    if not exact_fields(parts, {"stable", "contract", "view"}):
        return False
    for part in parts.values():
        if (not exact_fields(part, {"sha256", "bytes"}) or not matches(part["sha256"], r"[0-9a-f]{64}")
                or type(part["bytes"]) is not int or part["bytes"] <= 0):
            return False
    roots = packet_roots(manifest["roots"])
    return roots is not None and packet_sources(manifest["sources"], roots, manifest["task"])


def packet_fields(context: Context, selected: dict, role: str) -> tuple[str | None, str | None]:
    prefix = "context-packet: " + role + " "
    entries = [entry[len(prefix):] for entry in selected["notes"] if entry.startswith(prefix)]
    if not entries:
        return None, None
    match = re.fullmatch(r"(?:successor )?(sha256:[0-9a-f]{64})(?: — [a-z-]+(?:,[a-z-]+)*)?", entries[-1])
    if not match:
        return None, None
    identity = match[1]
    try:
        common = context.git.repository_path(context.git.output("rev-parse", "--path-format=absolute", "--git-common-dir"))
        path = checked_path(common / "orchestrail-context/packets" / (identity[7:] + ".md"), common)
        info = path.stat()
        if not stat.S_ISREG(info.st_mode) or not info.st_mode & 0o444:
            return None, None
        descriptor = os.open(path, os.O_RDONLY | os.O_NONBLOCK | getattr(os, "O_NOFOLLOW", 0))
        with os.fdopen(descriptor, "rb") as stream:
            if not stat.S_ISREG(os.fstat(stream.fileno()).st_mode):
                return None, None
            offset = stream.seek(0, os.SEEK_END)
            tail = b""
            while offset and tail.count(b"\n") < 4:
                length = min(offset, 4096)
                offset -= length
                stream.seek(offset)
                tail = stream.read(length) + tail
            if not tail.endswith(b"\n"):
                return None, None
            lines = tail[:-1].split(b"\n")
        if len(lines) < 3 or lines[-3] != b"<!-- manifest" or lines[-1] != b"-->":
            return None, None
        manifest = parse_json(lines[-2], "packet manifest")
        if canonical(manifest, newline=False) != lines[-2] or not packet_manifest_valid(manifest):
            return None, None
        return identity, "sha256:" + manifest["parts"]["contract"]["sha256"]
    except (OSError, RuntimeError, ReadError, AttributeError):
        return None, None


def boundary_description(context: Context, leaf: str) -> bytes:
    try:
        path = description_path(context.task, leaf)
    except ReadError as error:
        if error.code == "missing":
            raise ControllerError("file-missing", 2, "leaf description") from error
        refuse("block-invalid", "leaf description")
    return required_bytes(path, context.task)


def attempt_document(context: Context, options: dict) -> dict:
    repository = boundary_repository(context)
    state = required_bytes(context.task / "state.md", context.task, failure="block-invalid")
    plan = required_bytes(context.task / "plan.md", context.task, failure="block-invalid")
    selected, reasons = source_block(state, options["leaf"])
    if reasons:
        raise CheckpointRejected(reasons)
    description = boundary_description(context, options["leaf"])
    journal = checkpoint_journal(context.task)
    previous = active_attempt(attempts_in(journal), options["leaf"], options["role"])
    number = previous["attempt"] + 1 if previous else 1
    try:
        _, raw = context.git.status()
    except ReadError as error:
        if error.code == "too-large":
            raise ControllerError("unavailable", 3, "record-too-large") from error
        raise
    untracked = []
    for path in untracked_paths(raw, context, repository):
        value, supported = untracked_digest(context.work / path, context.work)
        if not supported or value is None:
            refuse("unsupported-content", path)
        untracked.append({"path": path, "sha256": value})
    packet, contract = packet_fields(context, selected, options["role"])
    document = {
        "schema_version": 1, "kind": "checkpoint_attempt",
        "attempt_id": f"{options['leaf']}.{options['role']}.{number}",
        "leaf_id": options["leaf"], "role": options["role"], "attempt": number,
        "supersedes": previous["attempt_id"] if previous else None,
        "dispatched": {key: repository[key] for key in ("repository_id", "worktree_id", "branch", "head_revision")},
        "packet_digest": packet, "task_contract_hash": contract,
        "input_handoff_digest": options.get("input-handoff-digest"), "telemetry_ref": options.get("telemetry-ref"),
    }
    document["dispatched"].update(state_sha256=digest(state), plan_sha256=digest(plan),
                                   description_sha256=digest(description), untracked=untracked)
    if len(canonical(document)) > INPUT_LIMIT:
        raise ControllerError("unavailable", 3, "record-too-large")
    return document


@dataclass
class ReportForm:
    name: str
    values: dict[str, str]
    items: dict[str, list[str]]


@dataclass
class ParsedReport:
    forms: list[ReportForm] = field(default_factory=list)
    deltas: list[dict] = field(default_factory=list)
    manual: list[dict] = field(default_factory=list)
    reasons: list[dict] = field(default_factory=list)


def report_text(data: bytes) -> str:
    reasons = []
    if any(line.startswith((b"ORCHESTRAIL_REPORT_V1 ", b"ORCHESTRAIL_DISPATCH_V1 ")) for line in data.split(b"\n")):
        reasons.append(reason("report-contains-marker", "report marker"))
    if b"\r" in data or not data.endswith(b"\n") or data.endswith(b"\n\n") or b"\x00" in data:
        reasons.append(reason("report-not-canonical", "report line endings"))
    try:
        text = data.decode("utf-8")
    except UnicodeError:
        text = ""
        reasons.append(reason("invalid-utf8", "report encoding"))
    if reasons:
        raise CheckpointRejected(reasons)
    return text


def delta_operation(data: bytes) -> dict:
    operation = parse_json(data, "delta")
    name = operation.get("op")
    if not isinstance(name, str) or name not in DELTA_FIELDS or set(operation) != DELTA_FIELDS[name] | {"op"}:
        raise ReadError("parse-error", "delta fields")
    for key, value in operation.items():
        if key == "lines":
            if not isinstance(value, list) or not value or not all(single_line(line, empty=True) for line in value):
                raise ReadError("parse-error", "delta lines")
        elif not single_line(value, empty=True):
            raise ReadError("parse-error", "delta string")
    if name == "plan-status" and (not matches(operation["row"], LEAF_PATTERN)
                                 or any(operation[key] not in PLAN_STATUSES for key in ("from", "to"))):
        raise ReadError("parse-error", "delta plan status")
    if name.startswith("block-") and not matches(operation["block"], LEAF_PATTERN):
        raise ReadError("parse-error", "delta block")
    if name == "block-field":
        selected = operation["field"]
        if selected not in (*BLOCK_STATUSES, "blocker"):
            raise ReadError("parse-error", "delta field")
        if selected == "blocker" and not operation["to"]:
            raise ReadError("parse-error", "delta blocker")
        if selected in BLOCK_STATUSES and any(operation[key] not in BLOCK_STATUSES[selected] for key in ("from", "to")):
            raise ReadError("parse-error", "delta status")
    if name == "request" and operation["action"] != "compress-state":
        raise ReadError("parse-error", "delta request")
    if name == "section-append" and not re.fullmatch(r"## (?:Improvement Proposals|Integration Issues) \(" + LEAF_PATTERN + r"\)", operation["section"]):
        raise ReadError("parse-error", "delta section")
    return operation


def collect_delta(report: ParsedReport, lines: list[str], block: int, closed: bool) -> None:
    body = "".join(lines)
    if not closed or any(line.strip() in ("...", "…") for line in lines) or "[truncated]" in body or "[omitted]" in body:
        report.reasons.append(reason("delta-truncated", "delta block " + str(block)))
        return
    first = next((line.lstrip() for line in lines if line.strip()), "")
    if not first.startswith("{"):
        report.manual.append({"block": block, "sha256": digest(body.encode()),
                              "reason": "delta-unstructured" if first else "delta-empty"})
        return
    for number, line in enumerate(lines, 1):
        if not line.strip():
            continue
        try:
            operation = delta_operation(line.encode("utf-8"))
        except ReadError:
            report.reasons.append(reason("delta-invalid", f"delta block {block} line {number}"))
            continue
        report.deltas.append(dict(operation, block_index=block, line=number))


def parse_report(text: str, schemas: dict[str, list[str]]) -> ParsedReport:
    report = ParsedReport()
    visible = []
    fence, info, content = None, "", []
    block = 0
    for line in lf_lines(text):
        marker = re.match(r"^ {0,3}(`{3,}|~{3,})([^\r\n]*)\n?$", line)
        if fence is not None:
            if marker and marker[1][0] == fence[0] and len(marker[1]) >= len(fence) and not marker[2].strip():
                if info == "delta":
                    collect_delta(report, content, block, True)
                    block += 1
                fence, info, content = None, "", []
            else:
                content.append(line)
            continue
        if marker and not (marker[1][0] == "`" and "`" in marker[2]):
            fence, info, content = marker[1], marker[2].strip(), []
            visible.append("\n")
        else:
            visible.append(line)
    if fence is not None and info == "delta":
        collect_delta(report, content, block, False)
    cursor = 0
    while cursor < len(visible):
        start = re.fullmatch(r"Boundary: ?([^\n]*)\n?", visible[cursor])
        if not start or start[1] not in schemas:
            cursor += 1
            continue
        name, position = start[1], cursor
        values, items = {}, {}
        for field_name in schemas[name]:
            match = re.fullmatch(re.escape(field_name) + r":(?: ([^\n]*))?\n?", visible[position]) if position < len(visible) else None
            if match is None:
                break
            values[field_name], items[field_name] = match[1] or "", []
            position += 1
            while position < len(visible):
                item = re.fullmatch(r" +- ([^\n]*)\n?", visible[position])
                if item is None:
                    break
                items[field_name].append(item[1])
                position += 1
        else:
            report.forms.append(ReportForm(name, values, items))
            cursor = position
            continue
        cursor += 1
    return report


def report_consistency(kind: str, role: str, selected: dict | None, report: ParsedReport,
                       has_test_source: bool) -> list[dict]:
    reasons, invalid_fields = [], []
    names = [form.name for form in report.forms]
    valid_forms = False
    if kind in ("red", "pinned"):
        valid_forms = names == ["RED"] and report.forms[0].values["Mode"] == ("ordinary" if kind == "red" else "characterize")
    elif kind == "green":
        valid_forms = names == ["GREEN"]
        if names == ["RED", "GREEN"] and selected:
            mode = "not applicable — pre-TDD task" if selected["atomic_tests"] is None else "n-a"
            valid_forms = selected["atomic_tests"] in (None, "n-a") and report.forms[0].values["Mode"] == mode
    elif kind == "review":
        valid_forms = (names in (["Check"], ["Check", "Completion"])
                       and report.forms[0].values["Verdict"] in ("DONE", "NEEDS WORK"))
    list_fields = ("Acceptance criteria", "Findings", "Blockers", "Decisions needed", "Evidence")
    for form in report.forms:
        for field_name in list_fields:
            if field_name not in form.values:
                continue
            value = form.values[field_name]
            if form.items[field_name]:
                valid = value == ""
            else:
                valid = (value == "none" or any(value.startswith(prefix) and bool(value[len(prefix):].strip())
                         for prefix in ("unknown — ", "not applicable — ")))
            if not valid:
                invalid_fields.append(form.name + " " + field_name)
    if not names:
        reasons.append(reason("report-form-missing", "report forms"))
    elif not valid_forms or invalid_fields:
        # Name fields and forms only: report values stay out of rejection records.
        details = []
        if not valid_forms:
            details.append(f"{kind} checkpoint does not accept these forms or their Mode or Verdict: found " + ", ".join(names))
        if invalid_fields:
            details.append("needs a `- ` item list or a report value: " + ", ".join(invalid_fields))
        reasons.append(reason("report-form-unexpected", "; ".join(details)))
    valid_state = selected is not None and role == ("validator" if kind == "review" else "implementer")
    if selected:
        tests = selected["atomic_tests"]
        if kind in ("red", "pinned"):
            valid_state &= tests == kind
        elif kind == "green":
            justified = (tests == "green" and has_test_source
                         or tests == "n-a" and any(note.startswith("tdd: none — ") for note in selected["notes"])
                         or tests is None and any(note.startswith("pre-TDD task, TDD step skipped") for note in selected["notes"]))
            valid_state &= selected["atomic_execution"] == "complete" and selected["blocker"] == "none" and justified
        else:
            verdict = next((form.values.get("Verdict") for form in report.forms if form.name == "Check"), None)
            # A missing Check form is already a forms error; independent block state still applies.
            expected = {"DONE": "complete", "NEEDS WORK": "failed"}.get(verdict)
            valid_state &= selected["atomic_validation"] == expected if expected else selected["atomic_validation"] in ("complete", "failed")
    if not valid_state and selected:
        code = "red-not-established" if kind == "red" and selected["atomic_tests"] == "failed" else "checkpoint-mismatch"
        expected_state = {"red": "atomic-tests red", "pinned": "atomic-tests pinned",
                          "green": "atomic-tests green with test evidence or a recorded exemption, atomic-execution complete, blocker none",
                          "review": "atomic-validation matching the Verdict"}[kind]
        recorded = ", ".join(f"{label} {selected[key] or 'absent'}" for label, key in (
            ("atomic-tests", "atomic_tests"), ("atomic-execution", "atomic_execution"), ("atomic-validation", "atomic_validation")))
        blocker = "none" if selected["blocker"] == "none" else "recorded"
        reasons.append(reason(code, f"{role} block has {recorded}, blocker {blocker}; expected {expected_state}"))
    return reasons


def latest_test_message(journal: Journal, leaf: str) -> dict | None:
    candidates = []
    for name, data in journal.files.items():
        if not re.fullmatch(r"receipts/" + re.escape(leaf) + r"\.implementer\.[1-9][0-9]*\.(?:red|pinned)\.json", name):
            continue
        receipt = journal_object(data, name, kind="checkpoint_receipt")
        event = name[len("receipts/"):-5]
        if receipt.get("event_id") != event or type(receipt.get("seq")) is not int or receipt["seq"] < 1:
            refuse("journal-record-invalid", name)
        candidates.append((receipt["seq"], event, receipt))
    if not candidates:
        return None
    if len({item[0] for item in candidates}) != len(candidates):
        refuse("journal-record-invalid", "test receipt sequence")
    _, event, receipt = max(candidates)
    name = "messages/" + event + ".json"
    if name not in journal.files:
        refuse("journal-record-invalid", name)
    message = journal_object(journal.files[name], name, kind="checkpoint_message", fields=MESSAGE_FIELDS, self_digest="payload_digest")
    if (message["event_id"] != event or message["leaf_id"] != leaf
            or message["role"] != "implementer" or message["checkpoint"] not in ("red", "pinned")
            or receipt.get("payload_digest") != message["payload_digest"]
            or message["test_mode"] not in ("ordinary", "characterize")
            or not path_records(message["test_paths"], reference=True, nullable=True)
            or not isinstance(message["block"], dict)
            or type(message["block"].get("amendment_notes")) is not int
            or message["block"]["amendment_notes"] < 0):
        refuse("journal-record-invalid", name)
    return message


def test_commit_paths(context: Context, selected: dict, repository: dict) -> list[str] | None:
    selected_commit = None
    for commit in selected["commits"]:
        if not matches(commit, REVISION_PATTERN):
            continue
        status, data = context.git.run("cat-file", "commit", commit, allow_failure=True)
        if status:
            continue
        _, separator, message = data.partition(b"\n\n")
        if separator and re.match(rb"^test(?:\([^)]*\))?!?: ", message):
            selected_commit = commit
    if selected_commit is None:
        return None
    raw = context.git.output("diff-tree", "--root", "-r", "-z", "--no-commit-id", "--name-status", selected_commit)
    parts = raw.split(b"\x00")
    if parts[-1] or (len(parts) - 1) % 2:
        refuse("journal-record-invalid", "test commit paths")
    paths = []
    for status, name in zip(parts[0:-1:2], parts[1:-1:2]):
        if not re.fullmatch(rb"[ADMT]", status):
            refuse("unsupported-content", "test commit change type")
        try:
            path = Path(repository["top_level"]) / name.decode("utf-8")
        except UnicodeError:
            refuse("unsupported-content", "test commit path encoding")
        if contained(path, context.work):
            relative = path.relative_to(context.work).as_posix()
            if relative_path(relative) is None:
                refuse("unsupported-content", "test commit path")
            paths.append(relative)
    return sorted(set(paths))


def selected_paths(context: Context, selected: dict, repository: dict, attempt: dict,
                   kind: str) -> tuple[list[dict], list[dict]]:
    if kind == "review":
        return [], []
    targets, unsupported = [], []
    for entry in selected["target_files"]:
        path = relative_path(entry, reference=True) if entry.startswith("work:") else relative_path(entry)
        if path is None:
            unsupported.append("target_files: " + entry)
            continue
        targets.append(path)
    dirty, raw = context.git.status()
    chosen = sorted(set(targets) & set(dirty))
    records = []
    for path in chosen:
        value, supported = content_digest(context.work / path, context.work, check_cr=True)
        records.append({"path": "work:" + path, "sha256": value})
        if not supported:
            unsupported.append(path)
    if chosen:
        attributes = context.git.run("check-attr", "--all", "-z", "--stdin", data=b"\x00".join(path.encode() for path in chosen) + b"\x00")[1]
        parts = attributes.split(b"\x00")
        if parts[-1] or (len(parts) - 1) % 3:
            raise ReadError("git-failed", "git check-attr")
        for path, attribute, value in zip(parts[0:-1:3], parts[1:-1:3], parts[2:-1:3]):
            # Explicit sentinel strings and unset states are indistinguishable here.
            # Only absence proves these conversion attributes cannot alter the blob.
            if attribute in (b"filter", b"ident", b"text", b"eol", b"working-tree-encoding"):
                unsupported.append(path.decode("utf-8", errors="replace"))
    reasons = [reason("unsupported-content", ", ".join(sorted(set(unsupported))))] if unsupported else []
    before = {item["path"]: item["sha256"] for item in attempt["dispatched"]["untracked"]}
    untracked = set(untracked_paths(raw, context, repository))
    unlisted = []
    for path in dirty:
        if path == ".." or path.startswith("../"):
            continue
        absolute = context.work / path
        if not contained(absolute, context.work) or bookkeeping_path(absolute, context) or path in targets:
            continue
        if path in untracked and path in before:
            value, supported = untracked_digest(absolute, context.work)
            if supported and value == before[path]:
                continue
        unlisted.append(path)
    if unlisted:
        reasons.append(reason("unlisted-changes", ", ".join(sorted(unlisted))))
    return records, reasons


def message_document(context: Context, attempt: dict, kind: str, repository: dict,
                     journal: Journal, state: bytes, plan: bytes, description: bytes,
                     report_data: bytes, report: ParsedReport) -> tuple[dict, list[dict]]:
    selected, reasons = source_block(state, attempt["leaf_id"])
    fallback = {"atomic_tests": None, "atomic_execution": None, "atomic_validation": None,
                "blocker": "", "notes": [], "commits": [], "base_commit": None, "branch": None, "target_files": []}
    block = selected or fallback
    prior = latest_test_message(journal, attempt["leaf_id"]) if kind == "green" else None
    commit_paths = test_commit_paths(context, block, repository) if kind == "green" and prior is None else None
    reasons.extend(report_consistency(kind, attempt["role"], selected, report, prior is not None or commit_paths is not None))
    dirty, path_reasons = selected_paths(context, block, repository, attempt, kind)
    reasons.extend(path_reasons)
    amendment_count = sum(note.startswith("tdd: test amended — ") for note in block["notes"])
    test_mode, frozen, tests = None, "not-applicable", []
    if kind in ("red", "pinned"):
        test_mode, tests = ("ordinary" if kind == "red" else "characterize"), dirty
        named = {item.removeprefix("work:").split(" ", 1)[0] for form in report.forms if form.name == "RED" for item in form.items.get("Tests", [])}
        missing = [item["path"][5:] for item in dirty if item["path"][5:] not in named]
        if missing:
            reasons.append(reason("test-paths-unreported", ", ".join(missing)))
    elif kind == "green":
        names = [item["path"][5:] for item in prior["test_paths"]] if prior else (commit_paths or [])
        for path in names:
            value, supported = content_digest(context.work / path, context.work)
            if not supported:
                reasons.append(reason("unsupported-content", path))
            tests.append({"path": "work:" + path, "sha256": value})
        if block["atomic_tests"] in (None, "n-a"):
            test_mode = "pre-tdd" if block["atomic_tests"] is None else "n-a"
        else:
            test_mode = prior["test_mode"] if prior else None
            if prior:
                frozen = "intact" if tests == prior["test_paths"] else ("amended" if amendment_count > prior["block"]["amendment_notes"] else "changed-unrecorded")
            else:
                frozen = "unknown"
    packet, contract = packet_fields(context, block, attempt["role"])
    receipts = [note for note in block["notes"] if note.startswith("context-receipt: " + attempt["role"] + " ")]
    values, empty = {}, {}
    for key, label in (("acceptance_criteria", "Acceptance criteria"), ("findings", "Findings"),
                       ("blockers", "Blockers"), ("decisions_needed", "Decisions needed"), ("evidence", "Evidence")):
        values[key] = [item for form in report.forms for item in form.items.get(label, [])]
        if not values[key]:
            empty[key] = report.forms[0].values.get(label, "none") if report.forms else "none"
    message = {
        "schema_version": 1, "kind": "checkpoint_message", "event_id": attempt["attempt_id"] + "." + kind,
        **{key: attempt[key] for key in ("attempt_id", "leaf_id", "role", "attempt")}, "checkpoint": kind,
        "task_id": context.task.name,
        **{key: repository[key] for key in ("repository_id", "worktree_id", "branch", "head_revision")},
        "base_commit": block["base_commit"],
        "block": {"atomic_tests": block["atomic_tests"], "atomic_execution": block["atomic_execution"],
                  "atomic_validation": block["atomic_validation"], "blocker": block["blocker"], "amendment_notes": amendment_count},
        "test_mode": test_mode, "verdict": next((form.values["Verdict"] for form in report.forms if form.name == "Check"), None) if kind == "review" else None,
        "test_paths": tests, "changed_paths": dirty if kind == "green" else [],
        "stage_paths": [item["path"][5:] for item in dirty],
        "expected_parent": (block["commits"][-1] if block["commits"] else attempt["dispatched"]["head_revision"]) if kind != "review" else None,
        "frozen_tests": frozen, "source_digests": {"task:state.md": digest(state), "task:plan.md": digest(plan)},
        "description_sha256": digest(description), "report_sha256": digest(report_data),
        "report_forms": [form.name for form in report.forms], **values, "empty_reasons": empty,
        "next_gate": report.forms[-1].values["Next"] if report.forms else "",
        "proposed_delta": report.deltas, "manual_deltas": report.manual,
        "packet_digest": packet, "task_contract_hash": contract, "context_receipt": receipts[-1] if receipts else None,
        "input_handoff_digest": attempt["input_handoff_digest"], "telemetry_ref": attempt["telemetry_ref"],
    }
    message["payload_digest"] = digest(canonical(message, newline=False))
    reasons.extend(report.reasons)
    return message, reasons


def compose_document(context: Context, options: dict, schemas: dict[str, list[str]], *,
                     repository: dict | None = None, journal: Journal | None = None) -> dict:
    repository = boundary_repository(context) if repository is None else repository
    journal = checkpoint_journal(context.task) if journal is None else journal
    identifier, kind = options["attempt-id"], options["checkpoint"]
    leaf = identifier.rsplit(".", 2)[0]
    event = identifier + "." + kind
    report_name = "reports/" + event + ".md"
    if report_name not in journal.files:
        raise ControllerError("file-missing", 2, report_name)
    state = required_bytes(context.task / "state.md", context.task, failure="block-invalid")
    plan = required_bytes(context.task / "plan.md", context.task, failure="block-invalid")
    description = boundary_description(context, leaf)
    records = attempts_in(journal)
    if identifier not in records:
        refuse("attempt-unknown", identifier)
    attempt = records[identifier]
    active = active_attempt(records, attempt["leaf_id"], attempt["role"])
    if active["attempt_id"] != identifier:
        refuse("attempt-superseded", identifier)
    report_data = journal.files[report_name]
    text = report_text(report_data)
    existing = journal.files.get("messages/" + event + ".json")
    selected, _ = source_block(state, attempt["leaf_id"])
    identity_changed = (any(repository[key] != attempt["dispatched"][key]
                            for key in ("repository_id", "worktree_id", "branch"))
                        or selected and selected["branch"] and selected["branch"] != repository["branch"])
    if existing is None and identity_changed:
        refuse("worktree-changed", "repository, worktree or branch identity")
    report = parse_report(text, schemas)
    try:
        message, reasons = message_document(context, attempt, kind, repository, journal,
                                           state, plan, description, report_data, report)
    except CheckpointRejected:
        if existing is not None:
            refuse("event-exists", event)
        raise
    saved = None
    if existing is not None and existing != canonical(message):
        if not saved_as_legacy(context.git, message, existing):
            refuse("event-exists", event)
        # Repeat the immutable record exactly instead of publishing a corrected copy.
        saved = parse_json(existing, "checkpoint message")
    if identity_changed:
        refuse("worktree-changed", "repository, worktree or branch identity")
    if reasons:
        # Multiple bad lines may share a boundary code; retain all details in one reason.
        merged = {}
        for item in reasons:
            key = item["code"], item["index"]
            if key in merged:
                merged[key]["detail"] += "; " + item["detail"]
            else:
                merged[key] = dict(item)
        raise CheckpointRejected(list(merged.values()))
    if len(canonical(message)) > INPUT_LIMIT:
        raise ControllerError("input-too-large", 2, "checkpoint message")
    # A published message is immutable, so refuse one that its own readers cannot use.
    unusable = [name for name, values in (("base_commit", [selected["base_commit"]]),
                                          ("commits", selected["commits"] if kind != "review" else []))
                if not all(matches(value, REVISION_PATTERN, nullable=name == "base_commit") for value in values)]
    if unusable:
        refuse("block-invalid", ", ".join(unusable) + " must record full commit revisions")
    if not message_valid(message, event):
        refuse("journal-record-invalid", "composed message " + event)
    return message if saved is None else saved


def legacy_parent(git: Git, message: dict) -> str | None:
    """Resolve the text that earlier releases saved for a `commits:` entry with a summary.

    They split the field at every comma and saved the last piece: the revision with its
    summary, or only the end of a summary that holds commas. Accept that end only when the
    subject of the recorded head reproduces it. Commit checks still verify the parent.
    """
    text = message["expected_parent"]
    if message["checkpoint"] == "review" or not single_line(text):
        return None
    match = re.fullmatch(r"([0-9a-f]{64}|[0-9a-f]{40}) (\S.*)", text)
    if match:
        return match[1]
    info = commit_info(git, message["head_revision"])
    if info is None:
        return None
    subject = info[1].split(b"\n", 1)[0].decode("utf-8", errors="replace")
    pieces = comma_values(subject)
    return message["head_revision"] if "," in subject and pieces and pieces[-1] == text else None


def saved_as_legacy(git: Git, message: dict, data: bytes) -> bool:
    """Tell whether saved bytes differ from this message only by a legacy parent text."""
    try:
        saved = parse_json(data, "checkpoint message")
        text = saved.get("expected_parent")
        value = {key: item for key, item in message.items() if key != "payload_digest"}
        value["expected_parent"] = text
        value["payload_digest"] = digest(canonical(value, newline=False))
        return (canonical(value) == data and not matches(text, REVISION_PATTERN, nullable=True)
                and legacy_parent(git, value) == message["expected_parent"])
    except ReadError:
        return False


def checkpoint_message(context: Context, journal: Journal, event: str) -> dict:
    """Validate a saved message before using any of its identity or delta fields."""
    name = "messages/" + event + ".json"
    if name not in journal.files:
        raise ControllerError("file-missing", 2, name)
    data = journal.files[name]
    message = journal_object(data, name, kind="checkpoint_message", fields=MESSAGE_FIELDS,
                             self_digest="payload_digest")
    intact = canonical(message) == data
    if intact and not matches(message["expected_parent"], REVISION_PATTERN, nullable=True):
        # The file and its digest stay as saved; only this reading uses the revision.
        message["expected_parent"] = legacy_parent(context.git, message)
        intact = message["expected_parent"] is not None
    if not intact or not message_valid(message, event):
        refuse("journal-record-invalid", name)
    return message


def message_valid(message: dict, event: str) -> bool:
    leaf, role, number, kind = event.rsplit(".", 3)
    valid = (message["event_id"] == event
             and message["attempt_id"] == event.rsplit(".", 1)[0]
             and message["leaf_id"] == leaf and message["role"] == role
             and type(message["attempt"]) is int and message["attempt"] == int(number)
             and message["checkpoint"] == kind and single_line(message["task_id"])
             and (message["branch"] is None or single_line(message["branch"]))
             and matches(message["head_revision"], REVISION_PATTERN)
             and matches(message["base_commit"], REVISION_PATTERN, nullable=True)
             and matches(message["expected_parent"], REVISION_PATTERN, nullable=True))
    for key in ("repository_id", "worktree_id", "description_sha256", "report_sha256"):
        valid &= matches(message[key], DIGEST_PATTERN)
    for key in ("packet_digest", "task_contract_hash"):
        valid &= matches(message[key], DIGEST_PATTERN, nullable=True)
    valid &= (message["input_handoff_digest"] is None or matches(message["input_handoff_digest"], r"[0-9a-f]{64}"))
    valid &= (message["telemetry_ref"] is None or matches(message["telemetry_ref"], r"[A-Za-z0-9][A-Za-z0-9._:-]{0,127}"))
    valid &= message["context_receipt"] is None or single_line(message["context_receipt"])
    valid &= (message["test_mode"] in ("ordinary", "characterize", "n-a", "pre-tdd", None)
              and (message["verdict"] in ("DONE", "NEEDS WORK") if kind == "review" else message["verdict"] is None)
              and message["frozen_tests"] in ("intact", "amended", "changed-unrecorded", "not-applicable", "unknown")
              and single_line(message["next_gate"], empty=True))
    for key in ("test_paths", "changed_paths"):
        valid &= path_records(message[key], reference=True, nullable=True)
    stages = message["stage_paths"]
    valid &= (isinstance(stages, list) and all(relative_path(item) is not None for item in stages)
              and stages == sorted(set(stages)))
    for key in ("report_forms", "acceptance_criteria", "findings", "blockers", "decisions_needed", "evidence"):
        valid &= isinstance(message[key], list) and all(single_line(item, empty=True) for item in message[key])
    empty = message["empty_reasons"]
    valid &= isinstance(empty, dict) and all(key in ("acceptance_criteria", "findings", "blockers", "decisions_needed", "evidence")
                                           and single_line(value, empty=True) for key, value in empty.items())
    sources = message["source_digests"]
    valid &= exact_fields(sources, {"task:state.md", "task:plan.md"}) and all(matches(value, DIGEST_PATTERN) for value in sources.values())
    block = message["block"]
    valid &= (exact_fields(block, {"atomic_tests", "atomic_execution", "atomic_validation", "blocker", "amendment_notes"})
              and all(block[key] is None or single_line(block[key], empty=True) for key in ("atomic_tests", "atomic_execution", "atomic_validation"))
              and single_line(block["blocker"], empty=True) and type(block["amendment_notes"]) is int and block["amendment_notes"] >= 0)
    manual = message["manual_deltas"]
    valid &= (isinstance(manual, list) and all(exact_fields(item, {"block", "sha256", "reason"})
              and type(item["block"]) is int and item["block"] >= 0 and matches(item["sha256"], DIGEST_PATTERN)
              and item["reason"] in ("delta-unstructured", "delta-empty") for item in manual))
    operations = message["proposed_delta"]
    valid &= isinstance(operations, list)
    if isinstance(operations, list):
        for operation in operations:
            if (not isinstance(operation, dict) or not isinstance(operation.get("op"), str)
                    or operation["op"] not in DELTA_FIELDS
                    or set(operation) != DELTA_FIELDS[operation["op"]] | {"op", "block_index", "line"}
                    or type(operation["block_index"]) is not int or operation["block_index"] < 0
                    or type(operation["line"]) is not int or operation["line"] < 1):
                valid = False
                continue
            raw = {key: value for key, value in operation.items() if key not in ("block_index", "line")}
            # Retain policy violations as operations so protected fields receive
            # their required indexed rejection, rather than a schema error.
            if raw["op"] == "block-field" and raw["field"] not in (*BLOCK_STATUSES, "blocker"):
                valid &= matches(raw["block"], LEAF_PATTERN) and all(single_line(value, empty=True) for value in raw.values())
            else:
                try:
                    delta_operation(canonical(raw))
                except ReadError:
                    valid = False
    if valid:
        records = message["test_paths"] if kind in ("red", "pinned") else message["changed_paths"]
        valid = message["stage_paths"] == [item["path"][5:] for item in records]
    return valid


def render_inputs(context: Context, event: str) -> tuple[dict, Journal, dict]:
    repository = boundary_repository(context)
    journal = checkpoint_journal(context.task)
    message = checkpoint_message(context, journal, event)
    attempts = attempts_in(journal)
    attempt = attempts.get(message["attempt_id"])
    if attempt is None:
        refuse("attempt-unknown", message["attempt_id"])
    if active_attempt(attempts, message["leaf_id"], message["role"])["attempt_id"] != message["attempt_id"]:
        refuse("attempt-superseded", message["attempt_id"])
    if message["role"] != ("validator" if message["checkpoint"] == "review" else "implementer"):
        refuse("checkpoint-mismatch", "checkpoint role")
    if (message["task_id"] != context.task.name
            or any(repository[key] != message[key] or repository[key] != attempt["dispatched"][key]
                   for key in ("repository_id", "worktree_id", "branch"))):
        refuse("worktree-changed", "repository, worktree or branch identity")
    return message, journal, repository


def render_target(context: Context, repository: dict, target: str) -> bytes:
    path = context.task / target.removeprefix("task:")
    root = Path(repository["top_level"])
    try:
        if not contained(path.resolve(), root):
            raise ControllerError("target-outside-repository", 2, target)
        if path.is_symlink():
            refuse("unsupported-content", target)
    except (OSError, RuntimeError):
        refuse("block-invalid", target)
    data = required_bytes(path, root, failure="block-invalid")
    try:
        decode(data, target)
    except ReadError as error:
        refuse("invalid-utf8" if error.code == "invalid-utf8" else "unsupported-content", target)
    if b"\r" in data:
        refuse("unsupported-line-endings", target)
    return data


def section_span(lines: list[str], heading: str) -> tuple[int, int] | None:
    """Return physical line bounds, recognizing only unfenced canonical headings."""
    found = []
    active = None
    fence = None
    for index, line in enumerate(lines):
        marker = re.match(r"^ {0,3}(```|~~~)", line)
        if marker:
            if fence is None:
                fence = marker[1]
            elif marker[1] == fence:
                fence = None
            continue
        if fence is not None:
            continue
        if re.match(r"^#{1,2} ", line):
            if active is not None:
                found.append((active, index))
                active = None
            if line.removesuffix("\n") == heading:
                active = index
    if active is not None:
        found.append((active, len(lines)))
    if len(found) > 1 or fence is not None:
        refuse("block-invalid", heading)
    return found[0] if found else None


def render_blocks(text: str) -> dict[str, Block]:
    try:
        blocks = parse_blocks(text)
    except ReadError:
        refuse("block-invalid", "task:state.md Subtask Progress")
    if any(block.invalid for block in blocks.values()):
        refuse("block-invalid", "task:state.md Subtask Progress")
    return blocks


def own_composite(blocks: dict[str, Block], leaf: str) -> str | None:
    parents = [block.leaf_id for block in blocks.values() if block.composite and leaf in comma_values(block.value("children"))]
    if len(parents) > 1:
        refuse("block-invalid", "composite children")
    return parents[0] if parents else None


def section_addition_safe(lines: list[str]) -> bool:
    fence = None
    for line in lines:
        marker = re.match(r"^ {0,3}(```|~~~)", line)
        if marker:
            if fence is None:
                fence = marker[1]
            elif marker[1] == fence:
                fence = None
        elif fence is None and re.match(r"^#{1,2} ", line):
            return False
    return fence is None


def operation_policy(message: dict, operation: dict, blocks: dict[str, Block], parent: str | None) -> str | None:
    """Apply the closed role policy before checking current-value idempotence."""
    name, leaf, kind = operation["op"], message["leaf_id"], message["checkpoint"]
    if name == "plan-status" and operation["row"] not in (leaf, parent):
        return "protected-field"
    if name in ("block-field", "block-notes-append") and operation["block"] != parent:
        return "protected-field"
    if name == "block-field" and operation["field"] not in (*BLOCK_STATUSES, "blocker"):
        return "protected-field"
    if name == "section-append":
        permitted = {f"## Improvement Proposals ({leaf})"}
        if parent:
            permitted.add(f"## Integration Issues ({parent})")
        if operation["section"] not in permitted or not section_addition_safe(operation["lines"]):
            return "protected-field"
    if kind in ("red", "pinned"):
        return "op-not-allowed"
    if kind == "green" and (name == "section-append" or name == "block-field" and operation["field"] == "integration-validation"):
        return "op-not-allowed"
    if name != "plan-status" or operation["from"] == operation["to"]:
        return None
    before, after = operation["from"], operation["to"]
    if operation["row"] == leaf:
        allowed = (before in ("not-started", "in-progress") and after == "done" if kind == "green" else
                   before == "done" and after == ("reviewed" if message["verdict"] == "DONE" else "blocked"))
    elif kind == "green":
        allowed = before in ("not-started", "in-progress", "done", "blocked") and after in ("in-progress", "done", "blocked")
    else:
        allowed = ((before in ("done", "in-progress") and after == "reviewed"
                    and blocks[parent].header.get("integration-validation") == "complete")
                   or before in ("reviewed", "done") and after == "in-progress")
    return None if allowed else "transition-not-allowed"


def value_classification(current: str | None, operation: dict) -> str:
    if current == operation["to"]:
        return "already-applied"
    return "apply" if current == operation["from"] else "conflict"


def apply_plan_status(text: str, operation: dict) -> tuple[str, str]:
    lines = lf_lines(text)
    span = section_span(lines, "## Subtasks")
    if span is None:
        return "target-missing", text
    try:
        parse_plan(text)
    except ReadError:
        return "block-invalid", text
    header, fence = None, None
    for index in range(span[0] + 1, span[1]):
        line = lines[index]
        marker = re.match(r"^ {0,3}(```|~~~)", line)
        if marker:
            fence = marker[1] if fence is None else None if marker[1] == fence else fence
            continue
        if fence is not None or not line.startswith("|"):
            continue
        cells = line.removesuffix("\n").split("|")
        # Match the inspection grammar while retaining optional outer delimiters
        # and every original cell's bytes for the targeted replacement.
        logical = line.strip().split("|")
        left, right = 0, len(logical)
        while left < right and logical[left] == "":
            left += 1
        while right > left and logical[right - 1] == "":
            right -= 1
        names = [cell.strip() for cell in cells[left:right]]
        if "ID" in names and "Status" in names:
            header = names
            continue
        if header is None or len(names) != len(header) or names[header.index("ID")] != operation["row"]:
            continue
        status = header.index("Status")
        column = left + status
        classification = value_classification(names[status], operation)
        if classification == "apply":
            old = cells[column]
            value = " " + operation["to"]
            cells[column] = value.ljust(len(old)) if len(value) <= len(old) else value + " "
            lines[index] = "|".join(cells) + ("\n" if line.endswith("\n") else "")
        return classification, "".join(lines)
    return "target-missing", text


@dataclass
class RenderGroup:
    name: str
    start: int
    end: int
    values: list[str]


def block_lines(text: str, block: Block) -> tuple[list[str], int, list[RenderGroup]]:
    lines = lf_lines(text)
    span = section_span(lines, "## Subtask Progress")
    if span is None:
        refuse("block-invalid", "task:state.md Subtask Progress")
    fence = None
    start = None
    for index in range(span[0] + 1, span[1]):
        line = lines[index]
        marker = re.match(r"^ {0,3}(```|~~~)", line)
        if marker:
            fence = marker[1] if fence is None else None if marker[1] == fence else fence
        elif fence is None:
            candidate = block_header(line)
            if candidate and candidate.leaf_id == block.leaf_id:
                start = index
                break
    if start is None:
        refuse("block-invalid", block.leaf_id)
    groups = []
    fence = None
    for index in range(start + 1, start + len(block.raw)):
        line = lines[index]
        marker = re.match(r"^ {0,3}(```|~~~)", line)
        if marker:
            fence = marker[1] if fence is None else None if marker[1] == fence else fence
            continue
        if fence is not None:
            continue
        if line == "\n":
            following = next((item for item in lines[index + 1:start + len(block.raw)] if item != "\n"), "")
            if re.match(r"^ {1,3}(```|~~~)", following):
                continue
        named = re.fullmatch(r"  ([a-z][a-z0-9_-]*):( .*)?\n?", line)
        if named:
            groups.append(RenderGroup(named[1], index, index + 1, [(named[2] or "").removeprefix(" ")]))
        elif groups:
            groups[-1].end = index + 1
            groups[-1].values.append(line.removesuffix("\n").lstrip(" "))
    return lines, start, groups


def apply_block_operation(text: str, operation: dict, block: Block) -> tuple[str, str]:
    lines, start, groups = block_lines(text, block)
    if operation["op"] == "block-notes-append":
        notes = [group for group in groups if group.name == "notes"]
        if any(operation["text"] in group.values for group in notes):
            return "already-applied", text
        previous = notes or [group for group in groups if group.name in ("children", "blocker")]
        index = previous[-1].end if previous else start + 1
        if index and not lines[index - 1].endswith("\n"):
            lines[index - 1] += "\n"
        lines.insert(index, "  notes: " + operation["text"] + "\n")
        return "apply", "".join(lines)
    name = operation["field"]
    group = next((group for group in groups if group.name == name), None)
    current = block.header.get(name) if name in BLOCK_STATUSES else "\n".join(group.values) if group else None
    if current is None:
        return "target-missing", text
    classification = value_classification(current, operation)
    if classification != "apply":
        return classification, text
    if name in BLOCK_STATUSES:
        header = lines[start]
        parts = header.removesuffix("\n").split("|")
        for index, part in enumerate(parts):
            match = re.fullmatch(r"( " + re.escape(name) + r": ?)(.*?)( *)", part)
            if match:
                parts[index] = match[1] + operation["to"] + match[3]
        lines[start] = "|".join(parts) + ("\n" if header.endswith("\n") else "")
    else:
        if group.end != group.start + 1:
            return "protected-field", text
        line = lines[group.start]
        lines[group.start] = "  " + name + ": " + operation["to"] + ("\n" if line.endswith("\n") else "")
    return "apply", "".join(lines)


def apply_section_append(text: str, operation: dict) -> tuple[str, str]:
    lines = lf_lines(text)
    span = section_span(lines, operation["section"])
    addition = [line + "\n" for line in operation["lines"]]
    if span is None:
        separator = "" if not text or text.endswith("\n\n") else "\n" if text.endswith("\n") else "\n\n"
        return "apply", text + separator + operation["section"] + "\n" + "".join(addition)
    start, end = span
    wanted = operation["lines"]
    section = [line.removesuffix("\n") for line in lines[start + 1:end]]
    if any(section[index:index + len(wanted)] == wanted for index in range(len(section) - len(wanted) + 1)):
        return "already-applied", text
    index = end - 1 if end < len(lines) and lines[end - 1] == "\n" else end
    if index and not lines[index - 1].endswith("\n"):
        lines[index - 1] += "\n"
    if index == end and end < len(lines):
        addition.append("\n")
    lines[index:index] = addition
    return "apply", "".join(lines)


def patch_path(path: str) -> str:
    """Quote unusual UTF-8 path bytes using Git's C-style patch syntax."""
    raw = path.encode("utf-8")
    if all(33 <= byte < 127 and byte not in (34, 92) for byte in raw):
        return path
    return '"' + "".join(chr(byte) if 32 <= byte < 127 and byte not in (34, 92)
                         else "\\" + chr(byte) if byte in (34, 92) else "\\%03o" % byte for byte in raw) + '"'


def target_patch(path: str, before: bytes, after: bytes) -> bytes:
    output = []
    for line in difflib.unified_diff(lf_lines(before.decode("utf-8")), lf_lines(after.decode("utf-8")),
                                     fromfile=patch_path("a/" + path), tofile=patch_path("b/" + path), n=3, lineterm="\n"):
        output.append(line if line.endswith("\n") else line + "\n\\ No newline at end of file\n")
    return "".join(output).encode("utf-8")


def checkpoint_proposal(data: bytes, name: str, message: dict) -> dict:
    """Validate the complete saved proposal shape before recovery or sequencing."""
    proposal = journal_object(data, name, kind="checkpoint_proposal", fields=PROPOSAL_FIELDS,
                              self_digest="proposal_id")
    valid = (canonical(proposal) == data and proposal["event_id"] == message["event_id"]
             and proposal["payload_digest"] == message["payload_digest"]
             and type(proposal["proposal_seq"]) is int and proposal["proposal_seq"] >= 1
             and type(proposal["derived"]) is bool
             and single_line(proposal["apply_root"]) and Path(proposal["apply_root"]).is_absolute())
    operations = proposal["operations"]
    valid &= isinstance(operations, list) and len(operations) == len(message["proposed_delta"])
    if isinstance(operations, list):
        for index, operation in enumerate(operations):
            valid &= (exact_fields(operation, {"index", "op", "classification", "reason"})
                      and type(operation["index"]) is int and operation["index"] == index
                      and index < len(message["proposed_delta"])
                      and operation["op"] == message["proposed_delta"][index]["op"]
                      and operation["classification"] in ("apply", "already-applied") and operation["reason"] is None)
    files = proposal["files"]
    valid &= isinstance(files, list)
    targets = []
    if isinstance(files, list):
        for item in files:
            shape = (exact_fields(item, {"target", "before_sha256", "after_sha256"})
                     and item["target"] in ("task:state.md", "task:plan.md")
                     and matches(item["before_sha256"], DIGEST_PATTERN) and matches(item["after_sha256"], DIGEST_PATTERN)
                     and item["before_sha256"] != item["after_sha256"])
            valid &= shape
            if shape:
                targets.append(item["target"])
        valid &= len(targets) == len(set(targets))
    valid &= (proposal["requests"] == [operation["action"] for operation in message["proposed_delta"] if operation["op"] == "request"]
              and proposal["manual_deltas"] == message["manual_deltas"]
              and matches(proposal["patch_sha256"], DIGEST_PATTERN, nullable=True)
              and (proposal["patch_sha256"] is None) == (files == []))
    if not valid:
        refuse("journal-record-invalid", name)
    return proposal


def proposal_sequence(journal: Journal, message: dict) -> int:
    count = 0
    pattern = r"proposals/" + re.escape(message["event_id"]) + r"\.([1-9][0-9]*)\.json"
    for name, data in journal.files.items():
        match = re.fullmatch(pattern, name)
        if match is None:
            continue
        proposal = checkpoint_proposal(data, name, message)
        if proposal["proposal_seq"] != int(match[1]):
            refuse("journal-record-invalid", name)
        count += 1
    return count + 1


def render_message(context: Context, message: dict, journal: Journal, repository: dict) -> tuple[dict, bytes]:
    """Render against freshly read target bytes; return a proposal and its exact patch.

    Recovery may reuse this after validating the message and observing the journal
    and repository with render_inputs. No proposal or target is ever written here.
    """
    before = {target: render_target(context, repository, target) for target in ("task:state.md", "task:plan.md")}
    current = {target: data.decode("utf-8") for target, data in before.items()}
    blocks = render_blocks(current["task:state.md"])
    leaf = blocks.get(message["leaf_id"])
    if leaf is None or leaf.composite:
        refuse("block-invalid", message["leaf_id"])
    if leaf.value("branch") and leaf.value("branch") != repository["branch"]:
        refuse("worktree-changed", "leaf branch")
    parent = own_composite(blocks, message["leaf_id"])
    operations, reasons, order, requests = [], [], [], []
    for index, operation in enumerate(message["proposed_delta"]):
        name = operation["op"]
        code = operation_policy(message, operation, blocks, parent)
        classification = "rejected" if code else "apply"
        if code is None:
            if name == "request":
                requests.append(operation["action"])
                classification = "already-applied"
            else:
                target = "task:plan.md" if name == "plan-status" else "task:state.md"
                if target not in order:
                    order.append(target)
                if name == "plan-status":
                    classification, rendered = apply_plan_status(current[target], operation)
                elif name.startswith("block-"):
                    classification, rendered = apply_block_operation(current[target], operation, blocks[parent])
                else:
                    classification, rendered = apply_section_append(current[target], operation)
                if classification in ("apply", "already-applied"):
                    current[target] = rendered
                    if target == "task:state.md":
                        blocks = render_blocks(rendered)
                else:
                    code = classification
                    classification = "conflict" if code == "conflict" else "rejected"
        operations.append({"index": index, "op": name, "classification": classification, "reason": code})
        if code:
            reasons.append(reason(code, "operation " + str(index) + " " + name, index))
    if reasons:
        raise CheckpointRejected(reasons)
    files, patches = [], []
    for target in order:
        after = current[target].encode("utf-8")
        if after == before[target]:
            continue
        files.append({"target": target, "before_sha256": digest(before[target]), "after_sha256": digest(after)})
        path = (context.task / target[5:]).relative_to(Path(repository["top_level"])).as_posix()
        patches.append(target_patch(path, before[target], after))
    patch = b"".join(patches)
    proposal = {"schema_version": 1, "kind": "checkpoint_proposal", "event_id": message["event_id"],
                "payload_digest": message["payload_digest"], "proposal_seq": proposal_sequence(journal, message),
                "derived": any(digest(data) != message["source_digests"][target] for target, data in before.items()),
                "operations": operations, "files": files, "requests": requests, "manual_deltas": message["manual_deltas"],
                "patch_sha256": digest(patch) if patch else None, "apply_root": repository["top_level"]}
    proposal["proposal_id"] = digest(canonical(proposal, newline=False))
    if len(patch) > INPUT_LIMIT or len(canonical(proposal)) > INPUT_LIMIT:
        raise ControllerError("input-too-large", 2, "checkpoint proposal or patch")
    return proposal, patch


def render_document(context: Context, options: dict) -> tuple[dict, bytes]:
    message, journal, repository = render_inputs(context, options["event"])
    return render_message(context, message, journal, repository)


RECEIPT_FIELDS = {
    "schema_version", "kind", "event_id", "payload_digest", "seq", "proposal_ids", "files",
    "manual_deltas", "commit", "state_sha256", "plan_sha256", "output_handoff_digest",
}
BOUNDARY_FALLBACKS = {
    "report-form-missing", "attempt-unknown", "report-not-canonical", "unsupported-line-endings",
    "invalid-utf8", "unsupported-content", "unlisted-changes", "test-paths-unreported",
}


def commit_info(git: Git, revision: str) -> tuple[list[str], bytes] | None:
    if not matches(revision, REVISION_PATTERN):
        return None
    status, data = git.run("cat-file", "commit", revision, allow_failure=True)
    if status:
        return None
    header, separator, body = data.partition(b"\n\n")
    parents = [line[7:].decode("ascii") for line in header.split(b"\n")
               if re.fullmatch(rb"parent (?:[0-9a-f]{40}|[0-9a-f]{64})", line)]
    return (parents, body) if separator else None


def commit_paths(context: Context, message: dict, repository: dict) -> list[dict]:
    records = message["test_paths"] if message["checkpoint"] in ("red", "pinned") else message["changed_paths"]
    if [item["path"][5:] for item in records] != message["stage_paths"]:
        refuse("journal-record-invalid", "message stage paths")
    prefix = context.work.relative_to(Path(repository["top_level"])).as_posix()
    prefix = "" if prefix == "." else prefix + "/"
    return [{"path": prefix + item["path"][5:], "sha256": item["sha256"]} for item in records]


def verified_commit(context: Context, message: dict, repository: dict, revision: str) -> dict | None:
    """Bind one parent, the exact product paths and their committed blob bytes."""
    info = commit_info(context.git, revision)
    if info is None or info[0] != [message["expected_parent"]]:
        return None
    paths = commit_paths(context, message, repository)
    expected = {item["path"]: item["sha256"] for item in paths}
    raw = context.git.output("diff-tree", "-r", "-z", "--no-commit-id", "--name-status",
                             "--no-renames", "--no-relative", message["expected_parent"], revision)
    parts = raw.split(b"\x00")
    if parts[-1] or (len(parts) - 1) % 2:
        return None
    seen, bookkeeping = set(), []
    for status, encoded in zip(parts[0:-1:2], parts[1:-1:2]):
        try:
            path = encoded.decode("utf-8")
        except UnicodeError:
            return None
        if relative_path(path) is None or path in seen or status not in (b"A", b"D", b"M", b"T"):
            return None
        seen.add(path)
        if path not in expected:
            if not bookkeeping_path(Path(repository["top_level"]) / path, context):
                return None
            bookkeeping.append(path)
            continue
        if status == b"D":
            if expected[path] is not None:
                return None
        else:
            code, actual_digest = context.git.run("cat-file", "blob", revision + ":" + path,
                                                   allow_failure=True, hash_stdout=True)
            if code or expected[path] != actual_digest.decode("ascii"):
                return None
    if not set(expected) <= seen:
        return None
    return {"sha": revision, "parent": message["expected_parent"], "paths": paths,
            "bookkeeping_paths": sorted(bookkeeping)}


def event_proposals(journal: Journal, message: dict) -> list[dict]:
    event = message["event_id"]
    pattern = r"proposals/" + re.escape(event) + r"\.([1-9][0-9]*)\.(json|patch)"
    proposals, patches = {}, {}
    for name, data in journal.files.items():
        match = re.fullmatch(pattern, name)
        if match is None:
            continue
        sequence = int(match[1])
        if match[2] == "patch":
            patches[sequence] = data
            continue
        proposal = checkpoint_proposal(data, name, message)
        if proposal["proposal_seq"] != sequence:
            refuse("journal-record-invalid", name)
        proposals[sequence] = proposal
    if sorted(proposals) != list(range(1, len(proposals) + 1)) or not patches.keys() <= proposals.keys():
        refuse("journal-record-invalid", "proposal sequence for " + event)
    for sequence, patch in patches.items():
        if proposals[sequence]["patch_sha256"] != digest(patch):
            refuse("journal-record-invalid", "proposal patch for " + event)
    return [proposals[key] for key in sorted(proposals)]


def checkpoint_receipt(context: Context, journal: Journal, message: dict, repository: dict,
                       proposals: list[dict]) -> dict | None:
    name = "receipts/" + message["event_id"] + ".json"
    if name not in journal.files:
        return None
    data = journal.files[name]
    receipt = journal_object(data, name, kind="checkpoint_receipt", fields=RECEIPT_FIELDS)
    valid = (canonical(receipt) == data and receipt["event_id"] == message["event_id"]
             and receipt["payload_digest"] == message["payload_digest"]
             and type(receipt["seq"]) is int and receipt["seq"] >= 1 and bool(proposals)
             and receipt["proposal_ids"] == [item["proposal_id"] for item in proposals]
             and receipt["files"] == (proposals[-1]["files"] if proposals else [])
             and receipt["manual_deltas"] == [dict(item, applied="asserted") for item in message["manual_deltas"]]
             and all(matches(receipt[key], DIGEST_PATTERN) for key in ("state_sha256", "plan_sha256"))
             and matches(receipt["output_handoff_digest"], r"[0-9a-f]{64}", nullable=True))
    commit = receipt["commit"]
    if message["checkpoint"] == "review":
        valid &= commit is None
    else:
        shape = (exact_fields(commit, {"sha", "parent", "paths", "bookkeeping_paths"})
                 and matches(commit["sha"], REVISION_PATTERN)
                 and commit["sha"] != commit["parent"]
                 and commit["parent"] == message["expected_parent"]
                 and commit["paths"] == commit_paths(context, message, repository)
                 and isinstance(commit["bookkeeping_paths"], list))
        valid &= shape
        if shape:
            names = commit["bookkeeping_paths"]
            valid &= (all(relative_path(path) is not None
                          and bookkeeping_path(Path(repository["top_level"]) / path, context)
                          and path not in {item["path"] for item in commit["paths"]} for path in names)
                      and names == sorted(set(names)))
    if not valid:
        refuse("journal-record-invalid", name)
    return receipt


def receipt_document(context: Context, options: dict) -> dict:
    message, journal, repository = render_inputs(context, options["event"])
    proposals = event_proposals(journal, message)
    if not proposals:
        refuse("proposal-missing", message["event_id"])
    revision = options.get("commit")
    commit = None
    if message["checkpoint"] == "review":
        if revision is not None:
            refuse("commit-mismatch", "review takes no commit")
    else:
        if revision is None:
            refuse("commit-missing", message["event_id"])
        if revision != repository["head_revision"]:
            refuse("commit-mismatch", "commit is not HEAD")
        commit = verified_commit(context, message, repository, revision)
        if commit is None:
            refuse("commit-mismatch", "commit parent, paths or blob digests")
    if bool(options.get("manual-applied")) != bool(message["manual_deltas"]):
        refuse("manual-unconfirmed", "manual delta confirmation")
    current = {target: render_target(context, repository, target) for target in ("task:state.md", "task:plan.md")}
    latest = proposals[-1]
    states = []
    for item in latest["files"]:
        observed = digest(current[item["target"]])
        states.append("after" if observed == item["after_sha256"] else "before" if observed == item["before_sha256"] else "diverged")
    if "diverged" in states:
        refuse("diverged", "proposal target digest")
    if "before" in states:
        refuse("partial" if "after" in states else "not-applied", "proposal target digest")
    fresh, _ = render_message(context, message, journal, repository)
    if any(item["op"] != "request" and item["classification"] == "apply" for item in fresh["operations"]):
        refuse("not-applied", "event operations")
    existing = checkpoint_receipt(context, journal, message, repository, proposals)
    if existing is not None:
        return existing
    sequences = []
    for name in journal.files:
        if not name.startswith("receipts/"):
            continue
        event = record_event(name)
        if event is None:
            refuse("journal-record-invalid", name)
        prior_message = checkpoint_message(context, journal, event)
        prior = checkpoint_receipt(context, journal, prior_message, repository,
                                   event_proposals(journal, prior_message))
        sequences.append(prior["seq"])
    if sorted(sequences) != list(range(1, len(sequences) + 1)):
        refuse("journal-record-invalid", "receipt sequence")
    count = len(sequences)
    return {"schema_version": 1, "kind": "checkpoint_receipt", "event_id": message["event_id"],
            "payload_digest": message["payload_digest"], "seq": count + 1,
            "proposal_ids": [item["proposal_id"] for item in proposals], "files": latest["files"],
            "manual_deltas": [dict(item, applied="asserted") for item in message["manual_deltas"]],
            "commit": commit, "state_sha256": digest(current["task:state.md"]),
            "plan_sha256": digest(current["task:plan.md"]),
            "output_handoff_digest": options.get("output-handoff-digest")}


@dataclass
class RecoveryJournal:
    journal: Journal = field(default_factory=Journal)
    issues: dict[str, str] = field(default_factory=dict)
    attempts: dict[str, dict] = field(default_factory=dict)
    event_names: dict[str, list[str]] = field(default_factory=dict)


def record_event(name: str) -> str | None:
    directory, _, filename = name.partition("/")
    suffix = {"reports": r"(?:\.conflict-[0-9a-f]{12})?\.md", "messages": r"\.json",
              "proposals": r"\.[1-9][0-9]*\.(?:json|patch)", "receipts": r"\.json"}.get(directory)
    match = re.fullmatch("(" + EVENT_PATTERN + ")" + suffix, filename) if suffix else None
    return match[1] if match else None


def recovery_journal(task: Path, journal: Journal | None = None) -> RecoveryJournal:
    """Retain independently readable neighboring events when one record is unusable."""
    recovery = RecoveryJournal(journal=journal or Journal())
    if journal is None:
        root = checked_path(task / "checkpoints", task)
        if root.exists():
            for directory in JOURNAL_DIRS:
                parent = checked_path(root / directory, task)
                if not parent.exists():
                    continue
                try:
                    paths = sorted(parent.iterdir())
                except OSError as error:
                    raise ReadError("unreadable", parent) from error
                for path in paths:
                    if path.name.endswith(".tmp"):
                        continue
                    name = directory + "/" + path.name
                    try:
                        recovery.journal.files[name] = read_bytes(path, root=task)
                    except ReadError as error:
                        recovery.issues[name] = "input-too-large" if error.code == "too-large" else "journal-record-invalid"
    for name in sorted(recovery.journal.files.keys() | recovery.issues.keys()):
        if name.startswith("attempts/"):
            identifier = name[len("attempts/"):-5]
            if not name.endswith(".json") or not matches(identifier, ATTEMPT_PATTERN):
                refuse("journal-record-invalid", name)
            if name not in recovery.issues:
                try:
                    recovery.attempts.update(attempts_in(Journal(files={name: recovery.journal.files[name]})))
                except CheckpointRejected:
                    recovery.issues[name] = "journal-record-invalid"
        else:
            event = record_event(name)
            if event is None:
                refuse("journal-record-invalid", name)
            recovery.event_names.setdefault(event, []).append(name)
    return recovery


def recovered_event(context: Context, recovery: RecoveryJournal, repository: dict, event: str) -> dict:
    result = {"message": None, "proposals": [], "receipt": None, "errors": []}
    names = recovery.event_names.get(event, [])
    attempt_name = "attempts/" + event.rsplit(".", 1)[0] + ".json"
    result["errors"] = sorted({recovery.issues[name] for name in names + [attempt_name] if name in recovery.issues})
    if result["errors"]:
        return result
    journal = recovery.journal
    try:
        if "messages/" + event + ".json" in journal.files:
            message = checkpoint_message(context, journal, event)
            result["message"] = message
            attempt = recovery.attempts.get(message["attempt_id"])
            if attempt is None or message["role"] != ("validator" if message["checkpoint"] == "review" else "implementer"):
                refuse("journal-record-invalid", "message attempt or role")
            report = journal.files.get("reports/" + event + ".md")
            if report is None or digest(report) != message["report_sha256"]:
                refuse("journal-record-invalid", "report digest for " + event)
            result["proposals"] = event_proposals(journal, message)
            result["receipt"] = checkpoint_receipt(context, journal, message, repository, result["proposals"])
        elif any(name.startswith(("proposals/", "receipts/")) for name in names):
            refuse("journal-record-invalid", "message missing for " + event)
    except CheckpointRejected as error:
        result["errors"] = sorted({item["code"] for item in error.reasons})
    except ControllerError as error:
        result["errors"] = [error.code]
    return result


def recovery_sources(context: Context) -> tuple[dict[str, dict], dict[str, dict]]:
    try:
        blocks = read_task_blocks(context.task)
        leaves = {key: leaf_document(block, blocks) for key, block in blocks.items() if not block.composite}
    except ReadError:
        leaves = {}
    try:
        rows = {row["id"]: row for row in parse_plan(decode(read_bytes(context.task / "plan.md", root=context.task), "task:plan.md"))}
    except ReadError:
        rows = {}
    return leaves, rows


def branch_tip(context: Context, selected: dict) -> str | None:
    branch = selected.get("branch")
    if not branch or not single_line(branch):
        return None
    status, raw = context.git.run("rev-parse", "--verify", "refs/heads/" + branch, allow_failure=True)
    value = raw.decode("ascii", errors="replace").strip()
    return value if not status and matches(value, REVISION_PATTERN) else None


def is_ancestor(git: Git, older: str, newer: str) -> bool:
    return git.run("merge-base", "--is-ancestor", older, newer, allow_failure=True)[0] == 0


def canonical_completion(context: Context, kind: str, selected: dict, row: dict) -> bool:
    commits = [commit_info(context.git, revision) for revision in selected.get("commits", [])]
    tests = [bool(re.match(rb"^test(?:\([^)]*\))?!?: ", item[1])) for item in commits if item is not None]
    if kind in ("red", "pinned", "test-boundary"):
        return any(tests)
    if kind == "green":
        return (selected.get("atomic_execution") == "complete" and row.get("status") in ("done", "reviewed")
                and False in tests)
    return selected.get("atomic_validation") in ("complete", "failed") and row.get("status") in ("reviewed", "blocked")


def recovery_result(attempt: str, event: str | None, expected: str, state: str, action: str,
                    reasons: list[str] = (), commit: str | None = None) -> dict:
    return {"attempt_id": attempt, "event_id": event, "expected": expected, "state": state,
            "next_action": action, "details": {"reasons": sorted(set(reasons)), "commit": commit}}


def boundary_failure(error: Exception) -> tuple[list[str], bool]:
    if isinstance(error, CheckpointRejected):
        codes = sorted({item["code"] for item in error.reasons})
    elif isinstance(error, ControllerError):
        codes = [error.code]
    else:
        codes = ["block-invalid"]
    return codes, bool(codes) and set(codes) <= BOUNDARY_FALLBACKS


def recover_one(context: Context, recovery: RecoveryJournal, repository: dict, schemas: dict,
                attempt: dict, event: str | None, kind: str, facts: dict, selected: dict,
                row: dict, active: bool) -> dict:
    identifier = attempt["attempt_id"]
    expected = kind if event else "test-boundary" if kind in ("red", "pinned") else kind

    def result(state: str, action: str, reasons: list[str] = (), commit: str | None = None) -> dict:
        return recovery_result(identifier, event, expected, state, action, reasons, commit)

    if facts.get("errors"):
        return result("invalid", "stop", facts["errors"])
    receipt = facts.get("receipt")
    tip = None
    if receipt is not None:
        if row.get("status") != "reviewed":
            tip = branch_tip(context, selected)
            commit = receipt["commit"]
            if tip is None or (commit is not None and not is_ancestor(context.git, commit["sha"], tip)):
                return result("receipt-contradicted", "stop", ["commit-mismatch"], commit["sha"] if commit else None)
            if commit is not None and verified_commit(context, facts["message"], repository, commit["sha"]) != commit:
                return result("invalid", "stop", ["journal-record-invalid"])
        return result("receipted", "none")
    if not active:
        return result("superseded", "none")
    complete = canonical_completion(context, kind, selected, row)
    if event and any(name.startswith("reports/" + event + ".conflict-") for name in recovery.event_names[event]):
        return result("conflicted", "stop", ["conflict"])
    message, fresh = facts.get("message"), None
    observed = dict(repository, branch=selected.get("branch") or attempt["dispatched"]["branch"])
    if message is not None:
        try:
            if (message["task_id"] != context.task.name or any(message[key] != attempt["dispatched"][key]
                    or message[key] != observed[key] for key in ("repository_id", "worktree_id", "branch"))):
                refuse("worktree-changed", "repository, worktree or branch identity")
            fresh, _ = render_message(context, message, recovery.journal, observed)
        except (CheckpointRejected, ControllerError, ReadError) as error:
            codes, fallback = boundary_failure(error)
            return result("manual-route" if fallback else "conflicted", "none" if fallback and complete else "manual" if fallback else "stop", codes)
    elif complete:
        return result("manual-route", "none")
    elif event and "reports/" + event + ".md" in recovery.journal.files:
        try:
            observed["head_revision"] = branch_tip(context, selected) or attempt["dispatched"]["head_revision"]
            clean = Journal(files={name: data for name, data in recovery.journal.files.items()
                                   if name not in recovery.issues})
            compose_document(context, {"attempt-id": identifier, "checkpoint": kind}, schemas,
                             repository=observed, journal=clean)
        except (CheckpointRejected, ControllerError, ReadError) as error:
            codes, fallback = boundary_failure(error)
            if fallback:
                return result("manual-route", "manual", codes)
            # No operation has been proposed yet. A failed source read or a
            # composition stop does not turn the saved report into a conflict.
            # Keep its compose action; inspection can retain this independent fact.
    if message is not None:
        requirement = kind == "review"
        if not requirement:
            tip = branch_tip(context, selected)
            commits = selected.get("commits", [])
            if tip and tip not in commits and verified_commit(context, message, repository, tip) is not None:
                return result("commit-found", "record-commit", commit=tip)
            for revision in commits:
                if (tip and revision != attempt["dispatched"]["head_revision"] and matches(revision, REVISION_PATTERN)
                        and is_ancestor(context.git, attempt["dispatched"]["head_revision"], revision)
                        and is_ancestor(context.git, revision, tip)
                        and verified_commit(context, message, repository, revision) is not None):
                    requirement = True
                    break
        if not requirement:
            return result("received", "commit", ["commit-missing"])
        if not facts["proposals"]:
            return result("committed", "manual-then-render" if message["manual_deltas"] else "render-and-apply")
        effects = [item["classification"] for item in fresh["operations"] if item["op"] != "request"]
        if "apply" not in effects:
            return result("applied-unreceipted", "receipt")
        if "already-applied" in effects:
            return result("partially-applied", "render-and-apply")
        return result("proposed", "render-and-apply")
    return result("reported", "compose") if event else result("dispatched", "await-or-recreate")


def recovery_document(context: Context, schemas: dict, journal: Journal | None = None) -> tuple[dict, RecoveryJournal, dict]:
    repository = context.git.repository()[0]
    if not contained(context.task, Path(repository["top_level"])):
        raise ControllerError("target-outside-repository", 2, "task directory")
    recovery = recovery_journal(context.task, journal)
    observed = {event: recovered_event(context, recovery, repository, event) for event in recovery.event_names}
    sequences = {}
    for event, facts in observed.items():
        if facts["receipt"] is not None:
            sequences.setdefault(facts["receipt"]["seq"], []).append(event)
    for events in sequences.values():
        if len(events) > 1:
            for event in events:
                observed[event]["errors"] = ["journal-record-invalid"]
    leaves, rows = recovery_sources(context)
    events = []
    for identifier, attempt in sorted(recovery.attempts.items()):
        leaf, role = attempt["leaf_id"], attempt["role"]
        selected, row = leaves.get(leaf, {}), rows.get(leaf, {})
        active = active_attempt(recovery.attempts, leaf, role)["attempt_id"] == identifier
        recorded = {event.rsplit(".", 1)[1] for event in observed if event.rsplit(".", 1)[0] == identifier}
        earlier = any(facts["receipt"] is not None and not facts["errors"]
                      and event.startswith(leaf + ".implementer.") and event.endswith((".red", ".pinned"))
                      and int(event.rsplit(".", 2)[1]) < attempt["attempt"] for event, facts in observed.items())
        if role == "validator":
            due = ["review"]
        elif earlier or selected.get("atomic_tests") in (None, "n-a"):
            due = ["green"]
        else:
            due = ["pinned" if selected.get("atomic_tests") == "pinned" or "pinned" in recorded else "red", "green"]
        missing = False
        for kind in sorted(set(due) | recorded, key=CHECKPOINT_KINDS.index):
            event = identifier + "." + kind
            if event not in observed:
                if kind not in due or not active or missing:
                    continue
                missing = True
                event = None
            facts = observed.get(event, {})
            events.append(recover_one(context, recovery, repository, schemas, attempt, event, kind,
                                      facts, selected, row, active))
    for event in sorted(observed):
        identifier, kind = event.rsplit(".", 1)
        if identifier not in recovery.attempts:
            events.append(recovery_result(identifier, event, kind, "invalid", "stop", ["journal-record-invalid"]))
    for name in recovery.issues:
        if name.startswith("attempts/"):
            identifier = name[len("attempts/"):-5]
            if not any(item["attempt_id"] == identifier for item in events):
                events.append(recovery_result(identifier, None, "review" if ".validator." in identifier else "test-boundary",
                                              "invalid", "stop", [recovery.issues[name]]))
    order = {"test-boundary": 0, "red": 0, "pinned": 0, "green": 1, "review": 2}
    events.sort(key=lambda item: (item["attempt_id"], order[item["expected"]]))
    document = {"schema_version": 1, "kind": "checkpoint_reconciliation",
                "journal": "present" if (context.task / "checkpoints").exists() else "absent", "events": events}
    return document, recovery, observed


def summary_document(context: Context, schemas: dict) -> dict:
    reconciliation, recovery, observed = recovery_document(context, schemas)
    if any(item["state"] == "invalid" for item in reconciliation["events"]):
        refuse("journal-record-invalid", "summary journal")
    totals = {name: 0 for name in ("attempts", "reports", "messages", "proposals", "derived_proposals",
                                  "receipts", "operations_applied", "operations_already_applied", "manual_deltas", "conflict_reports")}
    leaves = {}
    for attempt in recovery.attempts.values():
        leaf = leaves.setdefault(attempt["leaf_id"], {"attempts": {role: 0 for role in ROLES}, "events": {}})
        leaf["attempts"][attempt["role"]] += 1
        totals["attempts"] += 1
    for name in recovery.journal.files:
        if name.startswith("reports/"):
            totals["conflict_reports" if ".conflict-" in name else "reports"] += 1
    for facts in observed.values():
        message = facts["message"]
        if message is not None:
            totals["messages"] += 1
            totals["manual_deltas"] += len(message["manual_deltas"])
        totals["receipts"] += int(facts["receipt"] is not None)
        for proposal in facts["proposals"]:
            totals["proposals"] += 1
            totals["derived_proposals"] += int(proposal["derived"])
            for operation in proposal["operations"]:
                if operation["op"] != "request":
                    totals["operations_applied" if operation["classification"] == "apply" else "operations_already_applied"] += 1
    for event in reconciliation["events"]:
        if event["event_id"] is not None:
            leaf = event["attempt_id"].rsplit(".", 2)[0]
            leaves[leaf]["events"][event["event_id"]] = event["state"]
    return {"schema_version": 1, "kind": "checkpoint_summary", "task_id": context.task.name,
            "leaves": leaves, "totals": totals}


def parse_arguments(values: list[str]) -> tuple[str, dict[str, str | bool]]:
    required = {
        "version": (), "inspect": ("work", "task"), "attempt": ("work", "task", "leaf", "role"),
        "compose": ("work", "task", "attempt-id", "checkpoint"),
        "render": ("work", "task", "event", "emit"), "receipt": ("work", "task", "event"),
        "reconcile": ("work", "task"), "summary": ("work", "task"),
    }
    optional = {"inspect": ("leaf",), "attempt": ("input-handoff-digest", "telemetry-ref"),
                "receipt": ("commit", "manual-applied", "output-handoff-digest")}
    if not values:
        raise ControllerError("invalid-arguments", 2, "subcommand required")
    command = values[0]
    if command not in required:
        raise ControllerError("unknown-command", 2, "unrecognized subcommand")
    options = {}
    allowed = set(required[command]) | set(optional.get(command, ()))
    cursor = 1
    while cursor < len(values):
        name, separator, value = values[cursor].partition("=")
        name = name[2:] if name.startswith("--") else ""
        if name not in allowed or name in options:
            raise ControllerError("invalid-arguments", 2, "unknown or repeated option")
        cursor += 1
        if name == "manual-applied":
            if separator:
                raise ControllerError("invalid-arguments", 2, "flag takes no value")
            options[name] = True
            continue
        if not separator:
            if cursor == len(values) or values[cursor].startswith("--"):
                raise ControllerError("invalid-arguments", 2, "option value required")
            value = values[cursor]
            cursor += 1
        if not value or "\x00" in value:
            raise ControllerError("invalid-arguments", 2, "nonempty option value required")
        try:
            value.encode("utf-8")
        except UnicodeError as error:
            raise ControllerError("invalid-arguments", 2, "option value must be UTF-8") from error
        options[name] = value
    if not set(required[command]) <= options.keys():
        raise ControllerError("invalid-arguments", 2, "required option missing")
    patterns = {"leaf": LEAF_PATTERN, "attempt-id": ATTEMPT_PATTERN, "event": EVENT_PATTERN,
                "input-handoff-digest": r"[0-9a-f]{64}", "output-handoff-digest": r"[0-9a-f]{64}",
                "telemetry-ref": r"[A-Za-z0-9][A-Za-z0-9._:-]{0,127}",
                "commit": r"[0-9a-f]{40}|[0-9a-f]{64}"}
    for name, pattern in patterns.items():
        if name in options and re.fullmatch(pattern, options[name]) is None:
            raise ControllerError("invalid-arguments", 2, "invalid " + name)
    for name, choices in (("role", ROLES), ("checkpoint", CHECKPOINT_KINDS), ("emit", ("json", "patch"))):
        if name in options and options[name] not in choices:
            raise ControllerError("invalid-arguments", 2, "invalid " + name)
    return command, options


def resolve_directory(value: str, label: str) -> Path:
    try:
        path = Path(value).resolve(strict=True)
        if not path.is_dir():
            raise OSError("not a directory")
        return path
    except (OSError, RuntimeError) as error:
        raise ControllerError("file-missing", 2, label + " directory") from error


def rejection(command: str, event: str | None, reasons: list[dict]) -> dict:
    ordered = sorted(reasons, key=lambda item: (-1 if item["index"] is None else item["index"], item["code"]))
    return {"schema_version": 1, "kind": "controller_rejection", "command": command,
            "event_id": event, "reasons": ordered}


def main(values: list[str] | None = None) -> int:
    try:
        command, options = parse_arguments(sys.argv[1:] if values is None else values)
        executable, forms = require_environment()
        if command == "version":
            document, status = version_document(), 0
        else:
            work = resolve_directory(options["work"], "work")
            task = resolve_directory(options["task"], "task")
            git = Git(work, executable)
            if command == "inspect":
                document, status = inspect_document(Context(work, task, git), options.get("leaf"))
            elif command == "attempt":
                document, status = attempt_document(Context(work, task, git), options), 0
            elif command == "compose":
                document, status = compose_document(Context(work, task, git), options, forms), 0
            elif command == "render":
                document, patch = render_document(Context(work, task, git), options)
                if options["emit"] == "patch":
                    sys.stdout.buffer.write(patch)
                    return 0
                status = 0
            elif command == "receipt":
                document, status = receipt_document(Context(work, task, git), options), 0
            elif command == "reconcile":
                document = recovery_document(Context(work, task, git), forms)[0]
                status = 0
            elif command == "summary":
                document, status = summary_document(Context(work, task, git), forms), 0
        sys.stdout.buffer.write(canonical(document))
        if status == 1:
            for read in document["reads"]:
                if read["error_code"]:
                    sys.stderr.write(read["error_code"] + ": " + safe_detail(read["source"]) + "\n")
        return status
    except CheckpointRejected as error:
        event = options.get("attempt-id", "") + "." + options["checkpoint"] if command == "compose" else options.get("event")
        document = rejection(command, event, error.reasons)
        sys.stdout.buffer.write(canonical(document))
        for item in document["reasons"]:
            sys.stderr.write(item["code"] + ": " + item["detail"] + "\n")
        return 1
    except ReadError as error:
        code, status, detail = ("input-too-large", 2, "input bound") if error.code == "too-large" else ("unavailable", 3, "git-unavailable")
        sys.stderr.write(code + ": " + detail + "\n")
        return status
    except ControllerError as error:
        sys.stderr.write(error.code + ": " + safe_detail(error.detail) + "\n")
        return error.status


if __name__ == "__main__":
    raise SystemExit(main())
