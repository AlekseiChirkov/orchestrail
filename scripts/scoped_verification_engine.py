"""Private Python 3.11+ engine for review preparation and check receipts.

The public scoped-verification.py entry point checks the runtime before loading
this module by path. Preparation never writes. Check execution stores immutable
receipts in the Git common directory and only reuses independently verified,
previously referenced evidence. Every operation prints one canonical JSON line;
check outcomes remain separate from helper input, storage and interruption errors.
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import platform
import re
import secrets
import shutil
import signal
import stat
import subprocess
import sys
from typing import TypeAlias


JSON: TypeAlias = None | bool | int | str | list["JSON"] | dict[str, "JSON"]
CHECKS = ("test", "lint", "typecheck")
LEAF_ID = re.compile(r"T-[0-9]{2,}[a-z]?(-fix-[a-z0-9]+(-[a-z0-9]+)*)?\Z")
DIGEST = re.compile(r"sha256:[0-9a-f]{64}\Z")
HEADING = re.compile(rb" {0,3}(#{1,6})(?:[ \t]+(.*)|[ \t]*)$")
FENCE = re.compile(rb" {0,3}(`{3,}|~{3,})(.*)$")
ITEM = re.compile(rb"(?:[-*+] |[0-9]+[.)] )")


class VerificationError(Exception):
    """Carry a public error code without leaking process output to stdout."""

    def __init__(self, code: str, detail: str, status: int = 2) -> None:
        super().__init__(detail)
        self.code = code
        self.detail = detail
        self.status = status


def canonical(value: JSON) -> bytes:
    return (json.dumps(value, ensure_ascii=False, sort_keys=True,
                       separators=(",", ":")) + "\n").encode("utf-8")


def sha256(data: bytes) -> str:
    return "sha256:" + hashlib.sha256(data).hexdigest()


def absolute(path: str | Path, base: Path) -> Path:
    """Normalize lexical components without dereferencing symbolic links."""
    return Path(os.path.abspath(base / path))


def within(path: Path, root: Path) -> bool:
    return path == root or root in path.parents


def resolve(path: Path) -> Path:
    try:
        # Non-strict resolution tolerates missing terminal paths, but must not
        # erase an impossible traversal such as a regular file followed by '..'.
        # Keep raw prefixes so the filesystem checks symlink navigation itself.
        cursor = Path(path.anchor) if path.anchor else Path.cwd()
        parts = path.parts[1:] if path.anchor else path.parts
        for part in parts:
            if part == ".." and not cursor.is_dir():
                raise VerificationError("path-invalid", f"Parent navigation requires a directory: {path}")
            cursor = cursor / part
        return path.resolve()
    except (OSError, RuntimeError, ValueError) as exc:
        raise VerificationError("path-invalid", f"Cannot resolve path: {path}") from exc


def checked_path(value: str | Path, base: Path, root: Path) -> tuple[Path, Path]:
    """Keep lexical labels only when they bind the originally supplied entry."""
    origin = base / value
    physical = resolve(origin)
    lexical = absolute(value, base)
    normalized_physical = resolve(lexical)
    if (not within(lexical, root) or not within(physical, root)
            or not within(normalized_physical, root)):
        raise VerificationError("path-invalid", f"Path escapes its allowed root: {value}")
    # Resolve parent navigation before collapsing it. Compare final entries too:
    # different final symlinks may share a target but have different link bytes.
    original_entry = resolve(origin.parent) / origin.name
    normalized_entry = resolve(lexical.parent) / lexical.name
    if physical != normalized_physical or original_entry != normalized_entry:
        raise VerificationError("path-invalid", f"Normalization changes the evidence path: {value}")
    return lexical, physical


def read_source(path: Path, *, optional: bool = False) -> bytes | None:
    """Read one regular UTF-8 source, preserving its exact original bytes."""
    try:
        mode = path.stat().st_mode
        if not stat.S_ISREG(mode):
            raise VerificationError("state-unreadable", f"Source is not a regular file: {path}")
        data = path.read_bytes()
        data.decode("utf-8")
        if b"\0" in data:
            raise ValueError("NUL in text")
        return data
    except FileNotFoundError as exc:
        if optional:
            return None
        raise VerificationError("state-unreadable", f"Source is missing: {path}") from exc
    except (OSError, UnicodeError, ValueError) as exc:
        raise VerificationError("state-unreadable", f"Cannot read UTF-8 source: {path}") from exc


@dataclass(frozen=True)
class Heading:
    line: int
    level: int
    title: str


@dataclass(frozen=True)
class Section:
    raw: bytes
    body: bytes


class Markdown:
    """Select unique ATX sections without normalizing source bytes."""

    def __init__(self, data: bytes) -> None:
        self.lines: list[bytes] = data.splitlines(keepends=True)
        self.headings: list[Heading] = []
        fence: bytes | None = None
        for index, line in enumerate(self.lines):
            stripped = line.rstrip(b"\r\n")
            marker = FENCE.fullmatch(stripped)
            if fence is not None:
                if (marker and marker[1][:1] == fence[:1]
                        and len(marker[1]) >= len(fence) and not marker[2].strip()):
                    fence = None
                continue
            if marker and not (marker[1].startswith(b"`") and b"`" in marker[2]):
                fence = marker[1]
                continue
            match = HEADING.fullmatch(stripped)
            if match:
                title = re.sub(rb"[ \t]+#+[ \t]*$", b"", match[2] or b"").strip()
                self.headings.append(Heading(index, len(match[1]), title.decode("utf-8")))

    def section(self, path: tuple[tuple[int, str], ...]) -> Section | None:
        start, end = 0, len(self.lines)
        chosen: Heading | None = None
        for level, title in path:
            matches = [item for item in self.headings
                       if start <= item.line < end and item.level == level and item.title == title]
            if len(matches) > 1:
                label = " → ".join("#" * depth + " " + text for depth, text in path)
                raise VerificationError("contract-ambiguous", f"Repeated required heading: {label}")
            if not matches:
                return None
            chosen = matches[0]
            end = next((item.line for item in self.headings
                        if chosen.line < item.line < end and item.level <= chosen.level), end)
            start = chosen.line + 1
        if chosen is None:
            return None
        return Section(b"".join(self.lines[chosen.line:end]), b"".join(self.lines[start:end]))

    def top_field(self, name: str) -> str | None:
        end = self.headings[0].line if self.headings else len(self.lines)
        return first_field(b"".join(self.lines[:end]), name)


def first_field(body: bytes, name: str) -> str | None:
    prefix = name.encode() + b":"
    for line in body.splitlines():
        if line.startswith(prefix):
            return line[len(prefix):].decode("utf-8").strip()
    return None


def normalized(lines: list[bytes]) -> bytes:
    values = [line.rstrip() for line in lines]
    while values and not values[-1]:
        values.pop()
    return b"\n".join(values)


def obligation_items(body: bytes) -> list[tuple[bytes, bool]]:
    """Normalize whole top-level items; continuation lines stay with their item."""
    items: list[tuple[bytes, bool]] = []
    current: list[bytes] = []
    fence: bytes | None = None
    for line in body.splitlines():
        marker = FENCE.fullmatch(line)
        fenced = fence is not None
        if fenced:
            if (marker and marker[1][:1] == fence[:1] and len(marker[1]) >= len(fence)
                    and not marker[2].strip()):
                fence = None
        elif marker and not (marker[1].startswith(b"`") and b"`" in marker[2]):
            fence = marker[1]
            fenced = True
        if not fenced and ITEM.match(line):
            if current:
                items.append((normalized(current), False))
            current = [line]
        elif current and (not line.strip() or line.startswith((b" ", b"\t"))):
            current.append(line)
        elif current:
            items.append((normalized(current), False))
            current = []
    if current:
        items.append((normalized(current), False))
    if not items and body.strip():
        items.append((normalized(body.splitlines()), True))
    return items


class Repository:
    """Read Git state with optional writes and external diff programs disabled."""

    def __init__(self, work: Path) -> None:
        self.work = resolve(work)
        # Preserve user configuration selection for native ignore semantics, but
        # discard repository/index overrides and command-line config injection.
        config_environment = {"GIT_CONFIG_GLOBAL", "GIT_CONFIG_SYSTEM", "GIT_CONFIG_NOSYSTEM"}
        self.env = {name: value for name, value in os.environ.items()
                    if not name.startswith("GIT_") or name in config_environment}
        self.env.update(GIT_OPTIONAL_LOCKS="0", GIT_TERMINAL_PROMPT="0")
        top = self.git("rev-parse", "--show-toplevel", required=False)
        if top is None:
            raise VerificationError("not-a-repository", f"Not a Git work tree: {work}", 4)
        self.root = resolve(Path(os.fsdecode(top.rstrip(b"\n"))))
        common = self.git("rev-parse", "--path-format=absolute", "--git-common-dir")
        self.common = resolve(Path(os.fsdecode(common.rstrip(b"\n"))))
        self.owners: dict[Path, Path | None] = {}

    def git(self, *args: str, cwd: Path | None = None,
            required: bool = True) -> bytes | None:
        command = ["git", "--no-optional-locks", "-c", "core.fsmonitor=false",
                   "-c", "status.renames=false", *args]
        try:
            result = subprocess.run(command, cwd=cwd or self.work, env=self.env,
                                    stdin=subprocess.DEVNULL, capture_output=True, timeout=30)
        except (OSError, subprocess.TimeoutExpired) as exc:
            if not required:
                return None
            raise VerificationError("not-a-repository", "Git read is unavailable", 4) from exc
        if result.returncode:
            if not required:
                return None
            raise VerificationError("state-unreadable", "Git could not read the requested repository state")
        return result.stdout

    def revision(self, name: str, *, required: bool) -> str | None:
        data = self.git("rev-parse", "--verify", "--end-of-options", name + "^{commit}", required=False)
        if data is None:
            if required:
                raise VerificationError("base-invalid", f"Base is not a commit: {name}")
            return None
        return data.decode("ascii").strip()

    def nearest_directory(self, path: Path) -> Path:
        candidate = path
        while not candidate.is_dir():
            if candidate == candidate.parent:
                raise VerificationError("path-invalid", f"No existing directory for path: {path}")
            candidate = candidate.parent
        return candidate

    def owner(self, path: Path) -> Path | None:
        directory = self.nearest_directory(path)
        if directory not in self.owners:
            top = self.git("rev-parse", "--show-toplevel", cwd=directory, required=False)
            self.owners[directory] = resolve(Path(os.fsdecode(top.rstrip(b"\n")))) if top else None
        return self.owners[directory]

    def path(self, value: str, *, base: Path | None = None,
             allow_directory: bool = False) -> tuple[str, Path]:
        origin = (base or self.work) / value
        lexical, physical = checked_path(value, base or self.work, self.root)
        physical_parent = physical if physical.is_dir() else physical.parent
        if (self.owner(origin.parent) != self.root or self.owner(lexical.parent) != self.root
                or self.owner(physical_parent) != self.root):
            raise VerificationError("path-invalid", f"Path belongs to another work tree: {value}")
        if not allow_directory and lexical.is_dir() and not lexical.is_symlink():
            raise VerificationError("path-invalid", f"Expected a file path: {value}")
        name = lexical.relative_to(self.root).as_posix()
        try:
            name.encode("utf-8")
        except UnicodeError as exc:
            raise VerificationError("path-invalid", "Path is not valid UTF-8") from exc
        return name, lexical

    def excluded_prefix(self, task: Path) -> str | None:
        top = self.git("rev-parse", "--show-toplevel", cwd=task, required=False)
        common = self.git("rev-parse", "--path-format=absolute", "--git-common-dir", cwd=task, required=False)
        if not top or not common or resolve(Path(os.fsdecode(common.rstrip(b"\n")))) != self.common:
            return None
        task_root = resolve(Path(os.fsdecode(top.rstrip(b"\n"))))
        return task.relative_to(task_root).as_posix()


def excluded(path: str, prefix: str | None) -> bool:
    return prefix is not None and (prefix == "." or path == prefix or path.startswith(prefix + "/"))


def file_digest(path: Path, *, absent_directory: bool = False) -> str | None:
    """Hash a symlink's target string, never the contents of its destination."""
    try:
        mode = path.lstat().st_mode
        if stat.S_ISLNK(mode):
            return sha256(os.fsencode(os.readlink(path)))
        if absent_directory and stat.S_ISDIR(mode):
            return None
        if not stat.S_ISREG(mode):
            raise VerificationError("path-invalid", f"Not a regular file or symlink: {path}")
        return sha256(path.read_bytes())
    except (FileNotFoundError, NotADirectoryError):
        return None
    except OSError as exc:
        raise VerificationError("path-invalid", f"Cannot read evidence path: {path}") from exc


def change_manifest(repo: Repository, task: Path, base: str | None,
                    listed: list[str]) -> dict[str, JSON]:
    """Merge changes and listed files, retaining top-level lexical names."""
    prefix = repo.excluded_prefix(task)
    paths: dict[str, str] = {}
    base_sha = repo.revision(base, required=True) if base is not None else None
    if base_sha:
        diff = repo.git("diff", "--no-ext-diff", "--no-textconv", "--no-renames",
                        "--name-status", "-z", base_sha, "--", cwd=repo.root)
        fields = diff.rstrip(b"\0").split(b"\0") if diff else []
        for index in range(0, len(fields), 2):
            status = fields[index].decode("ascii")
            name = os.fsdecode(fields[index + 1])
            if not excluded(name, prefix):
                if status not in {"A", "M", "D", "T"}:
                    raise VerificationError("state-unreadable", f"Unresolved Git change: {name}")
                paths[name] = status
        untracked = repo.git("ls-files", "--others", "--exclude-standard", "-z", cwd=repo.root)
        for raw in untracked.split(b"\0"):
            if raw:
                name = os.fsdecode(raw)
                if not excluded(name, prefix):
                    paths[name] = "A"
    for value in listed:
        # A formerly tracked file may now be a directory. Its deletion status
        # takes precedence; ordinary listed directories are still invalid below.
        name, _ = repo.path(value, allow_directory=True)
        repo.path(value, allow_directory=paths.get(name) == "D")
        if not excluded(name, prefix):
            paths.setdefault(name, "listed")
    entries: list[JSON] = []
    for name, status in sorted(paths.items()):
        name, path = repo.path(name, base=repo.root, allow_directory=status == "D")
        # An index deletion can leave ignored worktree bytes behind. Hash those
        # bytes, while a directory replacing the old file still means absence.
        entries.append({"status": status, "path": name,
                        "sha256": file_digest(path, absent_directory=status == "D")})
    status_data = repo.git("status", "--porcelain=v1", "-z", "--untracked-files=all", cwd=repo.root)
    clean = not any(not excluded(os.fsdecode(row[3:]), prefix)
                    for row in status_data.split(b"\0") if row)
    subject: dict[str, JSON] = {"base": base_sha, "head": repo.revision("HEAD", required=False),
                              "clean": clean, "entries": entries}
    subject["subject_digest"] = sha256(canonical(subject))
    return subject


@dataclass(frozen=True)
class Inputs:
    repo: Repository
    task: Path
    ai: Path
    description: Path | None
    state: Markdown


def resolve_inputs(args: argparse.Namespace) -> Inputs:
    repo = Repository(Path.cwd() / args.work)
    task = resolve(Path.cwd() / args.task)
    ai = resolve(Path.cwd() / args.ai_dir) if args.ai_dir else repo.work / ".ai"
    description: Path | None = None
    if args.description:
        _, description = checked_path(args.description, Path.cwd(), task)
    state_path = task / "state.md"
    if not within(resolve(state_path), task):
        raise VerificationError("path-invalid", "Task state escapes its task directory")
    # Validate listed ownership before opening any source or evidence files.
    for value in args.listed:
        repo.path(value, allow_directory=True)
    state = Markdown(read_source(state_path))
    return Inputs(repo, task, ai, description, state)


def add_obligations(result: list[JSON], section: Section | None, label: str,
                    kind: str, prefix: str) -> None:
    for index, (data, unstructured) in enumerate(obligation_items(section.body) if section else [], 1):
        result.append({"id": f"{prefix}-{index}", "kind": kind, "source": label,
                       "text_sha256": sha256(data), "unstructured": unstructured})


def coverage(inputs: Inputs, args: argparse.Namespace) -> tuple[dict[str, JSON], list[JSON], list[str]]:
    sources: list[JSON] = []
    obligations: list[JSON] = []
    warnings: list[str] = []
    parent = "Contract (quick)" if args.level == "task" and inputs.state.top_field("flow") == "quick" else "Solution Design"
    task_level = args.level == "task"
    if task_level:
        spec = inputs.state.top_field("spec_path")
        data = read_source(absolute(spec, inputs.ai.parent), optional=True) if spec else None
        sources.append(["spec:" + (spec or ""), sha256(data) if data is not None else None])
    else:
        label = "task:" + inputs.description.relative_to(inputs.task).as_posix()
        data = read_source(inputs.description)
        sources.append([label, sha256(data)])
        acceptance = Markdown(data).section(((2, "Acceptance Criteria"),))
        add_obligations(obligations, acceptance, label + " → ## Acceptance Criteria", "acceptance", "AC")
        if not acceptance or not obligation_items(acceptance.body):
            warnings.append("no-acceptance-criteria")
    headings = ([] if parent == "Contract (quick)" else ["Decision"])
    headings += (["Acceptance Criteria"] if task_level else []) + ["Invariants", "Off-limits"]
    for heading in headings:
        label = f"task:state.md → ## {parent} → ### {heading}"
        section = inputs.state.section(((2, parent), (3, heading)))
        sources.append([label, sha256(section.raw) if section else None])
        if section is None:
            warnings.append("section-absent:" + label)
        if heading == "Acceptance Criteria":
            if not section or not obligation_items(section.body):
                warnings.append("no-acceptance-criteria")
            add_obligations(obligations, section, label, "acceptance", "AC")
        elif heading == "Invariants":
            add_obligations(obligations, section, label, "invariant", "INV")
        elif heading == "Off-limits":
            add_obligations(obligations, section, label, "off-limits", "OFF")
    if task_level and args.step == "review":
        obligations = []
    contract: dict[str, JSON] = {"sources": sources, "contract_digest": sha256(canonical(sources)),
                               "task_contract_hash": args.task_contract_hash, "packet_digest": args.packet_digest}
    return contract, obligations, warnings


def check_definitions(ai: Path, warnings: list[str]) -> dict[str, JSON]:
    data = read_source(ai / "context/runbook.md", optional=True)
    commands = Markdown(data).section(((2, "Commands"),)) if data is not None else None
    if data is None:
        warnings.append("runbook-missing")
    body = commands.body if commands else b""
    reusable = {name.strip(" \t") for name in (first_field(body, "reusable") or "").split(",") if name.strip(" \t")}
    warnings.extend("reusable-unknown:" + name for name in reusable - set(CHECKS))
    defined: list[JSON] = []
    undefined: list[JSON] = []
    for check in CHECKS:
        value = first_field(body, check)
        if value and not value.startswith(("<", "(")):
            defined.append({"check": check, "reusable": check in reusable})
        else:
            undefined.append(check)
    return {"defined": defined, "undefined": undefined, "warnings": sorted(set(warnings))}


def atomic_tests(state: Markdown, scope_key: str) -> str:
    progress = state.section(((2, "Subtask Progress"),))
    if progress:
        prefix = (scope_key + " | ").encode()
        for line in progress.body.splitlines():
            if line.startswith(prefix):
                match = re.search(rb"(?:^|\|)\s*atomic-tests:\s*([^|\s]+)", line)
                return match[1].decode() if match else "absent"
    return "absent"


def initial_recheck(level: str) -> dict[str, JSON]:
    """Describe a full first review before any review history is consumed."""
    return {"prior": None, "minimum_scope": {"leaf": "full-leaf", "task": "full-task",
            "composite": "full-integration"}[level],
            "reasons": ["merged-result" if level == "composite" else "no-prior-record"],
            "fix_diff": [], "open_findings": [], "rereview": [], "carry_eligible": []}


def prepare(args: argparse.Namespace) -> dict[str, JSON]:
    inputs = resolve_inputs(args)
    contract, obligations, warnings = coverage(inputs, args)
    preparation: dict[str, JSON] = {
        "schema_version": 1, "kind": "review_preparation", "level": args.level,
        "scope_key": args.scope_key,
        "step": args.step if args.level == "task" else "check" if args.level == "leaf" else "integration",
        "contract": contract, "obligations": obligations,
        "checks": check_definitions(inputs.ai, warnings),
        "atomic_tests": atomic_tests(inputs.state, args.scope_key) if args.level == "leaf" else None,
        "subject": change_manifest(inputs.repo, inputs.task, args.base, args.listed),
        "recheck": initial_recheck(args.level), "history_digest": sha256(canonical([])),
    }
    preparation["preparation_digest"] = sha256(canonical(preparation)[:-1])
    return preparation


class Parser(argparse.ArgumentParser):
    def error(self, message: str) -> None:
        raise VerificationError("usage", message)


RECEIPT_FIELDS = {"schema_version", "kind", "check", "command", "inputs", "inputs_after",
                  "command_status", "output", "reusable", "not_reusable_reasons",
                  "created_at", "nonce", "receipt_id"}
MANIFEST_FIELDS = {"capture_status", "command_status", "purpose", "argv_sha256", "cwd",
                   "worktree", "head", "started_at", "ended_at"}
UNKNOWN_REASONS = {"unknown-input:" + name for name in
                   ("submodule", "unreadable", "unmerged", "path-encoding",
                    "nested-repository", "symlink-target")}
RECEIPT_REASONS = UNKNOWN_REASONS | {"not-declared", "capture-failed", "abnormal-exit",
                                    "inputs-changed-during-run"}
OUTPUT_REFERENCE = re.compile(
    r"OUTPUT ([0-9a-f]{32}) \| sha256:([0-9a-f]{64}) \| "
    r"(exit:[0-9]{1,3}|signal:[A-Z0-9+]+|interrupted:[A-Z0-9+]+|timeout:[0-9]{1,9}s"
    r"|launch-error:[A-Z0-9]+) \| capture:(complete|partial|not_started)\Z")


class RunError(VerificationError):
    """Preserve execution certainty even when no receipt can be published."""

    def __init__(self, code: str, detail: str, status: int, started: bool | None,
                 command_status: dict | None = None) -> None:
        super().__init__(code, detail, status)
        self.started = started
        self.command_status = command_status


@dataclass
class ExecutionState:
    """Retain launch certainty while hashing, capturing or publishing can fail."""

    started: bool | None = False
    command_status: dict | None = None
    publication: tuple[Path, Path, bytes] | None = None
    executable: str | None = None
    response_ready: bool = False


def strict_json(data: bytes) -> dict:
    """Reject ambiguous object keys, nonfinite constants and non-object records."""
    def pairs(items: list[tuple[str, JSON]]) -> dict:
        result = {}
        for key, value in items:
            if key in result:
                raise ValueError("Duplicate object key")
            result[key] = value
        return result

    def constant(value: str) -> None:
        raise ValueError("Nonfinite JSON number")

    value = json.loads(data.decode("utf-8"), object_pairs_hook=pairs, parse_constant=constant)
    if not isinstance(value, dict):
        raise ValueError("Expected an object")
    return value


def self_verified(value: dict, key: str) -> bool:
    return is_digest(value.get(key)) and value[key] == sha256(canonical(
        {name: item for name, item in value.items() if name != key})[:-1])


def is_digest(value: object) -> bool:
    return isinstance(value, str) and DIGEST.fullmatch(value) is not None


def fields(value: object, keys: set[str]) -> bool:
    return isinstance(value, dict) and set(value) == keys


def sorted_strings(value: object, choices: set[str] | None = None) -> bool:
    return (isinstance(value, list) and all(isinstance(item, str) for item in value)
            and value == sorted(set(value)) and (choices is None or set(value) <= choices))


def valid_status(value: object) -> bool:
    if not isinstance(value, dict):
        return False
    if value.get("kind") == "exit":
        return fields(value, {"kind", "code"}) and type(value["code"]) is int and 0 <= value["code"] <= 255
    if value.get("kind") == "signal":
        return fields(value, {"kind", "signal"}) and type(value["signal"]) is int and value["signal"] > 0
    key = {"start-error": "detail", "aborted": "label"}.get(value.get("kind"))
    return key is not None and fields(value, {"kind", key}) and isinstance(value[key], str) and bool(value[key])


def store_directory(root: Path, relative: str = "", *, create: bool = False) -> Path:
    """Check every store component physically; never adopt a link or another owner."""
    current = root
    root_metadata = root.lstat()
    if not stat.S_ISDIR(root_metadata.st_mode) or root_metadata.st_uid != os.getuid():
        raise OSError("Store anchor is not a physical directory owned by this user")
    for component in Path(relative).parts:
        if component in {".", ".."} or Path(component).is_absolute():
            raise OSError("Invalid store component")
        current = current / component
        try:
            mode = current.lstat()
        except FileNotFoundError:
            if not create:
                raise
            try:
                current.mkdir(mode=0o700)
            except FileExistsError:
                pass
            mode = current.lstat()
        if not stat.S_ISDIR(mode.st_mode) or mode.st_uid != os.getuid():
            raise OSError("Store path is not a physical directory owned by this user")
    return current


def regular_bytes(path: Path) -> bytes:
    """Read regular evidence without following its final symbolic link or blocking on a FIFO."""
    descriptor = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    try:
        metadata = os.fstat(descriptor)
        if not stat.S_ISREG(metadata.st_mode) or not metadata.st_mode & 0o444:
            raise OSError("Evidence is not a readable regular file")
        with os.fdopen(descriptor, "rb", closefd=False) as stream:
            return stream.read()
    finally:
        os.close(descriptor)


def store_bytes(root: Path, path: Path) -> bytes:
    store_directory(root, path.parent.relative_to(root).as_posix())
    return regular_bytes(path)


def publication_matches(root: Path, path: Path, data: bytes) -> bool:
    """Observe a committed immutable file even before the linking call returns."""
    try:
        return (store_bytes(root, path) == data
                and stat.S_IMODE(path.lstat().st_mode) == 0o600)
    except OSError:
        return False


def publish_bytes(root: Path, relative: str, data: bytes) -> Path:
    """Publish once by a hard link; existing bytes are never replaced or repaired."""
    target = root / relative
    parent = store_directory(root, target.parent.relative_to(root).as_posix(), create=True)
    temporary = parent / f".tmp-{os.getpid()}-{secrets.token_hex(8)}"
    descriptor = os.open(temporary, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
    committed = False
    try:
        os.fchmod(descriptor, 0o600)
        with os.fdopen(descriptor, "wb") as stream:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        store_directory(root, target.parent.relative_to(root).as_posix())
        try:
            os.link(temporary, target, follow_symlinks=False)
        except OSError:
            if not publication_matches(root, target, data):
                raise
        committed = True
    finally:
        try:
            temporary.unlink(missing_ok=True)
        except OSError:
            # A private temporary name is cleanup debt, not a reversal of the
            # successful exclusive publication of the immutable target.
            if not committed:
                raise
    return target


def preflight_store(repo: Repository, inputs_digest: str) -> Path:
    store = store_directory(repo.common, "orchestrail-verification", create=True)
    for relative in ("", "outputs", "receipts", "receipts/" + inputs_digest[7:]):
        directory = store_directory(repo.common, "orchestrail-verification" + ("/" + relative if relative else ""), create=True)
        if not directory.stat().st_mode & 0o222:
            raise OSError("Receipt store is not writable")
        probe = directory / f".tmp-{os.getpid()}-{secrets.token_hex(8)}"
        descriptor = os.open(probe, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
        os.close(descriptor)
        probe.unlink()
    return store


def effective_tree(repo: Repository, task: Path) -> tuple[str, set[str]]:
    """Hash the whole effective checkout, including untracked and unknown inputs."""
    paths = set(repo.git("ls-files", "-z", "--cached", "--others", "--exclude-standard",
                         cwd=repo.root).split(b"\0")) - {b""}
    index = {}
    for entry in repo.git("ls-files", "--stage", "-z", cwd=repo.root).split(b"\0"):
        if entry:
            metadata, path = entry.split(b"\t", 1)
            mode, _, stage = metadata.split()
            index.setdefault(path, []).append((mode, stage))
    prefix = repo.excluded_prefix(task)
    included = {raw for raw in paths if not excluded(os.fsdecode(raw), prefix)}
    rows, reasons = [], set()
    for raw in sorted(included):
        try:
            name = raw.decode("utf-8")
        except UnicodeError:
            rows.append([raw.hex(), "unknown-path-bytes", False, None])
            reasons.add("unknown-input:path-encoding")
            continue
        path = repo.root / name
        unknown = None
        stages = index.get(raw, [])
        if any(mode == b"160000" for mode, _ in stages):
            unknown = "submodule"
        elif any(stage != b"0" for _, stage in stages):
            unknown = "unmerged"
        elif raw.endswith(b"/"):
            unknown = "nested-repository"
        else:
            try:
                mode = path.lstat().st_mode
                if stat.S_ISLNK(mode):
                    target = path.resolve(strict=True)
                    target_name = target.relative_to(repo.root).as_posix()
                    if os.fsencode(target_name) not in included or not target.is_file():
                        unknown = "symlink-target"
                    else:
                        rows.append([name, "symlink", False, sha256(os.fsencode(os.readlink(path)))])
                elif stat.S_ISREG(mode) and within(path.resolve(), repo.root):
                    rows.append([name, "file", bool(mode & 0o111), sha256(regular_bytes(path))])
                else:
                    unknown = "unreadable"
            except (FileNotFoundError, NotADirectoryError):
                if path.is_symlink():
                    unknown = "symlink-target"
                else:
                    rows.append([name, "deleted", False, None])
            except (OSError, ValueError, RuntimeError):
                unknown = "symlink-target" if path.is_symlink() else "unreadable"
        if unknown:
            rows.append([name, "unknown", False, None])
            reasons.add("unknown-input:" + unknown)
    return sha256(canonical(rows)), reasons


def input_identity(check: str, command: dict, inputs: dict) -> str:
    projection = {name: inputs[name] for name in
                  ("tree_digest", "worktree_id", "environment_digest", "platform")}
    return sha256(canonical({"check": check, "command": command, **projection}))


def shell_candidate(work: Path) -> str | None:
    """Select one absolute PATH candidate without changing the command vector."""
    # Popen searches relative and empty PATH entries after changing to work.
    # Bind identity to that same search without changing the check's argv.
    search_path = os.pathsep.join(str(work / entry) if not os.path.isabs(entry) else entry
                                  for entry in os.get_exec_path())
    return shutil.which("bash", path=search_path)


def check_inputs(repo: Repository, task: Path, check: str, value: str,
                 candidate: str | None) -> tuple[dict, dict, set[str]]:
    tree, reasons = effective_tree(repo, task)
    executable = str(Path(candidate).resolve()) if candidate else None
    executable_digest = None
    if executable:
        try:
            executable_digest = sha256(regular_bytes(Path(executable)))
        except OSError:
            reasons.add("unknown-input:unreadable")
    command = {"argv": ["bash", "-c", value], "argv0_path": executable,
               "argv0_sha256": executable_digest, "cwd": repo.work.relative_to(repo.root).as_posix()}
    environment = b"".join(os.fsencode(name) + b"=" + os.fsencode(value) + b"\0"
                            for name, value in sorted(os.environ.items())
                            if name not in {"PWD", "OLDPWD", "SHLVL", "_"})
    inputs = {"tree_digest": tree, "worktree_id": sha256(str(repo.root).encode("utf-8")),
              "environment_digest": sha256(environment), "platform": {
                  "system": platform.system(), "release": platform.release(), "machine": platform.machine()}}
    inputs["inputs_digest"] = input_identity(check, command, inputs)
    return command, inputs, reasons


def command_process(argv: list[str], work: Path, *, delegated: bool = False,
                    attempt: ExecutionState | None = None,
                    launches_check: bool = True,
                    executable: str | None) -> tuple[int | None, bytes, bytes, str | None]:
    """Launch once, forward interruption to the child's group, and reap before returning."""
    if executable is None:
        if attempt is not None and launches_check:
            attempt.started = False
        return None, b"", b"", "No bash executable resolves in the command directory"
    child = None
    interrupted = None

    def forward(number: int, frame: object) -> None:
        nonlocal interrupted
        interrupted = number
        if child is not None:
            try:
                os.killpg(child.pid, number)
            except ProcessLookupError:
                pass

    previous = {number: signal.signal(number, forward) for number in (signal.SIGINT, signal.SIGTERM)}
    try:
        try:
            child = subprocess.Popen(argv, executable=executable, cwd=work, stdin=subprocess.DEVNULL,
                                     stdout=subprocess.PIPE, stderr=subprocess.PIPE, start_new_session=True)
        except OSError as exc:
            if attempt is not None and launches_check:
                attempt.started = False
            if interrupted:
                raise RunError("interrupted", "Check invocation interrupted", 4,
                               attempt.started if attempt else False,
                               attempt.command_status if attempt else None) from exc
            return None, b"", b"", str(exc) or type(exc).__name__
        if attempt is not None and launches_check:
            attempt.started = None if delegated else True
        if interrupted:
            forward(interrupted, None)
        stdout, stderr = child.communicate()
        if interrupted:
            raise RunError("interrupted", "Check invocation interrupted", 4,
                           attempt.started if attempt else False,
                           attempt.command_status if attempt else None)
        return child.returncode, stdout, stderr, None
    finally:
        for number, handler in previous.items():
            signal.signal(number, handler)


def capture_helper() -> Path | None:
    home = os.environ.get("ORCHESTRAIL_HOME")
    if home:
        path = Path(home).absolute() / "scripts/capture-output.sh"
        try:
            if stat.S_ISREG(path.stat().st_mode) and os.access(path, os.R_OK):
                return path
        except OSError:
            pass
    return None


def mapped_capture_status(manifest: dict) -> dict:
    status = manifest["command_status"]
    kind = status["kind"]
    if kind == "exit":
        result = {"kind": "exit", "code": status["exit_code"]}
    elif kind == "signal":
        result = {"kind": "signal", "signal": status["signal"]}
    elif kind == "launch-error":
        result = {"kind": "start-error", "detail": status["label"]}
    elif kind in {"timeout", "interrupted"}:
        result = {"kind": "aborted", "label": status["label"]}
    else:
        raise ValueError("Unknown capture command status")
    if not valid_status(result):
        raise ValueError("Invalid capture command status")
    return result


def capture_manifest(repo: Repository, output: dict, command: dict, helper: Path, *,
                     stored: bool = False, attempt: ExecutionState | None = None) -> dict:
    """Verify the reference, the actual manifest and every copied binding together."""
    match = OUTPUT_REFERENCE.fullmatch(output.get("reference") or "")
    if not match or (output.get("artifact_id"), output.get("manifest_sha256")) != match.groups()[:2]:
        raise ValueError("Capture reference does not match receipt")
    if stored and not fields(output.get("manifest"), MANIFEST_FIELDS):
        raise ValueError("Stored capture evidence must retain the exact manifest copy")
    code, stdout, _, failure = command_process(
        ["bash", str(helper), "verify", "--reference", output["reference"], "--work", str(repo.work)],
        repo.work, delegated=True, attempt=attempt, launches_check=False,
        executable=attempt.executable if attempt is not None else shell_candidate(repo.work))
    if failure or code != 0:
        raise ValueError("Capture verification failed")
    verified = strict_json(stdout)
    if (type(verified.get("schema_version")) is not int or verified.get("schema_version") != 1
            or verified.get("command") != "verify" or verified.get("error") is not None
            or verified.get("status") != "ok" or verified.get("artifact_id") != match[1]
            or verified.get("manifest_sha256") != match[2]
            or verified.get("capture_status") != match[4] or verified.get("label") != match[3]):
        raise ValueError("Capture verification response does not match reference")
    manifest_path = repo.common / "orchestrail-output" / match[1] / "manifest.json"
    raw = store_bytes(repo.common, manifest_path)
    if hashlib.sha256(raw).hexdigest() != match[2]:
        raise ValueError("Capture manifest digest changed")
    manifest = strict_json(raw)
    copied = {key: manifest[key] for key in MANIFEST_FIELDS}
    if output.get("manifest") is not None and copied != output["manifest"]:
        raise ValueError("Capture manifest copy changed")
    argv = json.dumps(command["argv"], ensure_ascii=True, sort_keys=True, separators=(",", ":")).encode("ascii")
    if (copied["argv_sha256"] != hashlib.sha256(argv).hexdigest()
            or copied["cwd"] != str(repo.work) or copied["capture_status"] != match[4]
            or copied["command_status"]["label"] != match[3]):
        raise ValueError("Capture manifest does not bind this invocation")
    mapped_capture_status(copied)
    return copied


def direct_execution(repo: Repository, command: dict, fallback: str,
                     attempt: ExecutionState, *, launch_failure: str | None = None) -> tuple[dict, dict, bool]:
    attempt.started = False if attempt.executable is None or launch_failure is not None else None
    if launch_failure is None:
        code, stdout, stderr, failure = command_process(command["argv"], repo.work,
            attempt=attempt, executable=attempt.executable)
    else:
        code, stdout, stderr, failure = None, b"", b"", launch_failure
    if failure:
        status = {"kind": "start-error", "detail": failure}
    elif code < 0:
        status = {"kind": "signal", "signal": -code}
    else:
        status = {"kind": "exit", "code": code}
    attempt.started, attempt.command_status = failure is None, status
    output = {"mode": "direct", "capture_status": "complete", "fallback": fallback}
    for name, data in (("stdout", stdout), ("stderr", stderr)):
        try:
            publish_bytes(repo.common, "orchestrail-verification/outputs/" + sha256(data)[7:], data)
            output[name] = {"sha256": sha256(data), "bytes": len(data)}
        except OSError:
            output["capture_status"] = "failed"
            output[name] = None
    return status, output, failure is None


def execute_check(repo: Repository, check: str, command: dict,
                  attempt: ExecutionState) -> tuple[dict, dict, bool | None]:
    enabled = os.environ.get("ORCHESTRAIL_OUTPUT_CAPTURE", "") in {"", "on"}
    helper = capture_helper()
    if not enabled or helper is None:
        return direct_execution(repo, command, "disabled" if not enabled else "unavailable", attempt)
    attempt.started = False if attempt.executable is None else None
    code, stdout, stderr, failure = command_process(
        ["bash", str(helper), "run", "--purpose", "test" if check == "test" else "lint",
         "--", *command["argv"]], repo.work, delegated=True, attempt=attempt, executable=attempt.executable)
    if failure:
        # The capture launcher and check select the same shell. Its proven
        # launch failure cannot be repaired by another PATH search or attempt.
        return direct_execution(repo, command, "unavailable", attempt, launch_failure=failure)
    output = {"mode": "capture-output", "reference": None, "artifact_id": None,
              "manifest_sha256": None, "manifest": None}
    lines = stdout.decode("utf-8", "replace").splitlines()
    match = OUTPUT_REFERENCE.fullmatch(lines[-1]) if lines else None
    if match and lines[0] == "capture: v1 " + match[1]:
        output.update(reference=lines[-1], artifact_id=match[1], manifest_sha256=match[2])
        try:
            output["manifest"] = capture_manifest(repo, output, command, helper, attempt=attempt)
            status = mapped_capture_status(output["manifest"])
            started = output["manifest"]["command_status"].get("started")
            attempt.started = started if type(started) is bool else None
            attempt.command_status = status
            return status, output, started if type(started) is bool else None
        except (OSError, ValueError, KeyError, TypeError):
            return {"kind": "aborted", "label": "unknown"}, output, None
    # Only the wrapper's exact prelaunch refusal grammar licenses a direct attempt.
    refusal = re.search(rb"(?m)^capture-output: ([a-z-]+): started=no: ", stderr)
    if not stdout and ((code == 125 and refusal) or
                       (code in {126, 127} and b"capture-output:" not in stderr)):
        return direct_execution(repo, command,
                                refusal[1].decode("ascii") if code == 125 and refusal else "unavailable", attempt)
    return {"kind": "aborted", "label": "unknown"}, output, None


def unpublished_capture(receipt: dict) -> bool:
    """Recognize intact no-artifact evidence without disguising a failed reference."""
    return (receipt["output"] == {"mode": "capture-output", "reference": None,
            "artifact_id": None, "manifest_sha256": None, "manifest": None}
            and receipt["command_status"] == {"kind": "aborted", "label": "unknown"}
            and receipt["reusable"] is False
            and {"abnormal-exit", "capture-failed"} <= set(receipt["not_reusable_reasons"]))


def receipt_evidence(repo: Repository, receipt: dict,
                     attempt: ExecutionState | None = None) -> tuple[str, str | None]:
    """Derive usability afresh; an on-disk claim never substitutes for evidence."""
    output = receipt["output"]
    if output["mode"] == "direct":
        if output["capture_status"] != "complete":
            return "unusable", None
        try:
            for name in ("stdout", "stderr"):
                metadata = output[name]
                path = repo.common / "orchestrail-verification/outputs" / metadata["sha256"][7:]
                data = store_bytes(repo.common, path)
                if sha256(data) != metadata["sha256"] or len(data) != metadata["bytes"]:
                    return "unusable", "receipt-damaged"
        except (OSError, KeyError, TypeError):
            return "unusable", "receipt-damaged"
    else:
        if unpublished_capture(receipt):
            return "unusable", None
        helper = capture_helper()
        if helper is None:
            return "unusable", "capture-unverifiable"
        try:
            manifest = capture_manifest(repo, output, receipt["command"], helper, stored=True, attempt=attempt)
            if mapped_capture_status(manifest) != receipt["command_status"]:
                return "unusable", "receipt-damaged"
            if manifest["capture_status"] != "complete":
                return "unusable", None
        except (OSError, ValueError, KeyError, TypeError):
            return "unusable", "receipt-damaged"
    return ("usable" if receipt["command_status"]["kind"] == "exit" else "unusable"), None


def valid_receipt(receipt: dict, path: Path, inputs_digest: str) -> bool:
    """Validate stored identity and shape before evaluating any output paths."""
    if (not fields(receipt, RECEIPT_FIELDS) or type(receipt["schema_version"]) is not int
            or receipt["schema_version"] != 1 or receipt["kind"] != "check_receipt"
            or receipt["check"] not in CHECKS or not self_verified(receipt, "receipt_id")
            or path.name != receipt["receipt_id"][7:] + ".json"
            or path.parent.name != inputs_digest[7:] or not valid_status(receipt["command_status"])
            or type(receipt["reusable"]) is not bool
            or not sorted_strings(receipt["not_reusable_reasons"], RECEIPT_REASONS)):
        return False
    command, inputs, output = receipt["command"], receipt["inputs"], receipt["output"]
    if (not fields(command, {"argv", "argv0_path", "argv0_sha256", "cwd"})
            or not isinstance(command["argv"], list) or len(command["argv"]) != 3
            or command["argv"][:2] != ["bash", "-c"] or not isinstance(command["argv"][2], str)
            or not isinstance(command["cwd"], str)
            or (command["argv0_path"] is not None and not isinstance(command["argv0_path"], str))
            or (command["argv0_sha256"] is not None and not is_digest(command["argv0_sha256"]))
            or not fields(inputs, {"tree_digest", "worktree_id", "environment_digest", "platform", "inputs_digest"})
            or not all(is_digest(inputs[key]) for key in inputs if key != "platform")
            or not fields(inputs["platform"], {"system", "release", "machine"})
            or not all(isinstance(item, str) for item in inputs["platform"].values())
            or inputs["inputs_digest"] != inputs_digest
            or input_identity(receipt["check"], command, inputs) != inputs_digest
            or not fields(receipt["inputs_after"], {"tree_digest"})
            or not is_digest(receipt["inputs_after"]["tree_digest"])
            or not isinstance(receipt["nonce"], str) or not re.fullmatch("[0-9a-f]{16}", receipt["nonce"])
            or not isinstance(receipt["created_at"], str)
            or not re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ", receipt["created_at"])):
        return False
    if not isinstance(output, dict):
        return False
    if output.get("mode") == "direct":
        if (not fields(output, {"mode", "capture_status", "stdout", "stderr", "fallback"})
                or output["capture_status"] not in {"complete", "failed"}
                or (output["fallback"] is not None and not isinstance(output["fallback"], str))):
            return False
        for key in ("stdout", "stderr"):
            value = output[key]
            if value is None and output["capture_status"] == "failed":
                continue
            if (not fields(value, {"sha256", "bytes"}) or not is_digest(value["sha256"])
                    or type(value["bytes"]) is not int or value["bytes"] < 0):
                return False
    elif output.get("mode") == "capture-output":
        if not fields(output, {"mode", "reference", "artifact_id", "manifest_sha256", "manifest"}):
            return False
        for key, pattern in (("artifact_id", r"[0-9a-f]{32}"), ("manifest_sha256", r"[0-9a-f]{64}")):
            if output[key] is not None and (not isinstance(output[key], str) or not re.fullmatch(pattern, output[key])):
                return False
        if output["reference"] is not None and not isinstance(output["reference"], str):
            return False
        if output["manifest"] is not None and not fields(output["manifest"], MANIFEST_FIELDS):
            return False
    else:
        return False
    return not receipt["reusable"] or (not receipt["not_reusable_reasons"]
        and command["argv0_path"] is not None and command["argv0_sha256"] is not None
        and receipt["inputs_after"]["tree_digest"] == inputs["tree_digest"]
        and receipt["command_status"]["kind"] == "exit")


def relative_evidence_path(value: object) -> bool:
    return (isinstance(value, str) and bool(value) and not value.startswith("/")
            and "\0" not in value and all(part not in {"", ".", ".."} for part in value.split("/")))


def evidence_rows(value: object) -> bool:
    return isinstance(value, list) and all(
        fields(row, {"path", "sha256"}) and relative_evidence_path(row["path"])
        and (row["sha256"] is None or is_digest(row["sha256"])) for row in value)


def valid_review_finding(finding: dict, scope: str) -> bool:
    keys = {"id", "severity", "title", "obligations", "locations", "evidence", "status", "same_as", "check", "decision"}
    if (not fields(finding, keys) or not isinstance(finding["id"], str)
            or not re.fullmatch(re.escape(scope) + r"/F[1-9][0-9]*", finding["id"])
            or finding["severity"] not in {"critical", "important", "optional"}
            or not isinstance(finding["title"], str) or not finding["title"]
            or finding["status"] not in {"open", "owner-decision", "resolved", "withdrawn", "owner-accepted"}
            or not isinstance(finding["obligations"], list)
            or not all(isinstance(item, str) for item in finding["obligations"])
            or not isinstance(finding["locations"], list)
            or finding["check"] not in (*CHECKS, None)
            or (finding["same_as"] is not None and not isinstance(finding["same_as"], str))):
        return False
    if not isinstance(finding["evidence"], (str, list)) or (
            isinstance(finding["evidence"], list) and not all(isinstance(item, str) for item in finding["evidence"])):
        return False
    for location in finding["locations"]:
        if (not fields(location, {"path", "line"}) or not relative_evidence_path(location["path"])
                or (location["line"] is not None and (type(location["line"]) is not int or location["line"] < 1))):
            return False
    if finding["status"] == "owner-accepted":
        return isinstance(finding["decision"], str) and bool(re.fullmatch(
            r"(?:task:state\.md|ai:adr/[^/:]+\.md):[1-9][0-9]*", finding["decision"]))
    return finding["decision"] is None


def valid_review_reference(record: dict, scope: str, number: int) -> bool:
    """Recognize a complete published review specimen, without recomputing its old review."""
    keys = {"schema_version", "kind", "level", "step", "scope_key", "seq", "preparation_digest",
            "tier", "scope", "minimum_scope", "expansion_reasons", "subject", "contract", "recheck",
            "obligations", "checks", "reviewed_paths", "interface_impact", "tdd_audit", "findings",
            "outcomes", "verdict", "created_at", "record_digest"}
    if (not fields(record, keys) or type(record["schema_version"]) is not int
            or record["schema_version"] != 1 or record["kind"] != "review_record"
            or type(record["seq"]) is not int or record["seq"] != number
            or record["scope_key"] != scope or not self_verified(record, "record_digest")
            or not is_digest(record["preparation_digest"]) or record["tier"] != "standard"):
        return False
    level = record["level"]
    if level not in {"leaf", "task", "composite"}:
        return False
    full = {"leaf": "full-leaf", "task": "full-task", "composite": "full-integration"}[level]
    steps = {"leaf": {"check"}, "task": {"contract", "review"}, "composite": {"integration"}}
    if (record["step"] not in steps[level] or (scope == "task") != (level == "task")
            or record["scope"] not in {full, "finding-led"}
            or record["minimum_scope"] not in {full, "finding-led"}
            or (record["scope"] == "finding-led" and record["minimum_scope"] != "finding-led")
            or (level == "composite" and "finding-led" in {record["scope"], record["minimum_scope"]})
            or (record["scope"] != "finding-led" and record["interface_impact"] != [])
            or (level == "task" and record["verdict"] is not None)
            or (level != "task" and record["verdict"] not in {"DONE", "NEEDS WORK"})
            or not sorted_strings(record["expansion_reasons"]) or not sorted_strings(record["reviewed_paths"])
            or not all(relative_evidence_path(path) for path in record["reviewed_paths"])
            or not isinstance(record["created_at"], str)
            or not re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ", record["created_at"])):
        return False
    subject, contract, recheck = record["subject"], record["contract"], record["recheck"]
    if (not fields(subject, {"base", "head", "clean", "entries", "subject_digest"})
            or subject["subject_digest"] != sha256(canonical({key: value for key, value in subject.items() if key != "subject_digest"}))
            or type(subject["clean"]) is not bool or not isinstance(subject["entries"], list)
            or not fields(contract, {"contract_digest", "sources", "task_contract_hash", "packet_digest"})
            or not isinstance(contract["sources"], list)
            or contract["contract_digest"] != sha256(canonical(contract["sources"]))
            or not fields(recheck, {"prior", "minimum_scope", "reasons", "fix_diff", "open_findings", "rereview", "carry_eligible"})
            or recheck["minimum_scope"] != record["minimum_scope"]
            or not fields(record["tdd_audit"], {"atomic_tests", "outcome"})
            or record["tdd_audit"]["outcome"] != ("performed" if level == "leaf" else "not-applicable")):
        return False
    for key in ("base", "head"):
        if subject[key] is not None and (not isinstance(subject[key], str) or
                                         not re.fullmatch(r"(?:[0-9a-f]{40}|[0-9a-f]{64})", subject[key])):
            return False
    for entry in subject["entries"]:
        if (not fields(entry, {"status", "path", "sha256"}) or entry["status"] not in {"A", "M", "D", "T", "listed"}
                or not relative_evidence_path(entry["path"]) or (entry["sha256"] is not None and not is_digest(entry["sha256"]))):
            return False
    if [entry["path"] for entry in subject["entries"]] != sorted({entry["path"] for entry in subject["entries"]}):
        return False
    for source in contract["sources"]:
        if (not isinstance(source, list) or len(source) != 2 or not isinstance(source[0], str)
                or (source[1] is not None and not is_digest(source[1]))):
            return False
    if any(contract[key] is not None and not is_digest(contract[key]) for key in ("task_contract_hash", "packet_digest")):
        return False
    if not all(isinstance(recheck[key], list) for key in ("reasons", "fix_diff", "open_findings", "rereview", "carry_eligible")):
        return False
    if (not sorted_strings(recheck["reasons"]) or not all(isinstance(item, str) for item in recheck["open_findings"])
            or not all(isinstance(item, str) for item in recheck["carry_eligible"])):
        return False
    for name in ("obligations", "checks", "interface_impact", "findings", "outcomes"):
        if not isinstance(record[name], list) or not all(isinstance(item, dict) for item in record[name]):
            return False
    seen = set()
    for check in record["checks"]:
        if (not fields(check, {"check", "receipt_id", "command_status", "evidence", "action"})
                or check["check"] not in CHECKS or check["check"] in seen
                or not is_digest(check["receipt_id"]) or not valid_status(check["command_status"])
                or check["command_status"]["kind"] != "exit" or check["evidence"] != "usable"
                or check["action"] not in {"executed", "reused"}):
            return False
        seen.add(check["check"])
    obligation_ids = set()
    for obligation in record["obligations"]:
        base = {"id", "kind", "text_sha256", "state", "method", "evidence_paths", "risks", "note"}
        if obligation.get("state") == "carried":
            base.add("carried_from")
        if (not fields(obligation, base) or not isinstance(obligation["id"], str)
                or not re.fullmatch(r"(?:AC|INV|OFF)-[1-9][0-9]*", obligation["id"])
                or obligation["kind"] not in {"acceptance", "invariant", "off-limits"}
                or not is_digest(obligation["text_sha256"])
                or obligation["state"] not in {"verified", "carried", "unverified", "failed"}
                or not sorted_strings(obligation["method"], {"inspection", "check:test", "check:lint", "check:typecheck"})
                or not sorted_strings(obligation["risks"], {"contract", "security", "data-integrity", "migration", "shared-dependency", "uncertain"})
                or not isinstance(obligation["note"], str) or not evidence_rows(obligation["evidence_paths"])
                or obligation["id"] in obligation_ids):
            return False
        obligation_ids.add(obligation["id"])
        if obligation["state"] == "carried" and (type(obligation["carried_from"]) is not int
                or not 0 < obligation["carried_from"] < number or record["scope"] != "finding-led"):
            return False
        if obligation["state"] in {"verified", "carried"} and not obligation["method"]:
            return False
    if not all(valid_review_finding(finding, scope) for finding in record["findings"]):
        return False
    if len({finding["id"] for finding in record["findings"]}) != len(record["findings"]):
        return False
    for impact in record["interface_impact"]:
        if (not fields(impact, {"path", "classification"}) or not relative_evidence_path(impact["path"])
                or impact["classification"] not in {"none", "interface-change", "invariant-change", "unknown"}):
            return False
    for outcome in record["outcomes"]:
        if (not fields(outcome, {"finding", "outcome", "evidence", "decision"})
                or not isinstance(outcome["finding"], str)
                or outcome["outcome"] not in {"resolved", "remains", "withdrawn", "owner-decision", "owner-accepted"}
                or not isinstance(outcome["evidence"], (str, list))
                or (outcome["decision"] is not None and not isinstance(outcome["decision"], str))):
            return False
    if record["verdict"] == "DONE" and (any(check["command_status"]["code"] != 0 for check in record["checks"])
            or any(item["state"] not in {"verified", "carried"} for item in record["obligations"])
            or any(item["severity"] in {"critical", "important"} and item["status"] in {"open", "owner-decision"}
                   for item in record["findings"])):
        return False
    return True


def referenced_receipts(task: Path) -> dict[str, list[dict]]:
    """Read only physical, regular, self-verified records from this exact task."""
    found = {}
    try:
        reviews = store_directory(task, "verification/reviews")
        for scope in reviews.iterdir():
            if scope.name != "task" and not LEAF_ID.fullmatch(scope.name):
                continue
            try:
                directory = store_directory(task, "verification/reviews/" + scope.name)
                for path in directory.iterdir():
                    if not re.fullmatch(r"[1-9][0-9]*\.json", path.name):
                        continue
                    try:
                        record = strict_json(store_bytes(task, path))
                        if valid_review_reference(record, scope.name, int(path.stem)):
                            for item in record["checks"]:
                                found.setdefault(item["receipt_id"], []).append(item)
                    except (OSError, ValueError, KeyError, TypeError):
                        continue
            except OSError:
                continue
    except OSError:
        pass
    return found


def reuse_receipt(repo: Repository, task: Path, store: Path, inputs: dict,
                  declared: bool, requested: bool,
                  attempt: ExecutionState | None = None) -> tuple[dict | None, Path | None, list[str]]:
    refused = set()
    if not requested:
        return None, None, ["disabled-by-flag"]
    if not declared:
        refused.add("not-declared")
    bucket = store_directory(repo.common, "orchestrail-verification/receipts/" + inputs["inputs_digest"][7:])
    paths = [path for path in bucket.iterdir() if not path.name.startswith(".tmp-")]
    if not paths:
        refused.add("no-receipt")
    usable = []
    for path in paths:
        try:
            receipt = strict_json(store_bytes(repo.common, path))
            if not valid_receipt(receipt, path, inputs["inputs_digest"]):
                raise ValueError("Receipt identity or schema is invalid")
            evidence, reason = receipt_evidence(repo, receipt, attempt)
            if reason:
                refused.add("receipt-damaged:" + path.name if reason == "receipt-damaged" else reason)
            elif receipt["reusable"] and evidence == "usable":
                usable.append((receipt, path))
        except (OSError, ValueError, KeyError, TypeError):
            refused.add("receipt-damaged:" + path.name)
    if len({canonical(receipt["command_status"]) for receipt, _ in usable}) > 1:
        refused.add("conflicting-receipts")
    references = referenced_receipts(task)
    referenced = [(receipt, path) for receipt, path in usable if any(
        check["check"] == receipt["check"] and check["command_status"] == receipt["command_status"]
        for check in references.get(receipt["receipt_id"], []))]
    if usable and not referenced:
        refused.add("not-referenced")
    if referenced and not refused:
        receipt, path = min(referenced, key=lambda item: item[0]["receipt_id"])
        return receipt, path, []
    return None, None, sorted(refused)


def run_result(repo: Repository, receipt: dict, path: Path, action: str,
               refused: list[str], evidence: str) -> dict:
    output = receipt["output"]
    result = {"ok": True, "subcommand": "run", "check": receipt["check"], "action": action,
              "receipt_id": receipt["receipt_id"], "receipt_path": str(path),
              "command_status": receipt["command_status"], "evidence": evidence,
              "reusable": receipt["reusable"], "not_reusable_reasons": receipt["not_reusable_reasons"],
              "reuse_refused": refused, "stdout_path": None, "stderr_path": None,
              "output_reference": output.get("reference")}
    if output["mode"] == "direct":
        for name in ("stdout", "stderr"):
            if output[name] is not None:
                result[name + "_path"] = str(repo.common / "orchestrail-verification/outputs" / output[name]["sha256"][7:])
    return result


def dispatch(argv: list[str]) -> int:
    """Keep run interruption handling active through the final JSON write and flush."""
    attempt = ExecutionState()

    def interrupt(number: int, frame: object) -> None:
        if attempt.response_ready or (attempt.publication is not None and publication_matches(*attempt.publication)):
            # The hard link is the commit point. A signal may arrive after the
            # kernel has linked the receipt but before os.link returns to Python.
            return
        raise RunError("interrupted", "Check invocation interrupted", 4,
                       attempt.started, attempt.command_status)

    previous = ({number: signal.signal(number, interrupt) for number in (signal.SIGINT, signal.SIGTERM)}
                if argv and argv[0] == "run" else {})
    try:
        return dispatch_response(argv, attempt)
    finally:
        for number, handler in previous.items():
            signal.signal(number, handler)


def execute_run(args: argparse.Namespace, attempt: ExecutionState) -> dict:
    repo = Repository(Path.cwd() / args.work)
    task = resolve(Path.cwd() / args.task)
    if not task.is_dir():
        raise VerificationError("path-invalid", "Task directory does not exist")
    ai = resolve(Path.cwd() / args.ai_dir) if args.ai_dir else repo.work / ".ai"
    data = read_source(ai / "context/runbook.md", optional=True)
    section = Markdown(data).section(((2, "Commands"),)) if data is not None else None
    value = first_field(section.body, args.check) if section and args.check in CHECKS else None
    if not value or value.startswith(("<", "(")):
        raise VerificationError("check-undefined", "Requested check is not defined in the local runbook")
    declared = args.check in {name.strip() for name in (first_field(section.body, "reusable") or "").split(",")}
    attempt.executable = shell_candidate(repo.work)
    command, inputs, reasons = check_inputs(repo, task, args.check, value, attempt.executable)
    try:
        store = preflight_store(repo, inputs["inputs_digest"])
        receipt, path, refused = reuse_receipt(repo, task, store, inputs, declared, args.reuse, attempt)
        if receipt is not None:
            return run_result(repo, receipt, path, "reused", [], "usable")
        status, output, started = execute_check(repo, args.check, command, attempt)
        attempt.started, attempt.command_status = started, status
        tree_after, after_reasons = effective_tree(repo, task)
        reasons |= after_reasons
        if not declared:
            reasons.add("not-declared")
        if status["kind"] != "exit":
            reasons.add("abnormal-exit")
        if tree_after != inputs["tree_digest"]:
            reasons.add("inputs-changed-during-run")
        capture_complete = (output["capture_status"] == "complete" if output["mode"] == "direct"
                            else output["manifest"] is not None and output["manifest"]["capture_status"] == "complete")
        if not capture_complete:
            reasons.add("capture-failed")
        receipt = {"schema_version": 1, "kind": "check_receipt", "check": args.check,
                   "command": command, "inputs": inputs, "inputs_after": {"tree_digest": tree_after},
                   "command_status": status, "output": output, "reusable": not reasons,
                   "not_reusable_reasons": sorted(reasons),
                   "created_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                   "nonce": secrets.token_hex(8)}
        # Capture was just verified against the actual manifest. Do not launch a
        # second wrapper merely to repeat that same publication-time decision.
        evidence = "usable" if capture_complete and status["kind"] == "exit" else "unusable"
        receipt["receipt_id"] = sha256(canonical(receipt)[:-1])
        relative = "orchestrail-verification/receipts/" + inputs["inputs_digest"][7:] + "/" + receipt["receipt_id"][7:] + ".json"
        payload = canonical(receipt)
        attempt.publication = (repo.common, repo.common / relative, payload)
        path = publish_bytes(repo.common, relative, payload)
        return run_result(repo, receipt, path, "executed", refused, evidence)
    except OSError as exc:
        raise RunError("store-unwritable", "Cannot safely store check evidence", 3,
                       attempt.started, attempt.command_status) from exc
    except RunError:
        raise
    except VerificationError as exc:
        raise RunError(exc.code, exc.detail, exc.status, attempt.started, attempt.command_status) from exc


def arguments(argv: list[str]) -> argparse.Namespace:
    parser = Parser(add_help=False, allow_abbrev=False)
    commands = parser.add_subparsers(dest="subcommand", required=True)
    commands.add_parser("version", add_help=False, allow_abbrev=False)
    for name in ("prepare", "run", "record"):
        command = commands.add_parser(name, add_help=False, allow_abbrev=False)
        command.add_argument("--task", required=True)
        command.add_argument("--work", required=True)
        command.add_argument("--ai-dir")
        if name == "run":
            command.add_argument("--check", required=True)
            command.add_argument("--reuse", action="store_true")
            continue
        command.add_argument("--level", choices=("leaf", "task", "composite"), required=True)
        command.add_argument("--scope-key", required=True)
        command.add_argument("--step", choices=("contract", "review"))
        command.add_argument("--description")
        command.add_argument("--base")
        command.add_argument("--listed", action="append", default=[])
        command.add_argument("--task-contract-hash")
        command.add_argument("--packet-digest")
        if name == "record":
            command.add_argument("--draft", required=True)
    args = parser.parse_args(argv)
    if args.subcommand in {"prepare", "record"}:
        if args.level == "task":
            if not args.step or args.scope_key != "task":
                raise VerificationError("usage", "Task reviews require --step and --scope-key task")
        elif args.step or not args.description or not LEAF_ID.fullmatch(args.scope_key):
            raise VerificationError("usage", "Leaf and composite reviews require a description and valid scope key, without --step")
        for value in (args.task_contract_hash, args.packet_digest):
            if value is not None and not DIGEST.fullmatch(value):
                raise VerificationError("usage", "Contract and packet hashes must be SHA-256 digests")
    return args


def dispatch_response(argv: list[str], attempt: ExecutionState) -> int:
    """Handle an invocation after the public entry point accepts the runtime."""
    values = list(argv)
    subcommand = values[0] if values else ""
    try:
        if subcommand != "version" and os.environ.get("ORCHESTRAIL_SCOPED_VERIFICATION", "") not in {"", "on"}:
            raise VerificationError("disabled", "Scoped verification is disabled", 4)
        args = arguments(values)
        if args.subcommand == "version":
            result: dict[str, JSON] = {"ok": True, "subcommand": "version", "schema_version": 1}
        elif args.subcommand == "prepare":
            result = {"ok": True, "subcommand": "prepare", "preparation": prepare(args)}
        elif args.subcommand == "run":
            result = execute_run(args, attempt)
        else:
            raise VerificationError("usage", "This build supports preparation; execution and publication are unavailable")
        status = 0
    except KeyboardInterrupt:
        result = {"ok": False, "subcommand": subcommand, "error": "interrupted", "detail": "Operation interrupted"}
        status = 4
    except VerificationError as exc:
        result = {"ok": False, "subcommand": subcommand, "error": exc.code, "detail": exc.detail}
        if subcommand == "run":
            result["started"] = getattr(exc, "started", False)
            if getattr(exc, "command_status", None) is not None:
                result["command_status"] = exc.command_status
        status = exc.status
    except (OSError, ValueError, UnicodeError) as exc:
        result = {"ok": False, "subcommand": subcommand, "error": "state-unreadable",
                  "detail": f"Cannot read preparation input: {exc}"}
        status = 2
    if not result["ok"] and subcommand == "run" and "started" not in result:
        result["started"] = False
    attempt.response_ready = subcommand == "run"
    sys.stdout.buffer.write(canonical(result))
    sys.stdout.buffer.flush()
    return status
