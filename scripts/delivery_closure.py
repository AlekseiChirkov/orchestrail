"""Resolve and verify a publishable delta from accepted finalization evidence."""

from __future__ import annotations

from dataclasses import dataclass
import hashlib
from pathlib import Path, PurePosixPath
import re
from typing import Any

from delivery_git import commit_tree
from delivery_state import Blocked, dirty_paths, file_digest, git, git_bytes
from finalization_archive import validate_journal
from finalization_knowledge import KINDS, allowed
from finalization_support import Refusal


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
    for row in [*finish.get("knowledge_changes", []), *archive.get("current_links", [])]:
        path = relative(root, row["path"], knowledge=True)
        if not any(allowed(path, kind) for kind in KINDS):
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
