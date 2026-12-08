"""Private Python 3.11+ engine for review coverage and change manifests.

The public scoped-verification.py entry point checks the runtime before loading
this module by path. Invoke that entry point for version or preparation.
Print one canonical JSON response. Exit 0 on success, 2 on invalid input,
or 4 when disabled, interrupted, or unavailable. Preparation never writes.
Check execution and review publication use separate dispatch boundaries.
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass
import hashlib
import json
import os
from pathlib import Path
import re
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


def dispatch(argv: list[str]) -> int:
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
        else:
            raise VerificationError("usage", "This build supports preparation; execution and publication are unavailable")
        status = 0
    except KeyboardInterrupt:
        result = {"ok": False, "subcommand": subcommand, "error": "interrupted", "detail": "Operation interrupted"}
        status = 4
    except VerificationError as exc:
        result = {"ok": False, "subcommand": subcommand, "error": exc.code, "detail": exc.detail}
        status = exc.status
    except (OSError, ValueError, UnicodeError) as exc:
        result = {"ok": False, "subcommand": subcommand, "error": "state-unreadable",
                  "detail": f"Cannot read preparation input: {exc}"}
        status = 2
    if not result["ok"] and subcommand == "run":
        result["started"] = False
    sys.stdout.buffer.write(canonical(result))
    return status
