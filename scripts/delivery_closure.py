"""Resolve and verify a publishable delta from accepted finalization evidence."""

from __future__ import annotations

from dataclasses import dataclass
import hashlib
import os
from pathlib import Path, PurePosixPath
import re
import shlex
from tempfile import TemporaryDirectory
from typing import Any

from delivery_git import Tree, changes_between, commit_tree
from delivery_knowledge import OPERATIONS, Rendering, parse_deltas, parse_replacements, preview, render
from delivery_state import OID, Blocked, dirty_paths, file_digest, git, git_bytes
from delivery_workspace import WorkspaceRefused
from finalization_archive import LINK_FILES, Relocation, validate_journal
from finalization_knowledge import KINDS, allowed
from finalization_support import Refusal, independent


FileIdentity = tuple[str, str]


@dataclass(frozen=True)
class Change:
    path: str
    before: FileIdentity | None
    after: FileIdentity | None


def relative(root: Path, value: str, *, knowledge: bool = False) -> str:
    path = root / value
    try:
        name = path.relative_to(root).as_posix()
    except ValueError as error:
        raise Blocked("closure path is outside the project") from error
    scoped = name.startswith(".ai/") or knowledge and any(allowed(name, kind) for kind in KINDS)
    if name == "." or ".." in PurePosixPath(name).parts or path.resolve(strict=False) != path or not scoped:
        raise Blocked(f"closure path is outside the approved knowledge root: {name}")
    return name


def marker_is_complete(content: str) -> bool:
    headings = re.findall(r"(?ms)^## Phases[ \t]*\n(.*?)(?=^## |\Z)", content)
    return (len(headings) == 1
            and re.findall(r"(?m)^- finalization: ([^\n]+)$", headings[0]) == ["complete"])


def committed_digest(root: Path, identity: FileIdentity) -> str:
    return hashlib.sha256(git_bytes(root, "cat-file", "blob", identity[1])).hexdigest()


def _knowledge_baseline(root: Path, journal: dict[str, Any]) -> dict[str, FileIdentity | None]:
    """Recover publishable file identities from Finalization's clean checkout."""
    inventory = journal.get("knowledge_files", [])
    if not inventory:
        return {}
    index = journal.get("knowledge_indexes", {}).get(str(root), {})
    repositories = [repo for repo in journal["repositories"] if repo.get("path") == str(root)]
    head = index.get("head")
    if (not isinstance(head, str) or len(repositories) != 1
            or head != repositories[0].get("integration", {}).get("tip")):
        raise Blocked("Finalization has no verified knowledge baseline for this project")
    tree = commit_tree(root, head)
    entries = sorted((path, *identity) for path, identity in tree.items())
    if index.get("entries_sha256") != hashlib.sha256(repr(entries).encode()).hexdigest():
        raise Blocked("Finalization's knowledge baseline does not match its verified checkout")
    paths = (relative(root, row["path"], knowledge=True) for row in inventory)
    return {path: tree.get(path) for path in paths}


def accepted_finish(root: Path, result: dict[str, Any]) -> dict[str, Any]:
    """Bind the trusted helper's finish output to its exact persisted evidence."""
    if result.get("command") != "finish" or result.get("status") != "complete" or result.get("complete") is not True:
        raise Blocked("Finalization helper has not accepted completion")
    journal_path = root / relative(root, result.get("journal_path", "."))
    if journal_path.parent.parent != root / ".ai/context/finalization" or journal_path.name != "journal.json":
        raise Blocked("Finalization journal does not have its canonical location")
    revision = file_digest(journal_path)
    if revision != result.get("revision"):
        raise Blocked("Finalization result does not bind the current journal revision")
    try:
        document = validate_journal(root, journal_path)
    except Refusal as error:
        raise Blocked(f"Finalization journal is invalid: {error.reason}") from error
    if file_digest(journal_path) != revision or document.get("complete") is not True:
        raise Blocked("Finalization journal changed or is incomplete")
    if (result.get("manifest") != document.get("manifest")
            or result.get("knowledge_changes", []) != document.get("knowledge_changes", [])):
        raise Blocked("Finalization result differs from the journal manifest or knowledge changes")
    if result.get("outcomes", {}) != document.get("outcomes", {}):
        raise Blocked("Finalization result differs from the journal outcomes")
    resolution = result.get("resolution", {})
    if (not isinstance(resolution, dict) or resolution.get("task_path") != document["task_current"]
            or resolution.get("original_task_path") != document["task_original"]
            or resolution.get("spec_path") != document["spec_current"]):
        raise Blocked("Finalization helper and journal resolve different paths")
    state = Path(document["task_current"]) / "state.md"
    if not marker_is_complete(state.read_text(encoding="utf-8")):
        raise Blocked("persisted Finalization marker is incomplete")
    return {
        **result, "archive_intent": document.get("archive_intent", {}),
        "spec_original": document["spec_original"],
        "final_state_sha256": file_digest(state),
        "knowledge_baseline": _knowledge_baseline(root, document),
    }


def add_record(root: Path, tree: dict[str, FileIdentity], proposed: dict[str, "Change"],
               record: Any, task_name: str) -> None:
    """Add the task's untracked finalization record after proving its reported digest."""
    expected = f".ai/finalization-records/{task_name}.json"
    if not isinstance(record, dict) or record.get("path") != expected:
        raise Blocked(f"finalization record is not at its canonical path: {expected}")
    path = root / expected
    if path.is_symlink() or not path.is_file():
        raise Blocked(f"finalization record is missing or not a regular file: {expected}")
    if file_digest(path) != record.get("sha256"):
        raise Blocked(f"finalization record digest differs from the accepted result: {expected}")
    if git(root, "ls-files", "--others", "--ignored", "--exclude-standard", "--", expected):
        raise Blocked(f"finalization record destination is ignored: {expected}")
    blob = git(root, "hash-object", "--no-filters", "--", expected)
    identity = tree.get(expected)
    if identity is None:
        proposed[expected] = Change(expected, None, ("100644", blob))
    elif identity[1] != blob:
        raise Blocked(f"finalization record differs from the tracked record: {expected}")


def closure_delta(root: Path, base: str, finish: dict[str, Any]) -> tuple[Change, ...]:
    """Compute exact eligible paths from a host-accepted Finalization result."""
    if (finish.get("command") != "finish" or finish.get("status") != "complete"
            or finish.get("complete") is not True):
        raise Blocked("Finalization has no accepted complete result")
    resolution = finish.get("resolution", {})
    old = relative(root, resolution.get("original_task_path", "."))
    new = relative(root, resolution.get("task_path", "."))
    if (not old.startswith(".ai/tasks/todo/") or not new.startswith(".ai/tasks/completed/")
            or PurePosixPath(old).name != PurePosixPath(new).name):
        raise Blocked("task archive resolution does not match Finalization scope")
    state_path = root / new / "state.md"
    if not state_path.is_file() or not marker_is_complete(state_path.read_text(encoding="utf-8")):
        raise Blocked("persisted Finalization marker is incomplete")
    if git(root, "rev-parse", "HEAD") != base:
        raise Blocked("closure candidate is not on the verified integration generation")
    dirty = dirty_paths(root)
    tree = commit_tree(root, base)
    proposed: dict[str, Change] = {}

    def move(source: str, target: str, before: str, after: str | None) -> None:
        identity = tree.get(source)
        if identity is None:
            return
        if committed_digest(root, identity) != before:
            raise Blocked(f"archive origin blob differs from the accepted snapshot: {source}")
        if source != target and ((root / source).exists() or target in tree):
            raise Blocked(f"archive path collides with the integrated tree: {target}")
        path = root / target
        if not path.is_file() or (after is not None and file_digest(path) != after):
            raise Blocked(f"archived file differs from accepted evidence: {target}")
        if git(root, "ls-files", "--others", "--ignored", "--exclude-standard", "--", target):
            raise Blocked(f"tracked archive destination is ignored: {target}")
        blob = git(root, "hash-object", "--no-filters", "--", target)
        current = (identity[0], blob)
        if source != target:
            proposed[source] = Change(source, identity, None)
            proposed[target] = Change(target, None, current)
        elif identity != current:
            proposed[target] = Change(target, identity, current)

    archive = finish.get("archive_intent", {})
    moving_links = {(row["kind"], row["name"]): row["after_sha256"]
                    for row in archive.get("moving_links", [])}
    for name, before in finish.get("manifest", {}).get("task_files", {}).items():
        source, target = relative(root, f"{old}/{name}"), relative(root, f"{new}/{name}")
        after = finish.get("final_state_sha256") if name == "state.md" else moving_links.get(("task", name), before)
        move(source, target, before, after)
    spec = resolution.get("spec_path")
    original_spec = finish.get("spec_original")
    if original_spec and spec:
        source = relative(root, original_spec)
        target = relative(root, spec)
        before = finish.get("manifest", {}).get("spec_sha256")
        if before and source != target:
            spec_plan = [digest for (kind, _), digest in moving_links.items() if kind == "spec"]
            if len(spec_plan) > 1:
                raise Blocked("ambiguous finalization spec relocation")
            move(source, target, before, spec_plan[0] if spec_plan else before)
    semantic_then_mechanical: dict[str, tuple[str, str]] = {}
    changes, links = finish.get("knowledge_changes", []), archive.get("current_links", [])
    for position, row in enumerate([*changes, *links]):
        path = relative(root, row["path"], knowledge=True)
        # The archive step chose the link files itself; the digests of its receipt are compared below.
        if position < len(changes) and not any(allowed(path, kind) for kind in KINDS):
            raise Blocked(f"foreign closure knowledge path: {path}")
        before, after = row["before_sha256"], row["after_sha256"]
        if path in semantic_then_mechanical:
            original, intermediate = semantic_then_mechanical[path]
            if intermediate != before:
                raise Blocked(f"conflicting closure evidence: {path}")
            before = original
        semantic_then_mechanical[path] = before, after
    baseline = finish.get("knowledge_baseline", {})
    for path, (before, after) in semantic_then_mechanical.items():
        identity = tree.get(path)
        if path in baseline:
            expected = baseline[path]
            if identity != (tuple(expected) if expected is not None else None):
                raise Blocked(f"knowledge baseline differs from the verified checkout: {path}")
        if identity is None or path in proposed:
            continue
        current = root / path
        original_matches = path in baseline or committed_digest(root, identity) == before
        if not current.is_file() or not original_matches or file_digest(current) != after:
            raise Blocked(f"knowledge delta differs from accepted evidence: {path}")
        blob = git(root, "hash-object", "--no-filters", "--", path)
        if blob != identity[1]:
            proposed[path] = Change(path, identity, (identity[0], blob))
    record = finish.get("finalization_record")
    if record is not None:
        add_record(root, tree, proposed, record, PurePosixPath(new).name)
    foreign = set(dirty) - proposed.keys()
    if foreign:
        raise Blocked(f"foreign tracked closure path: {min(foreign)}")
    return tuple(proposed[path] for path in sorted(proposed))


def verify_staged(root: Path, base: str, changes: tuple[Change, ...]) -> None:
    """Prove the index delta matches the frozen closure paths, modes and blobs."""
    if git(root, "rev-parse", "HEAD") != base:
        raise Blocked("staged closure is based on a different generation")
    paths = tuple(filter(None, git(
        root, "diff", "--cached", "--no-renames", "--name-only", "-z", base,
    ).split("\0")))
    if paths != tuple(change.path for change in changes):
        raise Blocked("staged closure paths differ from the accepted delta")
    for change in changes:
        entry = git(root, "ls-files", "--stage", "-z", "--", change.path)
        if not entry:
            identity = None
        else:
            fields, _, path = entry.removesuffix("\0").partition("\t")
            mode, blob, stage = fields.split()
            if stage != "0" or path != change.path:
                raise Blocked(f"invalid staged entry: {change.path}")
            identity = (mode, blob)
        if identity != change.after:
            raise Blocked(f"staged closure identity differs at {change.path}")


def recorded_changes(intent: dict[str, Any]) -> tuple[Change, ...]:
    """Return the changes that a closure intent stores as JSON."""
    return tuple(Change(row["path"], tuple(row["before"]) if row["before"] else None,
                        tuple(row["after"]) if row["after"] else None) for row in intent["delta"])


# A closure on a later base


@dataclass(frozen=True)
class Rebuilt:
    """The closure on another tip of the base: its changes and tree, or the conflicts that prevent it."""

    delta: tuple[Change, ...] = ()
    tree: str = ""
    conflicts: tuple[dict[str, str], ...] = ()
    previews: tuple[dict[str, str], ...] = ()


class FirstClosure:
    """The committed first closure, the only source of the recorded changes and files of every later one."""

    def __init__(self, root: Path, finish: dict[str, Any], parent: str, head: str) -> None:
        self.root = root
        self.before, self.after = commit_tree(root, parent), commit_tree(root, head)
        resolution = finish["resolution"]
        self.moves = tuple(relative(root, path) for path in (
            resolution["original_task_path"], resolution["task_path"],
            finish["spec_original"], resolution["spec_path"]))
        links = finish.get("archive_intent", {}).get("current_links", [])
        self.shared = {*OPERATIONS, *LINK_FILES, *(row["path"] for row in links)}
        recorded = self.after.get(f"{self.moves[1]}/knowledge-deltas.json")
        self.deltas = parse_deltas(self.content(recorded)) if recorded else ()
        self.authors = {delta.source_step for delta in self.deltas}

    def content(self, identity: FileIdentity) -> bytes:
        return git_bytes(self.root, "cat-file", "blob", identity[1])

    def shared_files(self, tree: Tree) -> dict[str, bytes]:
        return {path: self.content(tree[path]) for path in sorted(self.shared) if path in tree}

    def rendered(self, tree: Tree, replacements: list[dict[str, Any]]) -> Rendering:
        """Render the shared files of a tree with the links that lead to the archived files."""
        _, task, _, spec = self.moves
        archived = {path for path in self.after if path.startswith(f"{task}/") or path == spec}
        return render(self.shared_files(tree), self.deltas, parse_replacements(replacements, self.deltas),
                      relocation=Relocation(*self.moves, frozenset({*tree, *archived})))

    def previews(self, tree: Tree, replacements: list[dict[str, Any]]) -> tuple[dict[str, str], ...]:
        """Show a reviewer the changed files as `render` compares them, which is before links are relocated."""
        files = preview(self.shared_files(tree), self.deltas, parse_replacements(replacements, self.deltas)).files
        return tuple({"path": path, "sha256": hashlib.sha256(files[path]).hexdigest(), "text": files[path].decode()}
                     for path in sorted({delta.path for delta in self.deltas} & files.keys()))

    def check_reviews(self, replacements: list[dict[str, Any]]) -> None:
        for item in parse_replacements(replacements, self.deltas):
            if not independent(item.observed_at, item.provenance, self.authors):
                raise Refusal("knowledge-replacement-invalid", f"{item.id}: the review needs a past time and a "
                                                               "reviewer who recorded none of the changes")

    def check_rendering(self, replacements: list[dict[str, Any]]) -> None:
        """Refuse a shared file with an edit that no recorded change contains, because a rebuild would lose it."""
        files = self.rendered(self.before, replacements).files
        edited = [path for path, content in files.items()
                  if path not in self.after or self.content(self.after[path]) != content]
        if edited:
            raise Blocked(f"the first closure has changes that nobody recorded: {', '.join(edited)}")

    def owned(self) -> list[tuple[str, FileIdentity | None]]:
        """Return the changes of files that belong to this delivery alone."""
        return [(path, after) for path, after in changes_between(self.before, self.after) if path not in self.shared]

    def archived_on(self, target: str) -> bool:
        """Tell whether a tip already holds the archived files, whoever put them there."""
        live = commit_tree(self.root, target)
        return all(live.get(path) == after for path, after in self.owned())

    def on(self, target: str, replacements: list[dict[str, Any]]) -> Rebuilt:
        """Plan the closure on another tip. This writes only Git objects."""
        live = commit_tree(self.root, target)
        owned = self.owned()
        changed = [path for path, _ in owned if live.get(path) != self.before.get(path)]
        if changed:
            raise Blocked(f"the base changed files that only this delivery may change: {', '.join(changed)}")
        self.check_reviews(replacements)
        rendering = self.rendered(live, replacements)
        if rendering.conflicts:
            return Rebuilt(conflicts=tuple(vars(conflict) for conflict in rendering.conflicts),
                           previews=self.previews(live, replacements))
        tree = dict(live)
        for path, after in owned:
            if after is None:
                del tree[path]
            else:
                tree[path] = after
        for path, content in rendering.files.items():
            blob = git_bytes(self.root, "hash-object", "-w", "--no-filters", "--stdin", data=content)
            tree[path] = (live[path][0], blob.decode().strip())
        delta = tuple(Change(path, live.get(path), after) for path, after in changes_between(live, tree))
        return Rebuilt(delta, store_tree(self.root, target, delta))


def store_files(root: Path, delta: tuple[Change, ...]) -> None:
    """Store the files that Finalization wrote as Git objects, so that a command can restore each of them."""
    for change in delta:
        if change.after:
            store_file(root, change.path)


def store_file(root: Path, path: str) -> str:
    """Store a file of the worktree as a Git object and return the identity of the stored text."""
    try:
        return git(root, "hash-object", "-w", "--no-filters", "--", path)
    except Blocked as error:
        raise Blocked(f"cannot store closure file {path}: {error}") from error


def store_first_tree(root: Path, base: str, delta: tuple[Change, ...]) -> str:
    """Store the tree of the first closure, and again each of its files whose Git object is missing.

    The stored text is compared too, because a file can change after the comparison of the worktree.
    """
    missing = missing_objects(root, [change.after[1] for change in delta if change.after])
    lost = [change for change in delta if change.after and change.after[1] in missing]
    changed = [change.path for change in lost if worktree_identity(root, change.path) != change.after]
    if not changed:
        changed = [change.path for change in lost if store_file(root, change.path) != change.after[1]]
    if changed:
        raise Blocked("these files of the closure have no Git object and are not as Finalization wrote them; "
                      f"restore their text and mode: {', '.join(changed)}")
    return store_tree(root, base, delta)


def store_tree(root: Path, base: str, delta: tuple[Change, ...]) -> str:
    """Store the tree of a commit with these changes through a private index. No checkout changes."""
    absent = ("0", "0" * len(base))
    rows = "".join(f"{' '.join(change.after or absent)}\t{change.path}\0" for change in delta)
    with TemporaryDirectory() as directory:
        index = Path(directory) / "index"
        git_bytes(root, "read-tree", base, index=index)
        git_bytes(root, "update-index", "-z", "--index-info", index=index, data=os.fsencode(rows))
        return git_bytes(root, "write-tree", index=index).decode().strip()


def check_review(review: Any, tree: str, authors: set[str]) -> None:
    """Accept only a passed review of exactly this tree by somebody who recorded none of its changes."""
    fields = {"observed_at", "provenance", "subject", "result"}
    if (not isinstance(review, dict) or set(review) != fields
            or not all(isinstance(value, str) for value in review.values())):
        raise Blocked(f"a closure review needs exactly the text fields {', '.join(sorted(fields))}")
    if review["subject"] != tree:
        raise Blocked(f"the closure review does not cover the expected tree {tree}")
    if review["result"] != "pass" or not independent(review["observed_at"], review["provenance"], authors):
        raise Blocked("the closure review needs the result pass, a past time and a reviewer who recorded none of "
                      "the changes")


def worktree_identity(root: Path, path: str) -> FileIdentity | None:
    """Return the mode and the blob of a file in the worktree. Anything but a file or a link equals no blob.

    The same holds for a path below a file or a link, which Git would replace with a directory.
    """
    file = root / path
    if any(parent.is_symlink() or parent.is_file() for parent in file.parents[:len(Path(path).parts) - 1]):
        return "", "not in a directory"
    if file.is_symlink():
        blob = git_bytes(root, "hash-object", "--stdin", data=os.fsencode(os.readlink(file)))
        return "120000", blob.decode().strip()
    if not file.exists():
        return None
    if not file.is_file():
        return "", "not a file"
    mode = "100755" if file.stat().st_mode & 0o100 else "100644"
    return mode, git(root, "hash-object", "--no-filters", "--", path)


def index_identities(root: Path) -> dict[str, FileIdentity]:
    """Return mode and blob of all index entries. An entry of an unfinished merge equals no file."""
    entries = {}
    for row in filter(None, git(root, "ls-files", "--stage", "-z").split("\0")):
        fields, path = row.split("\t", 1)
        mode, blob, stage = fields.split()
        entries[path] = (mode, blob if stage == "0" else "unmerged")
    return entries


def changed_paths(root: Path) -> set[str]:
    """Return the tracked paths whose index entry or file differs from the checked out commit."""
    options = ("--no-ext-diff", "--no-textconv", "--no-renames", "--name-only", "-z", "HEAD")
    listed = [git(root, "diff", *options), git(root, "diff", "--cached", *options)]
    return set(filter(None, "\0".join(listed).split("\0")))


def refuse_foreign(paths: list[str]) -> None:
    if paths:
        raise Blocked("changes that are not part of the closure are in the checkout; move them away first: "
                      + ", ".join(paths))


def missing_objects(root: Path, objects: list[str]) -> list[str]:
    """Return the objects that the repository does not hold."""
    rows = git_bytes(root, "cat-file", "--batch-check", data="\n".join([*objects, ""]).encode()).decode()
    return [row.split()[0] for row in rows.splitlines() if row.endswith(" missing")]


def is_committed(root: Path, blob: str) -> bool:
    """Tell whether a commit that a ref reaches holds a text. An unknown answer counts as no."""
    if not OID.fullmatch(blob):
        return False
    try:
        return bool(git(root, "log", "--glob=refs/*", "-1", "--no-show-signature", "--format=%H",
                        f"--find-object={blob}"))
    except Blocked:
        return False


def way_back(root: Path, paths: list[str], tree: str, expected: Tree, committed: Tree, index: Tree) -> str:
    """Tell how foreign paths get their contents back. A command is named only where it can lose no text."""
    groups: dict[tuple[str, ...], list[str]] = {}
    unsaved, away = [], []
    for path in paths:
        # An added file only leaves the index. The other commands write the file too.
        texts, command = [index.get(path)], ("restore", "--staged")
        if path in expected or path in committed:
            texts.append(worktree_identity(root, path))
            command = ("restore", f"--source={tree if path in expected else 'HEAD'}", "--staged", "--worktree")
        known = {identity[1] for identity in (expected.get(path), committed.get(path)) if identity}
        if path in expected and not expected[path] and path not in index:
            away.append(path)
        elif all(text is None or text[1] in known or is_committed(root, text[1]) for text in texts):
            groups.setdefault(command, []).append(path)
        else:
            unsaved.append(path)
    advice = [f"run `{shlex.join(['git', *command, '--', *chosen])}`" for command, chosen in groups.items()]
    if unsaved:
        advice.append(f"no commit holds the text of {', '.join(unsaved)}, so save it elsewhere before you restore "
                      f"the file; the tree of the closure is {tree}")
    if away:
        advice.append(f"move {', '.join(away)} away, because the closure removes the path")
    return "; ".join(advice)


def open_paths(root: Path, delta: tuple[Change, ...], tree: str, *, rendered: bool) -> list[str]:
    """Return the closure paths that the checkout does not hold yet, and refuse every other change by name.

    Finalization left the files of the first closure in the worktree. Those of a later one are rendered, so its
    worktree may still hold the files of the checked out commit.
    """
    committed, index = commit_tree(root, git(root, "rev-parse", "HEAD")), index_identities(root)
    expected = {change.path: change.after for change in delta}
    foreign, unfinished = sorted(changed_paths(root) - expected.keys()), []
    for path, after in expected.items():
        staged, present, before = index.get(path), worktree_identity(root, path), committed.get(path)
        written = present == after or rendered and present == before
        returned = staged is None and after is None and present is not None
        if staged not in (before, after) or not written or returned:
            foreign.append(path)
        elif (staged, present) != (after, after):
            unfinished.append(path)
    if foreign:
        advice = way_back(root, foreign, tree, expected, committed, index)
        if missing_objects(root, [tree]):
            advice = f"the tree {tree} of the closure is no Git object, so no command can restore them"
        raise Blocked(f"changes that are not part of the closure are in the checkout: {', '.join(foreign)}; {advice}")
    return unfinished


def leftover_paths(root: Path, trees: dict[str, str]) -> list[str]:
    """Return the changed files of an uncommitted closure, whose tree belongs to the current branch.

    A file with other contents is refused, because clearing the checkout would lose them.
    """
    head, branch = git(root, "rev-parse", "HEAD"), git(root, "rev-parse", "--abbrev-ref", "HEAD")
    committed, expected = commit_tree(root, head), commit_tree(root, trees.get(branch, head))
    changed, index = sorted(changed_paths(root)), index_identities(root)
    refuse_foreign([path for path in changed if not {index.get(path), worktree_identity(root, path)}
                    <= {committed.get(path), expected.get(path)}])
    return changed
