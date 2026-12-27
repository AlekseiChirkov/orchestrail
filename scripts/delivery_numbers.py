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
import shlex
from typing import Any

from delivery_locks import LOCATIONS, SessionLocks, check_directory, open_private
from delivery_state import (
    OID, RECORD_LIMIT, TIMESTAMP, Blocked, git, git_bytes, replace_durably, sync_directory, working_repository,
)
from delivery_workspace import WorkspaceRefused, is_checkout, registrations, timestamp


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
RESERVATION_LIMIT = RECORD_LIMIT


@dataclass(frozen=True)
class Entry:
    """One numbered file, or the directory of one task."""

    kind: str
    number: int
    name: str
    path: str


@dataclass(frozen=True)
class Collision:
    """A number that a pull request adds and that the base holds under another name."""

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


def tree_items(content: bytes, width: int) -> dict[str, tuple[str, str | None]]:
    """Return the form of every item in the bytes of a Git tree, and the identity of each directory."""
    forms = {b"40000": "tree", b"160000": "tree", b"120000": "link"}
    items: dict[str, tuple[str, str | None]] = {}
    position = 0
    while position < len(content):
        end = content.index(b"\0", position)
        mode, _, name = content[position:end].partition(b" ")
        position = end + 1 + width
        items[os.fsdecode(name)] = (forms.get(mode, "blob"),
                                    content[end + 1:position].hex() if mode == b"40000" else None)
    return items


def read_trees(root: Path, trees: list[str]) -> dict[str, dict[str, tuple[str, str | None]]]:
    """Read directories in one Git command. The result lacks those whose object is missing."""
    data, position, found = read_objects(root, "--batch", trees), 0, {}
    for tree in trees:
        start = data.index(b"\n", position) + 1
        header = data[position:start].split()
        position = start
        if header[1:] != [b"missing"]:
            size = int(header[2])
            found[tree] = tree_items(data[start:start + size], len(tree) // 2)
            position += size + 1
    return found


def committed_entries(root: Path, commits: dict[str, str], kinds: tuple[str, ...] = KINDS) -> dict[str, list[Entry]]:
    """Return the entries of each commit. The values say where a commit comes from.

    One Git command finds the root directories and one more reads each level below them, for any
    number of commits. Only a directory that its parent does not name is absent; one that is named
    and cannot be read stops the caller.
    """
    if not commits:
        return {}
    places = [(kind, directory) for kind in kinds for directory in DIRECTORIES[kind]]
    below: dict[str, set[str]] = {}
    for _, directory in places:
        parts = directory.split("/")
        for depth, part in enumerate(parts):
            below.setdefault("/".join(parts[:depth]), set()).add(part)
    rows = read_objects(root, "--batch-check=%(objectname) %(objecttype)",
                        [f"{commit}^{{tree}}" for commit in commits]).decode().splitlines()
    level: dict[tuple[str, str], str] = {}
    for (commit, source), row in zip(commits.items(), rows, strict=True):
        if not row.endswith(" tree"):
            raise Blocked(f"cannot read the commit {commit} of {source}; fetch it or repair {source}, and repeat "
                          "the command")
        level[commit, ""] = row.split(" ")[0]
    located: dict[tuple[str, str], str] = {}
    items: dict[str, dict[str, tuple[str, str | None]]] = {}
    while level:
        located.update(level)
        if unread := [tree for tree in dict.fromkeys(level.values()) if tree not in items]:
            items.update(read_trees(root, unread))
        following = {}
        for (commit, directory), tree in level.items():
            if tree not in items:
                raise Blocked(f"cannot read the directory {directory or '/'} in the commit {commit} of "
                              f"{commits[commit]}; fetch it or repair {commits[commit]}, and repeat the command")
            for name in below.get(directory, ()):
                if (child := items[tree].get(name, ("", None))[1]) is not None:
                    following[commit, f"{directory}/{name}".lstrip("/")] = child
        level = following
    return {commit: [entry for kind, directory in places if (commit, directory) in located
                     for name, (form, _) in items[located[commit, directory]].items()
                     if (entry := numbered_entry(kind, directory, name, form))]
            for commit in commits}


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


def main_checkout(root: Path, common_dir: Path, bare: bool) -> Path | None:
    """Return the checkout that belongs to the Git directory itself, or None when there is none.

    Git lists it under its Git directory when that lies elsewhere, as for a submodule.
    """
    if bare:
        return None
    if Path(git(root, "rev-parse", "--absolute-git-dir")).resolve() == common_dir:
        return root
    advice = (f"repeat the reservation from the main checkout, or record its path with `git --git-dir="
              f"{shlex.quote(str(common_dir))} config core.worktree <path>`")
    try:
        # Without a configured checkout Git answers with the directory in which it runs.
        path = Path(git(common_dir, f"--git-dir={common_dir}", "rev-parse", "--show-toplevel"))
    except Blocked:
        try:
            # Git cannot enter the configured directory. A given checkout lets it read the setting.
            path = common_dir / git(common_dir, f"--git-dir={common_dir}", f"--work-tree={common_dir}", "config",
                                    "--get", "core.worktree")
        except Blocked as error:
            raise Blocked(f"the main checkout of {common_dir} cannot be located, so its numbers are unknown; "
                          f"{advice}") from error
    if path.resolve() == common_dir:
        if common_dir.name == ".git":
            return common_dir.parent
        raise Blocked(f"the main checkout of {common_dir} cannot be located, because Git does not know its path; "
                      f"{advice}")
    try:
        path.stat()
    except (FileNotFoundError, NotADirectoryError):
        return None
    except OSError:
        pass  # The refusal below names the path.
    if not is_checkout(path, common_dir):
        raise Blocked(f"core.worktree of {common_dir} names {path}, which cannot be read as a checkout of that "
                      f"repository; {advice}")
    return path


def known_numbers(root: Path, common_dir: Path, kind: str) -> Iterator[int]:
    """Yield the numbers of a kind in every checkout, local branch and origin branch."""
    commits = {}
    for row in git(root, "for-each-ref", "--format=%(objectname) %(refname)", "refs/heads",
                   "refs/remotes/origin").split("\n"):
        commit, _, reference = row.partition(" ")
        if commit:
            commits.setdefault(commit, reference)
    worktrees = registrations(root)
    # Git can list the main checkout and a moved worktree under paths that are not theirs.
    checkouts = [str(root), *(worktree["path"] for worktree in worktrees)]
    if main := main_checkout(root, common_dir, "bare" in worktrees[0]):
        checkouts.append(str(main))
    for checkout in dict.fromkeys(checkouts):
        for entry in listed_entries(checkout, kind):
            yield entry.number
    for worktree in worktrees:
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


def limit_error(path: Path) -> Blocked:
    return Blocked(f"the reservation file {path} has no room for another entry within its limit of "
                   f"{RESERVATION_LIMIT} bytes; when no session of this repository is open, remove entries whose "
                   "numbers are committed on the base, and repeat the reservation")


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
            data = stream.read(RESERVATION_LIMIT + 1)
        if len(data) > RESERVATION_LIMIT:
            raise limit_error(path)
        value = json.loads(data)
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
        number = 1 + max((*known_numbers(root, common_dir, kind), *(entry["number"] for entry in entries)), default=0)
        padded = f"{number:0{WIDTH[kind]}d}"
        if DATE.match(f"{padded}-{slug}"):
            raise Blocked(f"the name {padded}-{slug} would read as a date; choose a slug that does not begin with one")
        entries.append({"number": number, "slug": slug, "worktree": str(root), "reserved_at": timestamp()})
        data = (json.dumps({"schema_version": 1, "entries": entries}, sort_keys=True) + "\n").encode()
        if len(data) > RESERVATION_LIMIT:
            raise limit_error(path)
        if not path.parent.exists():
            path.parent.mkdir(mode=0o700)
            sync_directory(common_dir)
        replace_durably(path, data)
    return padded


# Collisions


def identity(entry: Entry) -> tuple[str, int, str]:
    """Name an entry independently of its directory, its earlier prefix and the phase of a task."""
    return entry.kind, entry.number, PHASE.sub("", entry.name) if entry.kind == "bugfix" else entry.name


def own_entries(entries: list[Entry]) -> list[Entry]:
    """Leave out the task of a specification, because it carries the number of that specification."""
    specifications = {(entry.number, PHASE.sub("", entry.name)) for entry in entries if entry.kind == "spec"}
    return [entry for entry in entries if entry.kind != "bugfix" or identity(entry)[1:] not in specifications]


def require_merge_base(root: Path, merge_base: str, head: str, live_tip: str) -> None:
    """Stop when a commit is no merge base of two others. Git may not fetch missing history."""
    try:
        found = git_bytes(root, "-c", "protocol.allow=never", "merge-base", "--all", head, live_tip,
                          timeout=READ_SECONDS).decode().split()
    except Blocked as error:
        raise Blocked(f"cannot find the merge base of {head} and {live_tip}, because they share no commit or their "
                      "history cannot be read; fetch the complete history and repeat the command") from error
    if merge_base not in found:
        raise Blocked(f"{merge_base} is not the merge base of {head} and {live_tip}; compare each pull request from "
                      "its own merge base with the base branch, not from the start of the stack")


def collisions(root: Path, merge_base: str, head: str, live_tip: str) -> tuple[Collision, ...]:
    """Return every number that a pull request adds and that the live base holds under another name.

    The merge base is the one of the head and the live base. After a part of a stack was merged, the
    start of the stack is no longer that commit, and records that the stack renamed since would
    collide with themselves. An entry that the pull request renames is the same entry. Nothing is
    written or fetched.
    """
    for commit in (merge_base, head, live_tip):
        if not isinstance(commit, str) or OID.fullmatch(commit) is None:
            raise Blocked("the collision check needs full commit identities")
    trees = committed_entries(root, {merge_base: "the merge base", head: "the head of the pull request",
                                     live_tip: "the live base"})
    require_merge_base(root, merge_base, head, live_tip)
    before, after = ({identity(entry) for entry in trees[commit]} for commit in (merge_base, head))
    added = [entry for entry in own_entries(trees[head]) if identity(entry) not in before]
    live = [entry for entry in own_entries(trees[live_tip]) if identity(entry) not in before - after]
    return tuple(Collision(new.kind, new.number, new.path, old.path) for new in added for old in live
                 if (new.kind, new.number) == (old.kind, old.number) and identity(new) != identity(old))


def refuse_collisions(root: Path, merge_base: str, head: str, live_tip: str) -> None:
    """Stop before a merge that would give one number to two entries of a kind."""
    if found := collisions(root, merge_base, head, live_tip):
        pairs = "; ".join(f"{row.added} and {row.existing} both use the {row.kind} number {row.number}"
                          for row in found)
        raise WorkspaceRefused("number-collision", f"{pairs}; reserve a new number and rename the entry of the "
                                                   "pull request")
