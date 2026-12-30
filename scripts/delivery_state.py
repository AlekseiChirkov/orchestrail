"""Local identity and recovery records for one specification delivery."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import tempfile
from typing import Any, Iterable, Self

from delivery_locks import GATE_DIRECTORY, Blocked, SessionLocks, exclusive_gate, same_specification
from finalization_support import Refusal, field, safe_path, text


STAGES = ("draft", "development", "integration", "finalization", "closure", "complete")
STARTING_STAGES = ("draft", "development")
RECORD_LIMIT = 4 * 1024 * 1024
SETTLEMENT_BYTES = 32 * 1024
REASON_LIMIT = 1000
RUN = re.compile(r"[A-Za-z0-9._-]{1,64}")
TIMESTAMP = re.compile(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d(?:\.\d+)?Z")
OID = re.compile(r"(?:[0-9a-f]{40}|[0-9a-f]{64})")
ORIGIN = re.compile(
    r"(?:https://github\.com/|ssh://git@github\.com/|git@github\.com:)"
    r"([A-Za-z0-9][A-Za-z0-9-]*/[A-Za-z0-9_.-]+?)(?:\.git)?"
)


def git_bytes(root: Path, *arguments: str, timeout: float = 15, data: bytes | None = None,
              index: Path | None = None) -> bytes:
    """Read Git state without inherited Git overrides or a configured fsmonitor. A private index is optional."""
    environment = {key: value for key, value in os.environ.items() if not key.startswith("GIT_")}
    environment.update({"GIT_OPTIONAL_LOCKS": "0", "LC_ALL": "C"})
    if index is not None:
        environment["GIT_INDEX_FILE"] = str(index)
    try:
        result = subprocess.run(
            ["git", "--no-replace-objects", "--literal-pathspecs", "-C", str(root),
             "-c", "core.fsmonitor=false", *arguments],
            env=environment, input=data, capture_output=True, check=False, timeout=timeout,
        )
    except (OSError, subprocess.TimeoutExpired) as error:
        raise Blocked(f"Git read unavailable ({arguments[0]})") from error
    if result.returncode:
        raise Blocked(f"Git read failed ({arguments[0]})")
    return result.stdout


def git(root: Path, *arguments: str) -> str:
    return os.fsdecode(git_bytes(root, *arguments)).removesuffix("\n")


def canonical_origin(value: str) -> str:
    match = ORIGIN.fullmatch(value)
    if not match or match[1].split("/")[-1] in {".", ".."}:
        raise Blocked("origin must identify one github.com repository")
    return match[1].lower()


def file_digest(path: Path) -> str:
    try:
        return hashlib.sha256(path.read_bytes()).hexdigest()
    except OSError as error:
        raise Blocked(f"cannot read {path}") from error


def spec_selector(root: Path, value: str | Path) -> Path:
    candidate = Path(value)
    if ".." in candidate.parts:
        raise Blocked("spec selector escapes the physical project")
    if not candidate.is_absolute():
        return root / candidate
    for parent in candidate.parents:
        if parent.resolve() == root:
            return root / candidate.relative_to(parent)
    raise Blocked("spec selector is outside the physical project")


def check_spelling(root: Path, path: Path) -> None:
    """Refuse a path that names an existing entry in other letters than its directory does.

    Some volumes open a file under several spellings, and each spelling would get its own record.
    Only new names are checked; a path that a record already holds stays valid. A missing entry
    has no spelling to compare.
    """
    parent = root
    for part in path.relative_to(root).parts:
        entry = parent / part
        if not os.path.lexists(entry):
            return
        if part not in os.listdir(parent):
            raise Blocked(f"the spelling of {path.relative_to(root)} differs from the directory entry for {part}")
        parent = entry


def specification(root: Path, value: str | Path) -> tuple[Path, str]:
    path = spec_selector(root, value)
    try:
        relative = path.relative_to(root)
        physical = path.resolve(strict=True)
    except (ValueError, OSError) as error:
        raise Blocked("spec must be a physical project Markdown file") from error
    if (relative.parts[:2] != (".ai", "specs") or physical != path
            or path.suffix != ".md" or not path.is_file()):
        raise Blocked("spec must be a physical Markdown file under .ai/specs")
    return path, relative.as_posix()


def session_spec(root: Path, value: str) -> str:
    """Return the repository path that a writer names as its specification or task.

    The file may not exist yet, so only its location and spelling are checked.
    """
    path = spec_selector(root, value)
    relative = path.relative_to(root)
    if (len(relative.parts) < 3 or relative.parts[:2] not in {(".ai", "specs"), (".ai", "tasks")}
            or path.resolve() != path):
        raise Blocked("--spec must name a physical path under .ai/specs or .ai/tasks")
    check_spelling(root, path)
    return relative.as_posix()


def check_spec(path: Path) -> None:
    try:
        opening = re.compile(r"^ {0,3}(`{3,}|~{3,})")
        headings = []
        fence = None
        for line in path.read_text(encoding="utf-8").splitlines():
            marker = opening.match(line)
            if fence is not None:
                if re.fullmatch(r" {0,3}" + re.escape(fence[0]) + "{"
                                + str(len(fence)) + r",}[ \t]*", line):
                    fence = None
            elif marker:
                fence = marker[1]
            elif re.match(r"^#{1,6} ", line):
                headings.append(line.rstrip())
    except (OSError, UnicodeError) as error:
        raise Blocked("spec is unreadable") from error
    if (not headings or not headings[0].startswith("# ")
            or not {"## Goal", "## Acceptance Criteria"}.issubset(headings)):
        raise Blocked("spec lacks required refinement headings")
    phases = [line for line in headings if re.match(r"^#{2,3} Phase \d+\b", line)]
    if "## Phases" in headings or len(phases) > 1:
        raise Blocked("multi-phase specs require separate delivery")


def tasks_for_spec(root: Path, spec: Path) -> list[Path]:
    """Find task identities by their recorded source, including archived tasks."""
    matches = []
    try:
        tasks = safe_path(root / ".ai/tasks", root)
        for state in sorted(tasks.glob("*/*/state.md")):
            pointer = field(text(safe_path(state, root)), "spec_path", top=True)
            if not pointer:
                continue
            recorded = root / pointer
            if recorded == spec or (
                state.parent.parent == tasks / "completed" and spec.parent == root / ".ai/specs"
                and recorded == spec.parent / "completed" / spec.name
            ):
                matches.append(state.parent)
    except (Refusal, OSError) as error:
        raise Blocked(f"cannot verify task identity: {error}") from error
    return matches


def active_delivery_task(binding: Binding) -> Path:
    matches = tasks_for_spec(binding.root, binding.root / binding.spec)
    if len(matches) != 1 or matches[0].parent != binding.root / ".ai/tasks/todo":
        raise Blocked("expected one active task recording the delivery spec")
    return matches[0]


def check_fresh_task(root: Path, path: Path) -> None:
    """Keep the initial selection consistent with Discovery's collision checks."""
    specs_root = root / ".ai/specs"
    if path.is_relative_to(specs_root / "completed"):
        raise Blocked("archived specs require an existing delivery binding")
    prefix = re.match(r"^\d+-", path.name)
    if prefix is not None:
        for peer in specs_root.glob(f"{prefix[0]}*.md"):
            if peer != path and peer.is_file():
                raise Blocked(f"spec prefix collision: {peer.name}")
    matches = tasks_for_spec(root, path)
    if matches:
        raise Blocked(f"task already exists outside this delivery: {matches[0].relative_to(root)}")
    # A partially initialized legacy task may predate the source pointer.
    for parent in (root / ".ai/tasks").glob("*"):
        legacy = parent / f"task-{path.stem}"
        if legacy.is_symlink() or legacy.exists() and not (legacy / "state.md").is_file():
            raise Blocked(f"task already exists outside this delivery: {legacy.relative_to(root)}")


def require_visible_index(root: Path) -> None:
    marked_paths = git(root, "ls-files", "-v", "-z").split("\0")
    for entry in filter(None, marked_paths):
        if entry[0] == "S" or entry[0].islower():
            raise Blocked(f"index hides tracked path: {entry[2:]}")


def dirty_paths(root: Path) -> tuple[str, ...]:
    require_visible_index(root)
    if git(root, "diff", "--cached", "--no-ext-diff", "--no-textconv", "--name-only", "-z"):
        raise Blocked("index has staged changes")
    unstaged = git(root, "diff", "--no-ext-diff", "--no-textconv", "--ignore-submodules=none", "--name-only", "-z")
    return tuple(filter(None, unstaged.split("\0")))


@dataclass(frozen=True)
class Binding:
    root: Path
    common_dir: Path
    origin: str
    spec: str
    base: str
    starting_tip: str
    original_digest: str
    original_blob: str | None
    repository_id: int | None = None
    run: str | None = None

    @property
    def identity(self) -> dict[str, str | int | None]:
        value = {"origin": self.origin, "repository_id": self.repository_id,
                 "spec": self.spec, "base": self.base}
        if self.run is not None:
            value["run"] = self.run
        return value

    @property
    def key(self) -> str:
        data = json.dumps(self.identity, sort_keys=True, separators=(",", ":")).encode()
        return hashlib.sha256(data).hexdigest()


def working_repository(work: Path) -> tuple[Path, Path]:
    root = Path(git(work, "rev-parse", "--show-toplevel")).resolve()
    common_dir = Path(git(root, "rev-parse", "--path-format=absolute", "--git-common-dir")).resolve()
    return root, common_dir


def repository(work: Path, origin: str) -> tuple[Path, Path, str]:
    root, common_dir = working_repository(work)
    configured_origin = canonical_origin(git(root, "remote", "get-url", "origin"))
    push_origins = git(root, "remote", "get-url", "--all", "--push", "origin").splitlines()
    if (configured_origin != canonical_origin(origin) or len(push_origins) != 1
            or canonical_origin(push_origins[0]) != configured_origin):
        raise Blocked("origin endpoint does not match the authorized origin")
    return root, common_dir, configured_origin


def upstream_tip(root: Path, base: str) -> str:
    """Return the fetched tip of the target. The local branch of that name plays no part."""
    if not base or base.startswith("-") or git(root, "check-ref-format", "--branch", base) != base:
        raise Blocked("invalid target branch")
    remote_ref = f"refs/remotes/origin/{base}"
    try:
        return git(root, "show-ref", "--verify", "--hash", remote_ref)
    except Blocked as error:
        raise Blocked("target upstream is missing") from error


def bind(
    work: Path, spec: str | Path, base: str, origin: str, authoritative_tip: str,
    *, repository_id: int | None = None, run: str | None = None,
) -> Binding:
    """Verify fresh local inputs against the origin and tip established by the host."""
    if run is not None and (not isinstance(run, str) or not RUN.fullmatch(run)):
        raise Blocked("delivery run identity is invalid")
    root, common_dir, configured_origin = repository(work, origin)
    path, relative = specification(root, spec)
    check_spec(path)
    check_fresh_task(root, path)
    tip = upstream_tip(root, base)
    if not OID.fullmatch(authoritative_tip) or tip != authoritative_tip:
        raise Blocked("target tip does not match authoritative origin")
    try:
        git(root, "symbolic-ref", "--quiet", "HEAD")
    except Blocked as error:
        raise Blocked("starting checkout is detached or its branch cannot be verified") from error
    if git(root, "rev-parse", "HEAD") != authoritative_tip:
        raise Blocked("starting checkout must match the authoritative target tip")
    changed = dirty_paths(root)
    if changed:
        raise Blocked(f"dirty tracked path: {changed[0]}")
    index = git(root, "ls-files", "--stage", "-z", "--", relative)
    blob = None
    if index:
        mode, blob, stage = index.split("\t", 1)[0].split()
        if mode not in {"100644", "100755"} or stage != "0" or not OID.fullmatch(blob):
            raise Blocked("invalid starting spec index entry")
    if repository_id is not None and (type(repository_id) is not int or repository_id <= 0):
        raise Blocked("authoritative repository ID is invalid")
    binding = Binding(
        root, common_dir, configured_origin, relative, base, tip, file_digest(path), blob, repository_id, run)
    # The lease repeats this check under its locks before it creates a record.
    if not (common_dir / GATE_DIRECTORY / f"{binding.key}.json").exists():
        check_spelling(root, path)
    return binding


def reviewed_draft(binding: Binding, digest: str) -> tuple[str, ...]:
    """Verify a handoff without broadening the original clean-index allowance."""
    path, relative = specification(binding.root, binding.spec)
    if file_digest(path) != digest:
        raise Blocked("reviewed draft digest mismatch")
    if git(binding.root, "rev-parse", "HEAD") != binding.starting_tip:
        raise Blocked("starting revision changed before draft handoff")
    paths = dirty_paths(binding.root)
    for changed in paths:
        if changed != relative or binding.original_blob is None:
            raise Blocked(f"unrelated tracked path: {changed}")
    if binding.original_blob is not None:
        blob = git(binding.root, "rev-parse", f"{binding.starting_tip}:{relative}")
        if blob != binding.original_blob:
            raise Blocked("original draft blob mismatch")
    return paths


def child_snapshot(root: Path, paths: Iterable[str]) -> dict[str, dict[str, Any]]:
    """Capture only the worktree bytes and index entries in a child checkpoint."""
    result = {}
    for name in paths:
        path = root / name
        parts = Path(name).parts
        if not parts or Path(name).is_absolute() or ".." in parts or parts[0] == ".git":
            raise Blocked(f"invalid child checkpoint path: {name}")
        if path.parent.resolve() != path.parent:
            raise Blocked(f"child checkpoint traverses a symlink: {name}")
        try:
            mode = path.lstat().st_mode
        except FileNotFoundError:
            physical = None
        else:
            if stat.S_ISREG(mode):
                physical = {"mode": "100755" if mode & stat.S_IXUSR else "100644",
                            "sha256": file_digest(path)}
            elif stat.S_ISLNK(mode):
                physical = {"mode": "120000", "sha256": hashlib.sha256(os.fsencode(os.readlink(path))).hexdigest()}
            else:
                raise Blocked(f"invalid child checkpoint file type: {name}")
        raw_index = git(root, "ls-files", "--stage", "-z", "--", name)
        index = None
        if raw_index:
            entries = raw_index.rstrip("\0").split("\0")
            fields, _, observed = entries[0].partition("\t")
            mode, blob, stage = fields.split()
            if len(entries) != 1 or stage != "0" or observed != name or not OID.fullmatch(blob):
                raise Blocked(f"invalid child checkpoint index at {name}")
            index = {"mode": mode, "blob": blob}
        result[name] = {"worktree": physical, "index": index}
    return result


def verify_child_write(
    root: Path, before: dict[str, dict[str, Any]], after: dict[str, dict[str, Any]],
) -> None:
    """Refuse foreign tracked changes and require each child's exact current effect."""
    if not before or before.keys() != after.keys():
        raise Blocked("child checkpoint does not bind the same before and after paths")
    require_visible_index(root)
    current = child_snapshot(root, before)
    for name, value in after.items():
        if current[name] != value:
            raise Blocked(f"interrupted checkpoint bytes or index differ at {name}")
    statuses = git(
        root, "status", "--porcelain=v1", "-z", "--no-renames", "--untracked-files=no", "--ignore-submodules=none",
    )
    for row in filter(None, statuses.split("\0")):
        name = row[3:]
        if name not in after:
            raise Blocked(f"foreign tracked path during interruption: {name}")


def sync_directory(path: Path) -> None:
    """Store the names in a directory durably."""
    descriptor = os.open(path, os.O_RDONLY | os.O_DIRECTORY)
    try:
        os.fsync(descriptor)
    finally:
        os.close(descriptor)


def replace_durably(path: Path, data: bytes, mode: int = 0o600) -> None:
    """Replace a file atomically, so a reader finds the old or the new content."""
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as stream:
            temporary = Path(stream.name)
            stream.write(data)
            stream.flush()
            os.fchmod(stream.fileno(), mode)
            os.fsync(stream.fileno())
        os.replace(temporary, path)
        sync_directory(path.parent)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)


def load_record(path: Path) -> dict[str, Any]:
    try:
        descriptor = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
        with os.fdopen(descriptor, "rb") as stream:
            if not stat.S_ISREG(os.fstat(stream.fileno()).st_mode):
                raise ValueError("record is not a regular file")
            raw = stream.read(RECORD_LIMIT + 1)
        if len(raw) > RECORD_LIMIT:
            raise ValueError("record exceeds byte limit")
        value = json.loads(raw)
    except (OSError, ValueError, UnicodeError) as error:
        raise Blocked(f"unreadable delivery record: {path.name}") from error
    if (not isinstance(value, dict) or value.get("schema_version") != 1
            or value.get("stage") not in STAGES or not isinstance(value.get("receipts"), list)
            or not isinstance(value.get("identity"), dict) or "intent" not in value):
        raise Blocked(f"invalid delivery record: {path.name}")
    if "abandonment" in value:
        try:
            check_abandonment(value)
        except (Blocked, TypeError, ValueError) as error:
            raise Blocked(f"invalid delivery record: {path.name}") from error
    return value


def settlement_room(record: dict[str, Any]) -> int:
    """Return how many bytes the writes that settle an open guarded request can still add.

    They add values of a fixed length and copies of what is measured here: the intent once, and every
    other value a few times. A record without an open guarded request needs no room.
    """
    operations, effects = record.get("recovery_operations"), record.get("pending_provider_effects")
    if not effects or not isinstance(operations, dict):
        return 0
    waiting = [row.get("operation") for row in operations.values()
               if isinstance(row, dict) and row.get("evidence") is None]
    if not waiting:
        return 0
    pulls = [entry["pull"] for row in record["receipts"] if row.get("stage") == "development"
             for entry in row["evidence"].get("stack", ())]
    return (SETTLEMENT_BYTES + 2 * len(json.dumps(record["intent"]))
            + 8 * len(json.dumps([record["identity"], effects, waiting, pulls])))


def record_digest(record: dict[str, Any]) -> str:
    """Digest the canonical record bytes, excluding the terminal disposition."""
    body = {name: item for name, item in record.items() if name != "abandonment"}
    data = json.dumps(body, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()
    return hashlib.sha256(data).hexdigest()


def check_reason(reason: Any) -> str:
    if not isinstance(reason, str) or not reason.strip() or len(reason) > REASON_LIMIT:
        raise Blocked("abandonment reason must be nonempty text within the length limit")
    return reason


def check_evidence(evidence: Any) -> dict[str, list[str]]:
    if (not isinstance(evidence, dict) or set(evidence) != {"references", "gaps"}
            or any(not isinstance(rows, list) or any(not isinstance(row, str) or not row.strip() for row in rows)
                   for rows in evidence.values())):
        raise Blocked("abandonment evidence must list references and gaps as nonempty text")
    return {name: list(rows) for name, rows in evidence.items()}


def check_confirmation(record: dict[str, Any], reason: str, confirmation: Any) -> None:
    expected = {"action": "abandon", "record_digest": record_digest(record), "reason": reason}
    if confirmation != expected:
        raise Blocked("abandonment confirmation does not match the exact record digest and reason")


def check_abandonment(record: dict[str, Any]) -> None:
    value = record["abandonment"]
    keys = {"schema_version", "identity", "record_digest", "reason", "abandoned_at", "confirmation", "evidence"}
    if (not isinstance(value, dict) or set(value) != keys or value["schema_version"] != 1
            or value["identity"] != record["identity"] or value["record_digest"] != record_digest(record)
            or not isinstance(value["abandoned_at"], str) or not TIMESTAMP.fullmatch(value["abandoned_at"])):
        raise Blocked("invalid abandonment disposition")
    check_reason(value["reason"])
    check_confirmation(record, value["reason"], value["confirmation"])
    check_evidence(value["evidence"])


def load_filed_record(path: Path) -> dict[str, Any]:
    """Load a record and require the file name that its identity gives."""
    record = load_record(path)
    try:
        key = hashlib.sha256(
            json.dumps(record["identity"], sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    except (TypeError, ValueError) as error:
        raise Blocked(f"invalid delivery record: {path.name}") from error
    if path.name != f"{key}.json":
        raise Blocked(f"delivery record identity differs from its filename: {path.name}")
    return record


def is_unresolved(record: dict[str, Any]) -> bool:
    return "abandonment" not in record and (
        record["intent"] is not None or bool(record.get("pending_provider_effects")))


def blocker_entry(path: Path, record: dict[str, Any]) -> dict[str, Any]:
    identity, intent = record["identity"], record["intent"]
    effects = record.get("pending_provider_effects") or {}
    return {
        "identity": {name: identity.get(name) for name in ("spec", "base", "origin", "repository_id")},
        "stage": record["stage"],
        "intent": None if intent is None else {
            "operation": intent.get("operation") if isinstance(intent, dict) else None},
        "pending_provider_effects": sorted(effects) if isinstance(effects, dict) else [],
        "digest": file_digest(path),
        "record": path.name,
    }


def blocker_order(row: dict[str, Any]) -> tuple[str, ...]:
    return (*(str(row["identity"][name]) for name in ("spec", "base", "origin")), row["record"])


def unresolved_deliveries(common_dir: Path) -> list[dict[str, Any]]:
    """List every record with an intent or pending provider effect, without any write."""
    entries = []
    for path in (common_dir / GATE_DIRECTORY).glob("*.json"):
        record = load_filed_record(path)
        if is_unresolved(record):
            entries.append(blocker_entry(path, record))
    return sorted(entries, key=blocker_order)


def describe_blocker(entry: dict[str, Any]) -> str:
    who = entry["identity"]
    intent = entry["intent"]["operation"] if entry["intent"] else "none"
    return (f"{who['spec']} (target {who['base']}, stage {entry['stage']}, intent {intent}, "
            f"pending provider effects {len(entry['pending_provider_effects'])})")


def first_blocker(common_dir: Path) -> str:
    rows = unresolved_deliveries(common_dir)
    return f": {describe_blocker(rows[0])}" if rows else ""


@dataclass(frozen=True)
class Work:
    """What a session or a publication request is about to touch."""

    operation: str
    root: Path
    spec: str | None = None
    key: str | None = None
    origin: str | None = None
    base: str | None = None
    number: int | None = None
    branch: str | None = None


# A writer has no record of its own, a start creates one, and a resume continues one.
SESSION_OPERATIONS = ("write", "start", "resume")
# A publication names a pull request or a branch, and a merge also changes its base.
PUBLICATION_OPERATIONS = ("publish", "merge")


def checkout_name(root: Path, common_dir: Path) -> str:
    """Return the Git directory of a checkout below the common directory, which a move does not change."""
    return Path(git(root, "rev-parse", "--absolute-git-dir")).resolve().relative_to(common_dir).as_posix()


def same_checkout(root: Path, common_dir: Path, path: Path, record: dict[str, Any]) -> bool:
    """Compare checkouts by directory, and follow one that provably moved to another path."""
    recorded = record.get("root")
    if not isinstance(recorded, str) or recorded == str(root):
        return True
    try:
        if os.path.samefile(root, recorded):
            return True
        present = True
    except OSError:
        present = False
    name, own, written = record.get("checkout"), checkout_name(root, common_dir), path.stat().st_mtime_ns
    if own == ".":
        return name == own
    entry = common_dir / own
    try:
        # Git writes this file once, and it can give the name of a removed worktree to a newer one.
        created = (entry / "commondir").stat().st_mtime_ns
        if created > written:
            return False
        if isinstance(name, str):
            return name == own
        known = entry / os.fsdecode((entry / "gitdir").read_bytes()).strip()
        # Repair and the record can share a filesystem clock tick. For a tie,
        # require the registration to predate both as well as the original name match.
        updated = (entry / "gitdir").stat().st_mtime_ns
        moved = updated > written or (updated == written and created < written)
    except OSError:
        return False
    # An earlier record holds only a path. Git still knows it after a move by hand. After a move or repair
    # by Git the worktree keeps the name of its first directory, and Git wrote its path after the record.
    return not present and (Path(os.path.normpath(known)).parent == Path(recorded) or moved and re.fullmatch(
        re.escape(re.sub(r"[^\w.]", "-", Path(recorded).name)) + r"\d*", entry.name) is not None)


def touches_specification(work: Work, record: dict[str, Any]) -> bool:
    recorded = record.get("root")
    other_root = Path(recorded) if isinstance(recorded, str) else work.root
    names = (record["identity"].get("spec"), record.get("spec_current"))
    return work.spec is not None and any(
        same_specification(work.root, work.spec, other_root, name) for name in names if isinstance(name, str))


def closure_branches(record: dict[str, Any]) -> set[str]:
    """Return the branches of all closures of an open delivery, also those that do not exist yet."""
    intent, attempts = record.get("intent"), record.get("closure_attempts")
    if not isinstance(intent, dict):
        return set()
    rows = [intent.get("publication"), *(attempts if isinstance(attempts, list) else [])]
    return {row["branch"] for row in rows if isinstance(row, dict) and isinstance(row.get("branch"), str)}


def reserved_branches(common_dir: Path, own_key: str) -> set[str]:
    """Return the closure branches of the other open deliveries. An unreadable record names none."""
    branches: set[str] = set()
    for path in (common_dir / GATE_DIRECTORY).glob("*.json"):
        try:
            record = load_filed_record(path)
        except Blocked:
            continue
        if path.name != f"{own_key}.json" and "abandonment" not in record:
            branches |= closure_branches(record)
    return branches


def touches_publication(work: Work, record: dict[str, Any]) -> bool:
    """Compare a request with the pending effects and the closure branches of another delivery."""
    effects = record.get("pending_provider_effects") or {}
    identity = record["identity"]
    if identity.get("origin") != work.origin:
        return False
    if work.branch in closure_branches(record):
        return True
    if not effects:
        return False
    if not isinstance(effects, dict) or not all(isinstance(effect, dict) for effect in effects.values()):
        return True
    return any(
        work.number is not None and effect.get("number") == work.number
        or work.branch is not None and effect.get("branch") == work.branch
        or work.operation == "merge" and effect.get("action") != "retarget" and identity.get("base") == work.base
        for effect in effects.values())


def overlap(common_dir: Path, work: Work) -> str | None:
    """Name the record of another delivery that stops this work, or return None.

    An unresolved delivery stops sessions for its specification and in its checkout, requests for
    the pull request or branch of its pending effect or for a branch of its closures, and
    merges into the base of its pending merge. A specification belongs to one delivery, so any
    other record of it stops a delivery.
    An unreadable record can hide each of these, so it stops new deliveries and merges.
    A recovery session does not ask: it only opens the record that it names.
    """
    if work.operation not in SESSION_OPERATIONS + PUBLICATION_OPERATIONS:
        raise ValueError("unknown operation")
    unreadable, blockers, claimed = [], [], False
    for path in (common_dir / GATE_DIRECTORY).glob("*.json"):
        try:
            record = load_filed_record(path)
        except Blocked as error:
            unreadable.append(str(error))
            continue
        if path.name == f"{work.key}.json" or "abandonment" in record:
            continue
        if work.operation in PUBLICATION_OPERATIONS:
            stops = touches_publication(work, record)
        else:
            same = touches_specification(work, record)
            stops = is_unresolved(record) and (same or same_checkout(work.root, common_dir, path, record))
            claimed = claimed or same and work.operation != "write"
        if stops:
            blockers.append(blocker_entry(path, record))
    if unreadable and work.operation in ("start", "merge"):
        return min(unreadable)
    if blockers:
        return f"another delivery has an unresolved operation: {describe_blocker(min(blockers, key=blocker_order))}"
    return "spec already belongs to a delivery with a different target or origin" if claimed else None


def refuse_overlap(common_dir: Path, work: Work) -> None:
    reason = overlap(common_dir, work)
    if reason is not None:
        raise Blocked(reason)


def check_starting_tip(binding: Binding, live_tip: str) -> None:
    """Admit a target that advanced from the recorded starting tip and no other movement."""
    if live_tip == binding.starting_tip:
        return
    try:
        git(binding.root, "merge-base", "--is-ancestor", binding.starting_tip, live_tip)
    except Blocked as error:
        raise Blocked(f"live target {live_tip} is not a proven descendant of the starting target generation "
                      f"{binding.starting_tip}") from error


def interrupted_spec_archive(root: Path, value: dict[str, Any]) -> str | None:
    """Recognize a canonical archive alias only when Finalization recorded it."""
    if value.get("stage") != "finalization" or not isinstance(value.get("intent"), dict):
        return None
    original = root / value["identity"]["spec"]
    archived = original.parent / "completed" / original.name
    if original.exists() or not archived.is_file():
        return None
    original_task = Path(value["intent"].get("task", ""))
    if original_task.parent != root / ".ai/tasks/todo":
        raise Blocked("interrupted Finalization task escapes the recorded project")
    from finalization_archive import identity, journal_path, validate_journal

    path = journal_path(root, identity(root, original_task))
    if not path.is_file():
        return None
    document = validate_journal(root, path)
    plan = document.get("archive_intent", {})
    if (document.get("spec_original") != str(original) or plan.get("move_spec") is not True
            or plan.get("spec_destination") != str(archived)):
        raise Blocked("interrupted spec archive does not match the Finalization plan")
    spec, relative = specification(root, archived)
    allowed = {document.get("manifest", {}).get("spec_sha256")}
    allowed.update(row["after_sha256"] for row in plan.get("moving_links", []) if row.get("kind") == "spec")
    if file_digest(spec) not in allowed:
        raise Blocked("interrupted spec archive bytes differ from Finalization evidence")
    return relative


def lookup_delivery(
    work: Path, selected: str | Path, base: str, origin: str, authoritative_tip: str,
    *, repository_id: int | None = None,
) -> tuple[Binding, dict]:
    """Locate the original binding without claiming interrupted changes are accepted."""
    root, common_dir, configured_origin = repository(work, origin)
    if not OID.fullmatch(authoritative_tip) or upstream_tip(root, base) != authoritative_tip:
        raise Blocked("target tip does not match authoritative origin")
    relative = spec_selector(root, selected).relative_to(root).as_posix()
    candidates = []
    unreadable = []
    for path in (common_dir / "orchestrail-delivery").glob("*.json"):
        try:
            value = load_record(path)
        except Blocked as error:
            unreadable.append(str(error))
            continue
        identity = value.get("identity")
        if not isinstance(identity, dict):
            raise Blocked("invalid persisted delivery identity")
        if value.get("root") != str(root):
            continue
        original = identity.get("spec")
        if not isinstance(original, str):
            raise Blocked("invalid persisted delivery spec")
        archived = Path(original).parent / "completed" / Path(original).name
        if relative not in {original, value.get("spec_current"), archived.as_posix()}:
            continue
        current = value.get("spec_current") or interrupted_spec_archive(root, value) or original
        if relative in {original, current}:
            candidates.append((path, value, current))
    live = [row for row in candidates if "abandonment" not in row[1]]
    if not live and candidates:
        raise Blocked("the delivery for this spec was abandoned and cannot be resumed")
    candidates = live
    if len(candidates) != 1:
        detail = f"; {min(unreadable)}" if unreadable else ""
        raise Blocked(f"no unique delivery binding for the requested spec{detail}")
    path, value, current_path = candidates[0]
    identity = value["identity"]
    if identity.get("base") != base or identity.get("origin") != configured_origin:
        raise Blocked("delivery binding has a different target or origin")
    if identity.get("repository_id") != repository_id:
        raise Blocked("delivery binding has a different authoritative repository ID")
    if value["stage"] != "closure" or len(value.get("closure_attempts", [])) < 2:
        current, _ = specification(root, current_path)
        check_spec(current)
    # Otherwise the files are in the first closure commit, and the branch of a later closure may lack them.
    binding = Binding(
        root, common_dir, configured_origin, identity["spec"], base,
        value["starting_tip"], value["original_digest"], value["original_blob"], repository_id,
        identity.get("run"),
    )
    if path.name != f"{binding.key}.json":
        raise Blocked("delivery record filename differs from its immutable binding")
    return binding, value


def resume(
    work: Path, selected: str | Path, base: str, origin: str, authoritative_tip: str,
    *, repository_id: int | None = None,
) -> Binding:
    binding, value = lookup_delivery(work, selected, base, origin, authoritative_tip, repository_id=repository_id)
    if value["stage"] in STARTING_STAGES:
        check_starting_tip(binding, authoritative_tip)
    # A confirmed merge is checked under the policy that the delivery accepted, not that of a newer base.
    if (value.get("testing_policy") is not None and not value.get("pending_provider_effects")
            and "merged" not in (value["intent"] or {})):
        from testing_policy import verify
        verify(binding, value, authoritative_tip)
    return binding


@dataclass(frozen=True)
class Recovery:
    """The exact persisted binding plus the separately requested spec and target."""

    binding: Binding
    requested: dict[str, Any] | None = None
    replay: bool = False


RECORD_KEY = re.compile(r"[0-9a-f]{64}")


def recover(
    work: Path, key: str, *, base: str, origin: str, repository_id: int | None = None,
    requested: dict[str, Any] | None = None, replay: bool = False,
) -> Recovery:
    """Resolve one unresolved record by its exact identity key without any write.

    A replay may name a durably abandoned record, only to report its stored disposition.
    """
    root, common_dir, configured_origin = repository(work, origin)
    if not isinstance(key, str) or not RECORD_KEY.fullmatch(key):
        raise Blocked("invalid delivery record key")
    path = common_dir / "orchestrail-delivery" / f"{key}.json"
    if not path.is_file() and not path.is_symlink():
        raise Blocked("no delivery record for the requested key")
    record = load_record(path)
    identity = record["identity"]
    try:
        actual = hashlib.sha256(json.dumps(identity, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    except (TypeError, ValueError) as error:
        raise Blocked(f"invalid delivery record: {path.name}") from error
    if actual != key:
        raise Blocked(f"delivery record identity differs from its filename: {path.name}")
    if record.get("root") != str(root):
        raise Blocked("delivery record belongs to a different checkout")
    if "abandonment" in record and not replay:
        raise Blocked("the delivery was abandoned and cannot be recovered")
    if identity.get("origin") != configured_origin:
        raise Blocked("delivery binding has a different origin")
    if identity.get("repository_id") != repository_id:
        raise Blocked("delivery binding has a different authoritative repository ID")
    if identity.get("base") != base:
        raise Blocked("delivery binding has a different target branch")
    try:
        binding = Binding(
            root, common_dir, configured_origin, identity["spec"], base, record["starting_tip"],
            record["original_digest"], record["original_blob"], repository_id, identity.get("run"),
        )
    except KeyError as error:
        raise Blocked(f"invalid delivery record: {path.name}") from error
    return Recovery(binding, None if requested is None else dict(requested), replay)


def recovery_for_key(work: Path, key: str, requested: dict[str, Any]) -> Recovery:
    """Bind a recovery to the stored identity of one record, keeping the request separate."""
    root, common_dir = working_repository(work)
    if not isinstance(key, str) or not RECORD_KEY.fullmatch(key):
        raise Blocked("invalid delivery record key")
    path = common_dir / "orchestrail-delivery" / f"{key}.json"
    if not path.is_file() and not path.is_symlink():
        raise Blocked("no delivery record for the requested key")
    identity = load_record(path)["identity"]
    return recover(root, key, base=identity.get("base"), origin=str(requested["origin"]),
                   repository_id=identity.get("repository_id"), requested=requested, replay=True)


CREDENTIAL = re.compile(
    r"(?i)(?:authorization\s*:|bearer\s+[a-z0-9._~+/=-]{8,}|-----begin [a-z ]*private key|"
    r"\bgh[pousr]_[a-z0-9]{20,}|\bgithub_pat_[a-z0-9_]{20,}|\bsk-[a-z0-9_-]{16,}|\bAKIA[0-9A-Z]{16}\b|"
    r"\b(?:password|passwd|secret|token|api[_-]?key)\s*[=:]\s*\S{6,})")


def refuse_credentials(*values: Any) -> None:
    """Refuse text that looks like a credential before it is stored verbatim."""
    for value in values:
        rows = value if isinstance(value, list) else list(value.values()) if isinstance(value, dict) else [value]
        for row in rows:
            if isinstance(row, (list, dict)):
                refuse_credentials(row)
            elif isinstance(row, str) and CREDENTIAL.search(row):
                raise Blocked("abandonment text looks like a credential and was not stored")


def check_authorization(record: dict[str, Any], key: str, action: str, value: Any) -> str | None:
    """Accept only live owner evidence that names this record, its digest and the action.

    Returns the authorized reason for an abandonment.
    """
    keys = {"action", "record", "record_digest"} | ({"reason"} if action == "abandon" else set())
    if (not isinstance(value, dict) or set(value) != keys or value["action"] != action
            or value["record"] != key or value["record_digest"] != record_digest(record)):
        raise Blocked(f"{action} requires live owner authorization naming this record, its digest and the action")
    return check_reason(value["reason"]) if action == "abandon" else None


class WriterLease:
    """Hold the compatibility gate exclusively, as earlier session versions do."""

    def __init__(self, common_dir: Path) -> None:
        self.directory = common_dir / GATE_DIRECTORY
        self.descriptor: int | None = None

    def __enter__(self) -> Self:
        self.descriptor = exclusive_gate(self.directory.parent)
        return self

    def __exit__(self, *unused: object) -> None:
        if self.descriptor is not None:
            os.close(self.descriptor)
            self.descriptor = None

    def require_resolved(self) -> None:
        for path in self.directory.glob("*.json"):
            if is_unresolved(load_record(path)):
                raise Blocked("delivery has an unresolved operation in the Git common directory"
                              + first_blocker(self.directory.parent))


class SessionLease(WriterLease):
    """Hold the locks of one session: the shared gate, its worktree and its specification."""

    def __init__(self, root: Path, common_dir: Path, spec: str | None = None) -> None:
        super().__init__(common_dir)
        self.root = root
        self.spec = spec
        self.locks = SessionLocks([(root, common_dir)], spec=spec)

    def __enter__(self) -> Self:
        self.locks.__enter__()
        from delivery_workspace import refuse_unfinished
        try:
            for root, common_dir in self.locks.checkouts:
                refuse_unfinished(common_dir, root)
        except BaseException:
            self.locks.release()
            raise
        self.descriptor = self.locks.gate
        return self

    def __exit__(self, *unused: object) -> None:
        self.descriptor = None
        self.locks.release()

    def require_resolved(self) -> None:
        refuse_overlap(self.directory.parent, Work("write", self.root, self.spec))


class ProjectLease(SessionLease):
    """Hold the session locks of every participating repository below a project root."""

    def __init__(self, project: Path, checkouts: list[tuple[Path, Path]], spec: str | None = None) -> None:
        self.locks = SessionLocks(checkouts, spec=spec, project=project)
        WriterLease.__init__(self, self.locks.checkouts[0][1])
        self.root = project
        self.spec = spec

    def require_resolved(self) -> None:
        for root, common_dir in self.locks.checkouts:
            refuse_overlap(common_dir, Work("write", root))


class Lease(SessionLease):
    """Persist exact stage intents while holding the locks of the delivery."""

    def __init__(self, binding: Binding, *, allow_abandoned: bool = False) -> None:
        super().__init__(binding.root, binding.common_dir, binding.spec)
        self.binding = binding
        self.allow_abandoned = allow_abandoned
        self.path = self.directory / f"{binding.key}.json"

    def __enter__(self) -> Self:
        super().__enter__()
        try:
            operation = "resume" if self.path.exists() else "start"
            refuse_overlap(self.directory.parent,
                           Work(operation, self.binding.root, self.binding.spec, self.binding.key))
            if operation == "resume":
                if "abandonment" in self.read() and not self.allow_abandoned:
                    raise Blocked("this delivery was abandoned; a later run needs a distinct run identity")
                self.check_workspace()
            else:
                from delivery_workspace import workspace_for_delivery
                workspace = workspace_for_delivery(self.directory.parent, self.locks.spec, self.root)
                check_spelling(self.binding.root, self.binding.root / self.binding.spec)
                self.write({
                    "schema_version": 1,
                    "identity": self.binding.identity,
                    "root": str(self.binding.root),
                    "starting_tip": self.binding.starting_tip,
                    "original_digest": self.binding.original_digest,
                    "original_blob": self.binding.original_blob,
                    "testing_policy": None,
                    "stage": STAGES[0],
                    "intent": None,
                    "receipts": [],
                    "pending_provider_effects": {},
                    "checkout": checkout_name(self.binding.root, self.binding.common_dir),
                    **({} if workspace is None else {"workspace": workspace}),
                })
        except BaseException:
            super().__exit__()
            raise
        return self

    def check_workspace(self) -> None:
        """Stop when the workspace record that the delivery names does not lead to this checkout."""
        name = self.read().get("workspace")
        if name is not None:
            from delivery_workspace import workspace_for_delivery
            if workspace_for_delivery(self.directory.parent, self.locks.spec, self.root) != name:
                raise Blocked(f"the delivery needs its workspace record {name}, which is missing or ended")

    def read(self) -> dict[str, Any]:
        if self.descriptor is None:
            raise Blocked("delivery lease is not active")
        value = load_record(self.path)
        if value.get("identity") != self.binding.identity or value.get("root") != str(self.binding.root):
            raise Blocked("delivery identity or checkout changed")
        return value

    def write(self, value: dict[str, Any], *, settling: bool = False) -> None:
        """Replace the record. Only a write that settles a guarded request may use the room kept for it."""
        if self.descriptor is None:
            raise Blocked("delivery lease is not active")
        if self.path.exists() and "abandonment" in load_record(self.path):
            raise Blocked("an abandoned delivery is terminal and cannot be overwritten")
        data = (json.dumps(value, allow_nan=False, sort_keys=True) + "\n").encode()
        room = 0 if settling else settlement_room(value)
        if room and len(data) + room > RECORD_LIMIT:
            raise Blocked("the delivery record has no room left to settle a guarded provider request")
        if len(data) > RECORD_LIMIT:
            raise Blocked("delivery record exceeds byte limit")
        replace_durably(self.path, data)

    def begin(self, stage: str, intent: dict[str, Any]) -> None:
        current = self.read()
        if current["stage"] != stage or stage == STAGES[-1]:
            raise Blocked("delivery stage does not accept this operation")
        if not intent:
            raise Blocked("delivery operation has no intent")
        if current["intent"] == intent:
            return
        if current["intent"] is not None:
            raise Blocked("unresolved operation requires reconciliation")
        if stage == "development" and "testing_policy" in current:
            from testing_policy import resolve, verify
            current["testing_policy"] = resolve(
                self.binding, self.binding.starting_tip, intent.get("reviewed_digest", ""),
            ) or "off"
            verify(self.binding, current)
        current["intent"] = intent
        self.write(current)

    def extend(self, stage: str, verified: dict[str, Any], additions: dict[str, Any]) -> None:
        current = self.read()
        if current["stage"] != stage or current["intent"] != verified or verified.keys() & additions.keys():
            raise Blocked("intent changed before the verified checkpoint extension")
        current["intent"] = {**verified, **additions}
        self.write(current, settling=True)

    @staticmethod
    def provider_key(operation: dict[str, Any]) -> str:
        identity = json.dumps(operation, sort_keys=True, separators=(",", ":"), allow_nan=False)
        return hashlib.sha256(identity.encode()).hexdigest()

    def provider_retry_deadline(self, operation: dict[str, Any]) -> float:
        deadlines = self.read().get("provider_retry_deadlines", {})
        return deadlines.get(self.provider_key(operation), 0.0)

    def merge_recovery(self, current: dict[str, Any], records: list[dict[str, Any]] | None, *, settled: bool) -> None:
        """Put finished recovery records of pending effects into the value that is written next.

        Each one is the first or the next revision of its operation, and it is settled exactly when
        the same write clears the effect.
        """
        if not records and (records is None or isinstance(records, list)):
            return
        saved = current.get("recovery_operations", {})
        if not isinstance(records, list) or not isinstance(saved, dict):
            raise Blocked("recovery records need a list and readable saved operations")
        merged = dict(saved)
        for record in records:
            try:
                json.dumps(record, allow_nan=False)
                identity = json.dumps(record["identity"], ensure_ascii=False, sort_keys=True, separators=(",", ":"))
                key = hashlib.sha256(identity.encode()).hexdigest()
                payload, revision = record["operation"]["payload_digest"], record["revision"]
                following = saved[key]["revision"] + 1 if key in saved else 1
                pending = payload in current["pending_provider_effects"]
                changed = (record["evidence"] is not None) == settled
            except (TypeError, ValueError, KeyError, RecursionError) as error:
                raise Blocked("a recovery record is unreadable") from error
            if not pending or not changed:
                raise Blocked("a recovery record does not fit the provider effect")
            if merged.get(key) is not saved.get(key) or type(revision) is not int or (
                    revision != following and record != saved.get(key)):
                raise Blocked("a recovery record does not follow the saved revision")
            merged[key] = record
        current["recovery_operations"] = merged

    def provider_pending(
        self, operation: dict[str, Any], pending: bool | None = None, *, retry_not_before: float | None = None,
        confirmed_transient: bool = False, recovery: list[dict[str, Any]] | None = None,
    ) -> bool:
        """Bind unresolved effects and confirmed provider delays across process loss."""
        current = self.read()
        key = self.provider_key(operation)
        effects = current.setdefault("pending_provider_effects", {})
        if pending is None:
            return key in effects
        deadlines = current.setdefault("provider_retry_deadlines", {})
        repeated = False
        if pending:
            repeated = bool(recovery) and list(effects) == [key]
            if current["stage"] != operation.get("stage") or current["intent"] is None or effects and not repeated:
                raise Blocked("provider effect has no unique current stage intent")
            effects[key] = operation
            deadlines.pop(key, None)
            self.merge_recovery(current, recovery, settled=False)
        else:
            self.merge_recovery(current, recovery, settled=True)
            if confirmed_transient:
                current.setdefault("recovered_errors", []).append({
                    "operation": operation, "outcome": "transient-no-effect", "retry_not_before": retry_not_before,
                })
            if retry_not_before is not None:
                if key not in effects:
                    raise Blocked("the confirmed provider delay lacks a pending operation")
                deadlines[key] = retry_not_before
            effects.pop(key, None)
        self.write(current, settling=repeated)
        return pending

    def accept(
        self, stage: str, receipt: dict[str, Any], *,
        advance: bool = True, current_spec: Path | None = None, recovery: list[dict[str, Any]] | None = None,
    ) -> None:
        current = self.read()
        self.merge_recovery(current, recovery, settled=True)
        if current["stage"] != stage or current["intent"] is None or not receipt:
            raise Blocked("no matching stage intent to accept")
        if current_spec is not None:
            _, relative = specification(self.binding.root, current_spec)
            original = Path(self.binding.spec)
            archive = (original.parent / "completed" / original.name).as_posix()
            if stage != "finalization" or relative not in {self.binding.spec, archive}:
                raise Blocked("spec relocation is outside the accepted repository scope")
            current["spec_current"] = relative
        current["receipts"].append({"stage": stage, "intent": current["intent"], "evidence": receipt})
        if advance:
            current["stage"] = STAGES[STAGES.index(stage) + 1]
        current["intent"] = None
        current["pending_provider_effects"] = {}
        current["provider_retry_deadlines"] = {}
        self.write(current)

    def abandon(
        self, reason: str, confirmation: dict[str, Any] | None, *, evidence: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Persist the terminal disposition for the exact record, or replay the durable one."""
        current = self.read()
        check_reason(reason)
        stored = current.get("abandonment")
        if stored is not None:
            if reason != stored["reason"] or confirmation != stored["confirmation"]:
                raise Blocked("delivery is already abandoned with a different reason or confirmation")
            return stored
        check_confirmation(current, reason, confirmation)
        gathered = check_evidence({"references": [], "gaps": []} if evidence is None else evidence)
        if current.get("pending_provider_effects"):
            raise Blocked("a pending provider effect blocks abandonment until it is reconciled")
        disposition = {
            "schema_version": 1, "identity": current["identity"], "record_digest": record_digest(current),
            "reason": reason, "abandoned_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "confirmation": confirmation, "evidence": gathered,
        }
        self.write({**current, "abandonment": disposition})
        return disposition


class RecoveryLease(Lease):
    """Hold the session locks for one existing record; never create or overlap."""

    def __init__(self, recovery: Recovery) -> None:
        super().__init__(recovery.binding)
        self.recovery = recovery

    def __enter__(self) -> Self:
        SessionLease.__enter__(self)
        try:
            if not self.path.is_file():
                raise Blocked("no delivery record for the recovery binding")
            if "abandonment" in self.read() and not self.recovery.replay:
                raise Blocked("the delivery was abandoned and cannot be recovered")
        except BaseException:
            SessionLease.__exit__(self)
            raise
        return self
