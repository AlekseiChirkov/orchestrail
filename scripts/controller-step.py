#!/usr/bin/env python3
"""Observe deterministic checkpoint facts without changing the repository.

Usage: python3 -I scripts/controller-step.py version|inspect [options].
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
                    data: bytes | None = None) -> tuple[int, bytes]:
    """Bound pipe output and process lifetime; never create a temporary output file."""
    try:
        process = subprocess.Popen(argv, cwd=cwd, env=environment, stdin=subprocess.PIPE,
                                   stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                   start_new_session=True)
    except OSError as error:
        raise ReadError("git-failed", cwd) from error
    output = bytearray()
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
                    total += len(chunk)
                    if total > GIT_LIMIT:
                        raise ReadError("too-large", "git output")
                    if stream is process.stdout:
                        output.extend(chunk)
            status = process.wait(timeout=max(0.01, deadline - time.monotonic()))
            completed = True
        return status, bytes(output)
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
            config: tuple[str, ...] = (), allow_failure: bool = False) -> tuple[int, bytes]:
        allowed = {"rev-parse", "status", "merge-base", "cat-file", "diff-tree", "ls-files", "check-attr"}
        if not args or args[0] not in allowed:
            raise ReadError("git-failed", self.work)
        options = ("core.fsmonitor=false", "core.untrackedCache=false", "core.hooksPath=" + os.devnull,
                   "core.pager=cat", "gc.auto=0", "maintenance.auto=false", "submodule.recurse=false")
        argv = [self.executable, "--no-pager", "--literal-pathspecs"]
        for option in options + config:
            argv.extend(("-c", option))
        status, output = capture_process(argv + list(args), self.work, self.environment, data)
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
        branch = self.output("rev-parse", "--abbrev-ref", "HEAD")
        try:
            revision, name = head.decode("ascii").strip(), branch.decode("utf-8").strip()
        except UnicodeError as error:
            raise ReadError("git-failed", self.work) from error
        return {"branch": None if name == "HEAD" else name, "head_revision": revision}, head + branch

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


def section_lines(text: str, heading: str) -> list[str]:
    """Select one exact section outside fences, preserving its original line bytes."""
    result = []
    found = 0
    active = False
    fence = None
    for line in text.splitlines(keepends=True):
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


def leaf_document(block: Block, blocks: dict[str, Block]) -> dict:
    result = {"id": block.leaf_id,
              "atomic_tests": block.header.get("atomic-tests"),
              "atomic_execution": block.header.get("atomic-execution"),
              "atomic_validation": block.header.get("atomic-validation")}
    for name in ("last_action", "blocker", "repo", "branch", "base_branch", "base_commit", "pr"):
        result[name] = block.value(name)
    for name in ("target_files", "commits"):
        result[name] = comma_values(block.value(name))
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


def read_journal(task: Path) -> Journal:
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
                    decode(data, path)
                elif directory != "proposals" or path.suffix != ".patch":
                    raise ReadError("parse-error", path)
    except OSError as error:
        raise ReadError("unreadable", root) from error
    return journal


def journal_document(journal: Journal, leaf: str | None) -> dict | None:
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
    # Event projection is supplied by the reconciliation boundary. Until that
    # reader is available, never certify event facts from file presence alone.
    if any(re.match(r"(?:reports|messages|proposals|receipts)/" + re.escape(leaf) + r"\.", name)
           for name in journal.files):
        raise ReadError("parse-error", "journal event projection unavailable")
    return {"active_attempts": active, "events": {}}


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


def observe_journal(facts: Inspection, task: Path, leaf: str | None) -> dict | None:
    def read_events() -> tuple[dict | None, bytes | None]:
        journal = read_journal(task)
        inventory = canonical({name: digest(data) for name, data in journal.files.items()})
        return journal_document(journal, leaf), inventory if (task / "checkpoints").exists() else None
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
        events = observe_journal(facts, task, leaf)
    sufficient = all(read["status"] == "ok" for read in facts.reads)
    document = {"schema_version": 1, "kind": "controller_inspection", "reads": facts.reads,
                "repository": repository, "task": task_info, "plan_rows": rows, "leaf": selected,
                "journal": events, "obstacles": sorted(facts.obstacles), "sufficient": sufficient}
    return document, 0 if sufficient else 1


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
        executable, _ = require_environment()
        if command == "version":
            document, status = version_document(), 0
        else:
            work = resolve_directory(options["work"], "work")
            task = resolve_directory(options["task"], "task")
            git = Git(work, executable)
            if command == "inspect":
                document, status = inspect_document(Context(work, task, git), options.get("leaf"))
            else:
                try:
                    repository = git.repository()[0]
                except ReadError as error:
                    raise ControllerError("invalid-arguments", 2, "work repository unavailable") from error
                if not contained(task, Path(repository["top_level"])):
                    raise ControllerError("target-outside-repository", 2, "task directory")
                raise ControllerError("invalid-arguments", 2, "command not implemented in this build")
        sys.stdout.buffer.write(canonical(document))
        if status == 1:
            for read in document["reads"]:
                if read["error_code"]:
                    sys.stderr.write(read["error_code"] + ": " + safe_detail(read["source"]) + "\n")
        return status
    except ControllerError as error:
        sys.stderr.write(error.code + ": " + safe_detail(error.detail) + "\n")
        return error.status


if __name__ == "__main__":
    raise SystemExit(main())
