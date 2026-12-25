"""Numbers of specifications, decision records and bugfix tasks: reservation and collision check.

Every kind has its own sequence. A reservation reads all sources while it holds the allocation
lock, so two runs never receive one number. The collision check only reads local Git objects.
"""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass
import json
import os
from pathlib import Path
import re
from typing import Any

from delivery_locks import LOCATIONS, SessionLocks, check_directory, open_private
from delivery_state import (
    OID, RECORD_LIMIT, TIMESTAMP, Blocked, git, git_bytes, replace_durably, sync_directory, working_repository,
)
from delivery_workspace import WorkspaceRefused, registrations, timestamp


ALLOCATION_DIRECTORY = "orchestrail-allocations"
DIRECTORIES = {
    "spec": tuple(path.as_posix() for path in LOCATIONS[0]), "adr": (".ai/adr",),
    "bugfix": tuple(path.as_posix() for path in LOCATIONS[1]),
}
KINDS = tuple(DIRECTORIES)
WIDTH = {"spec": 3, "adr": 4, "bugfix": 3}
# A name from Git can hold any bytes, line breaks included. No file system stores longer numbers.
FILE_NAME = re.compile(r"([0-9]{1,255})-(.+)\.md", re.DOTALL)
TASK_NAME = re.compile(r"(?:task-|fix-)?([0-9]{1,255})-(.+)", re.DOTALL)
# A date at the start of a name says when it was written, so its year is no number.
DATE = re.compile(r"(?:19|20)[0-9]{2}-(?:0[1-9]|1[0-2])-(?:0[1-9]|[12][0-9]|3[01])(?![0-9])")
PHASE = re.compile(r"-p[0-9]+\Z")
SLUG = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")
SLUG_LIMIT = 100
FIELDS = {"number", "slug", "worktree", "reserved_at"}
READ_SECONDS = 60


@dataclass(frozen=True)
class Entry:
    """One numbered file, or the directory of one task."""

    kind: str
    number: int
    name: str
    path: str


@dataclass(frozen=True)
class Collision:
    """A number that a stack adds and that the base holds under another name."""

    kind: str
    number: int
    added: str
    existing: str


def numbered_entry(kind: str, directory: str, name: str, form: str) -> Entry | None:
    """Return the entry that a directory item of a form (tree, link or blob) is, or None."""
    match = (TASK_NAME if kind == "bugfix" else FILE_NAME).fullmatch(name)
    if match is None or DATE.match(name, match.start(1)) or form == ("blob" if kind == "bugfix" else "tree"):
        return None
    return Entry(kind, int(match[1]), match[2], f"{directory}/{name}")


# Entries in commits


def read_objects(root: Path, option: str, names: list[str]) -> bytes:
    """Read objects in one Git command, which may not fetch the missing ones of a partial clone."""
    try:
        return git_bytes(root, "-c", "protocol.allow=never", "cat-file", option, timeout=READ_SECONDS,
                         data="".join(f"{name}\n" for name in names).encode())
    except Blocked as error:
        raise Blocked(f"cannot read the Git objects of {root}; fetch missing ones or check them with `git "
                      "fsck`, and repeat the command") from error


def tree_items(content: bytes, width: int) -> Iterator[tuple[str, str]]:
    """Yield the name and the form of every item in the bytes of a Git tree."""
    forms = {b"40000": "tree", b"160000": "tree", b"120000": "link"}
    position = 0
    while position < len(content):
        end = content.index(b"\0", position)
        mode, _, name = content[position:end].partition(b" ")
        yield os.fsdecode(name), forms.get(mode, "blob")
        position = end + 1 + width


def committed_entries(root: Path, commits: dict[str, str], kinds: tuple[str, ...] = KINDS) -> dict[str, list[Entry]]:
    """Return the entries of each commit. The values say where a commit comes from.

    Two Git commands read any number of commits, and equal directories are read once.
    """
    if not commits:
        return {}
    places = [(kind, directory) for kind in kinds for directory in DIRECTORIES[kind]]
    names = [f"{commit}{suffix}" for commit in commits
             for suffix in ("^{tree}", *(f":{directory}" for _, directory in places))]
    rows = iter(read_objects(root, "--batch-check=%(objectname) %(objecttype)", names).decode().splitlines())
    found: dict[str, list[tuple[str, str, str]]] = {}
    for commit, source in commits.items():
        if not next(rows).endswith(" tree"):
            raise Blocked(f"cannot read the commit {commit} of {source}; fetch it or repair {source}, and repeat "
                          "the command")
        found[commit] = [(kind, directory, row.split(" ")[0]) for kind, directory in places
                         if (row := next(rows)).endswith(" tree")]
    trees = list(dict.fromkeys(tree for places in found.values() for _, _, tree in places))
    data, position, items = read_objects(root, "--batch", trees) if trees else b"", 0, {}
    for tree in trees:
        start = data.index(b"\n", position) + 1
        size = int(data[position:start].split()[2])
        items[tree] = list(tree_items(data[start:start + size], len(tree) // 2))
        position = start + size + 1
    return {commit: [entry for kind, directory, tree in rows for name, form in items[tree]
                     if (entry := numbered_entry(kind, directory, name, form))]
            for commit, rows in found.items()}


# Reservations


def listed_entries(checkout: str, kind: str) -> Iterator[Entry]:
    """Yield the entries in the files of one worktree. A missing directory holds none."""
    for directory in DIRECTORIES[kind]:
        path = Path(checkout, directory)
        try:
            with os.scandir(path) as items:
                for item in items:
                    form = ("link" if item.is_symlink() else
                            "tree" if item.is_dir(follow_symlinks=False) else "blob")
                    if entry := numbered_entry(kind, directory, item.name, form):
                        yield entry
        except (FileNotFoundError, NotADirectoryError):
            continue
        except OSError as error:
            raise Blocked(f"cannot list {path} ({error.strerror}), so its numbers are unknown; make the directory "
                          "readable and repeat the reservation") from error


def known_numbers(root: Path, kind: str) -> Iterator[int]:
    """Yield the numbers of a kind in every worktree, local branch and origin branch."""
    commits = {}
    for row in git(root, "for-each-ref", "--format=%(objectname) %(refname)", "refs/heads",
                   "refs/remotes/origin").split("\n"):
        commit, _, reference = row.partition(" ")
        if commit:
            commits.setdefault(commit, reference)
    for worktree in registrations(root):
        for entry in listed_entries(worktree["path"], kind):
            yield entry.number
        # The commit still counts when the directory is missing or shows only a part of it.
        if worktree.get("HEAD", "").strip("0"):
            commits.setdefault(worktree["HEAD"], f"the worktree {worktree['path']}")
    for entries in committed_entries(root, commits, (kind,)).values():
        for entry in entries:
            yield entry.number


def valid_reservation(value: Any) -> bool:
    return (isinstance(value, dict) and set(value) == FIELDS and type(value["number"]) is int and value["number"] > 0
            and isinstance(value["slug"], str) and SLUG.fullmatch(value["slug"]) is not None
            and isinstance(value["worktree"], str) and Path(value["worktree"]).is_absolute()
            and isinstance(value["reserved_at"], str) and TIMESTAMP.fullmatch(value["reserved_at"]) is not None)


def load_reservations(path: Path) -> list[dict[str, Any]]:
    """Read the reservations of one kind. A file or directory that is unsafe or damaged stops the caller."""
    try:
        check_directory(path.parent, "reservation directory")
        descriptor = open_private(path, os.O_RDONLY, "reservation file")
    except FileNotFoundError:
        return []
    except (Blocked, OSError) as error:
        raise Blocked(f"the reservations in {path} cannot be trusted: {path.parent} has to be a directory with mode "
                      "0700 and the file a regular file with mode 0600, both owned by you and no links; restore that "
                      "and keep the content") from error
    try:
        with os.fdopen(descriptor, "rb") as stream:
            data = stream.read(RECORD_LIMIT + 1)
        value = json.loads(data) if len(data) <= RECORD_LIMIT else None
    except (OSError, ValueError, RecursionError):
        value = None
    if (not isinstance(value, dict) or set(value) != {"schema_version", "entries"}
            or type(value["schema_version"]) is not int or value["schema_version"] != 1
            or not isinstance(value["entries"], list) or not all(map(valid_reservation, value["entries"]))):
        raise Blocked(f"the reservation file {path} is damaged; it can hold numbers that no file shows, so keep it "
                      "and correct its content or restore a complete copy, and repeat the reservation")
    return value["entries"]


def allocate(work: Path, kind: str, slug: str) -> str:
    """Reserve the next number of a kind and return it padded. An unused number leaves a gap."""
    if SLUG.fullmatch(slug) is None or len(slug) > SLUG_LIMIT:
        raise Blocked(f"the slug needs lower-case ASCII words and digits joined by single hyphens, at most "
                      f"{SLUG_LIMIT} characters")
    root, common_dir = working_repository(work)
    path = common_dir / ALLOCATION_DIRECTORY / f"{kind}.json"
    # No file of a checkout changes, so sessions in every worktree can stay open.
    with SessionLocks([(root, common_dir)], own_checkouts=False) as locks, locks.allocation():
        entries = load_reservations(path)
        number = 1 + max((*known_numbers(root, kind), *(entry["number"] for entry in entries)), default=0)
        padded = f"{number:0{WIDTH[kind]}d}"
        if DATE.match(f"{padded}-{slug}"):
            raise Blocked(f"the name {padded}-{slug} would read as a date; choose a slug that does not begin with one")
        entries.append({"number": number, "slug": slug, "worktree": str(root), "reserved_at": timestamp()})
        if not path.parent.exists():
            path.parent.mkdir(mode=0o700)
            sync_directory(common_dir)
        replace_durably(path, (json.dumps({"schema_version": 1, "entries": entries}, sort_keys=True) + "\n").encode())
    return padded


# Collisions


def identity(entry: Entry) -> tuple[str, int, str]:
    """Name an entry independently of its directory, its earlier prefix and the phase of a task."""
    return entry.kind, entry.number, PHASE.sub("", entry.name) if entry.kind == "bugfix" else entry.name


def own_entries(entries: list[Entry]) -> list[Entry]:
    """Leave out the task of a specification, because it carries the number of that specification."""
    specifications = {(entry.number, PHASE.sub("", entry.name)) for entry in entries if entry.kind == "spec"}
    return [entry for entry in entries if entry.kind != "bugfix" or identity(entry)[1:] not in specifications]


def collisions(root: Path, point: str, head: str, live_tip: str) -> tuple[Collision, ...]:
    """Return every number that a stack adds between two commits and that the live base holds under another name.

    An entry that the stack itself renames is the same entry. Nothing is written or fetched.
    """
    for commit in (point, head, live_tip):
        if not isinstance(commit, str) or OID.fullmatch(commit) is None:
            raise Blocked("the collision check needs full commit identities")
    trees = committed_entries(root, {point: "the start of the stack", head: "the head of the stack",
                                     live_tip: "the live base"})
    before, after = ({identity(entry) for entry in trees[commit]} for commit in (point, head))
    added = [entry for entry in own_entries(trees[head]) if identity(entry) not in before]
    live = [entry for entry in own_entries(trees[live_tip]) if identity(entry) not in before - after]
    return tuple(Collision(new.kind, new.number, new.path, old.path) for new in added for old in live
                 if (new.kind, new.number) == (old.kind, old.number) and identity(new) != identity(old))


def refuse_collisions(root: Path, point: str, head: str, live_tip: str) -> None:
    """Stop before a merge that would give one number to two entries of a kind."""
    if found := collisions(root, point, head, live_tip):
        pairs = "; ".join(f"{row.added} and {row.existing} both use the {row.kind} number {row.number}"
                          for row in found)
        raise WorkspaceRefused("number-collision", f"{pairs}; reserve a new number and rename the entry of the stack")
