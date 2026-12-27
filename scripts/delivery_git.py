"""Freeze a reviewed pull request stack and verify Git integration evidence."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
import hashlib
import os
from pathlib import Path
from pathlib import PurePosixPath
import re
from typing import Any, Iterable

from delivery_state import Binding, Blocked, OID, git


Tree = dict[str, tuple[str, str]]


@dataclass(frozen=True)
class Pull:
    repository: str
    number: int
    base: str
    branch: str
    head: str
    state: str
    draft: bool
    merge_commit: str | None = None
    merged_at: str | None = None


@dataclass(frozen=True)
class Entry:
    pull: Pull
    point: str
    target: str
    predecessors: tuple[tuple[int, str], ...]
    changes: tuple[tuple[str, tuple[str, str] | None], ...]


@dataclass(frozen=True)
class Merge:
    entry: Entry
    target_tip: str
    tree: str


def commit_tree(root: Path, commit: str) -> Tree:
    if not OID.fullmatch(commit):
        raise Blocked("invalid commit identity")
    tree = {}
    for item in filter(None, git(root, "ls-tree", "-r", "-z", commit).split("\0")):
        fields, path = item.split("\t", 1)
        mode, _, object_id = fields.split()
        tree[path] = (mode, object_id)
    return tree


def changes_between(before: Tree, after: Tree) -> tuple[tuple[str, tuple[str, str] | None], ...]:
    return tuple((path, after.get(path)) for path in sorted(before.keys() | after.keys())
                 if before.get(path) != after.get(path))


def freeze(root: Path, repository: str, target: str, pulls: Iterable[tuple[Pull, str]]) -> tuple[Entry, ...]:
    """Freeze ordered unique PRs after the caller has accepted readiness evidence."""
    result = []
    prior = {}
    branches = set()
    parent = target
    for pull, point in pulls:
        if pull.number in prior:
            if prior[pull.number] != (pull, point):
                raise Blocked("duplicate PR carries conflicting evidence")
            continue
        if (pull.repository != repository or pull.number <= 0 or pull.state != "open" or pull.draft
                or pull.base != parent or pull.branch in {target, parent}):
            raise Blocked("PR is not ready on its recorded stack base")
        if pull.branch in branches:
            raise Blocked("more than one PR claims the same reviewed branch")
        if not OID.fullmatch(point) or not OID.fullmatch(pull.head):
            raise Blocked("PR lacks a full verified Git identity")
        if git(root, "merge-base", "--all", point, pull.head) != point:
            raise Blocked("PR head does not descend from its original branch point")
        changes = changes_between(commit_tree(root, point), commit_tree(root, pull.head))
        if not changes:
            raise Blocked("PR has no reviewed tree delta")
        result.append(Entry(pull, point, target, tuple((item.pull.number, item.pull.head) for item in result), changes))
        prior[pull.number] = (pull, point)
        branches.add(pull.branch)
        parent = pull.branch
    if not result:
        raise Blocked("no ready PRs in delivery stack")
    return tuple(result)


def freeze_ready_stack(
    binding: Binding, task: Path, readiness: dict[str, Any], observed: Iterable[Pull],
) -> tuple[Entry, ...]:
    """Combine the existing readiness result with authoritative promotion observations."""
    if readiness.get("command") != "pre-review" or readiness.get("status") != "ready":
        raise Blocked("task readiness is not accepted")
    resolution = readiness.get("resolution", {})
    if resolution != {"task_path": str(task), "spec_path": str(binding.root / binding.spec)}:
        raise Blocked("readiness result selects a different task or spec")
    repositories = readiness.get("repositories", [])
    if (not isinstance(repositories, list) or len(repositories) != 1 or not isinstance(repositories[0], dict)
            or repositories[0].get("path") != str(binding.root)
            or repositories[0].get("base_branch") != binding.base):
        raise Blocked("readiness result selects a different repository or target")
    pulls = {}
    for pull in observed:
        if pull.number in pulls:
            raise Blocked("ambiguous authoritative PR observation")
        pulls[pull.number] = pull
    candidates = repositories[0].get("candidates", [])
    if not isinstance(candidates, list) or not candidates:
        raise Blocked("readiness result has no candidate list")
    entries = []
    pattern = r"https://github\.com/" + re.escape(binding.origin) + r"/pull/([1-9][0-9]*)"
    for candidate in candidates:
        if (not isinstance(candidate, dict) or not isinstance(candidate.get("pr"), str)
                or not isinstance(candidate.get("base_commit"), str)
                or not isinstance(candidate.get("pr_receipt"), dict)):
            raise Blocked("readiness candidate has malformed evidence")
        url = re.fullmatch(pattern, candidate["pr"], re.IGNORECASE)
        number = int(url[1]) if url else None
        if number not in pulls:
            raise Blocked("ready PR has no authoritative post-promotion observation")
        read = pulls[number]
        receipt = candidate["pr_receipt"]
        if (candidate.get("branch") != read.branch or candidate.get("original_tip") != read.head
                or receipt.get("base_ref") != read.base or receipt.get("head_sha") != read.head
                or receipt.get("state") != "OPEN"):
            raise Blocked("post-promotion PR differs from accepted readiness evidence")
        entries.append((read, candidate["base_commit"]))
    if {pull.number for pull, _ in entries} != pulls.keys():
        raise Blocked("observed PRs do not exactly match the ready stack")
    verified = freeze(binding.root, binding.origin, binding.base, entries)
    if verified[0].point != binding.starting_tip:
        raise Blocked("ready stack starts from a different integration generation")
    return verified


def is_ancestor(root: Path, ancestor: str, descendant: str) -> bool:
    if not OID.fullmatch(ancestor) or not OID.fullmatch(descendant):
        return False
    return ancestor in git(root, "merge-base", "--all", ancestor, descendant).splitlines()


def encoded_tree_id(tree: Tree, algorithm: str) -> str:
    directories: dict[str, Tree] = {}
    files = {}
    for path, identity in tree.items():
        name, sep, rest = path.partition("/")
        if sep:
            directories.setdefault(name, {})[rest] = identity
        else:
            files[name] = identity
    if files.keys() & directories.keys():
        raise Blocked("candidate has overlapping file and directory paths")
    entries = [(os.fsencode(name), mode.encode(), bytes.fromhex(oid)) for name, (mode, oid) in files.items()]
    for name, items in directories.items():
        entries.append((os.fsencode(name) + b"/", b"40000", bytes.fromhex(encoded_tree_id(items, algorithm))))
    data = b"".join(
        mode + b" " + name.removesuffix(b"/") + b"\0" + oid for name, mode, oid in sorted(entries)
    )
    return hashlib.new(algorithm, b"tree " + str(len(data)).encode() + b"\0" + data).hexdigest()


def paths_overlap(left: Iterable[str], right: Iterable[str]) -> bool:
    left_paths, right_paths = set(left), set(right)
    if left_paths & right_paths:
        return True
    for paths, against in ((left_paths, right_paths), (right_paths, left_paths)):
        for path in paths:
            pieces = path.split("/")
            if any("/".join(pieces[:index]) in against for index in range(1, len(pieces))):
                return True
    return False


def plan_merge(
    root: Path, entry: Entry, accepted_tip: str, live_tip: str, predecessor_merges: list[str],
    *, remaining_paths: Iterable[str] = (),
) -> Merge:
    """Derive the exact merge tree from reviewed bytes without writing Git objects."""
    if len(predecessor_merges) != len(entry.predecessors):
        raise Blocked("missing predecessor integration evidence")
    for (_, head), merge in zip(entry.predecessors, predecessor_merges, strict=True):
        parents = git(root, "rev-list", "--parents", "-n", "1", merge).split() if OID.fullmatch(merge) else []
        if len(parents) != 3 or parents[2] != head or not is_ancestor(root, merge, live_tip):
            raise Blocked("predecessor merge is not reachable with its reviewed head; "
                          "after a squash or rebase merge repair the stack with /restack")
    if not reaches(root, accepted_tip, live_tip):
        raise Blocked(f"target advance is not a proven descendant: {live_tip} does not contain {accepted_tip}")
    if git(root, "merge-base", "--all", live_tip, entry.pull.head) != entry.point:
        raise Blocked("unexpected merge base for validated PR")
    original = commit_tree(root, entry.point)
    live = commit_tree(root, live_tip)
    accepted = commit_tree(root, accepted_tip)
    changed_since_acceptance = tuple(path for path, _ in changes_between(accepted, live))
    reviewed = {path for path, _ in entry.changes} | set(remaining_paths)
    if paths_overlap(changed_since_acceptance, reviewed):
        names = ", ".join(path for path in changed_since_acceptance if paths_overlap((path,), reviewed))
        raise Blocked(f"target advance overlaps the reviewed changes: {names}")
    for path, after in entry.changes:
        if original.get(path) != live.get(path):
            raise Blocked(f"target has overlap at {path}")
        if after is None:
            live.pop(path)
        else:
            live[path] = after
    algorithm = git(root, "rev-parse", "--show-object-format")
    if algorithm not in {"sha1", "sha256"}:
        raise Blocked("unsupported Git object format")
    return Merge(entry, live_tip, encoded_tree_id(live, algorithm))


def verify_merge(root: Path, plan: Merge, receipt: Pull, live_tip: str) -> str:
    """Verify authoritative PR facts and the reachable two-parent merge commit."""
    original = plan.entry.pull
    try:
        merged_at = datetime.fromisoformat(receipt.merged_at or "")
        dated = merged_at.tzinfo is not None
    except ValueError:
        dated = False
    if (receipt.repository != original.repository or receipt.number != original.number
            or receipt.branch != original.branch or receipt.head != original.head
            or receipt.base != plan.entry.target or receipt.state != "merged" or receipt.draft
            or not dated or not OID.fullmatch(receipt.merge_commit or "")):
        raise Blocked("invalid authoritative merge receipt")
    commit = receipt.merge_commit
    assert commit is not None
    parents = git(root, "rev-list", "--parents", "-n", "1", commit).split()
    if parents != [commit, plan.target_tip, original.head]:
        raise Blocked("merge commit parents differ from the verified plan")
    if git(root, "rev-parse", f"{commit}^{{tree}}") != plan.tree:
        raise Blocked("merge tree differs from the verified plan")
    if not is_ancestor(root, commit, live_tip):
        raise Blocked("merge commit is not reachable from the live target")
    return commit


def reaches(root: Path, ancestor: str, descendant: str) -> bool:
    """Report ancestry, treating an object that cannot be read as not reachable."""
    try:
        return is_ancestor(root, ancestor, descendant)
    except Blocked:
        return False


def verify_integrated(root: Path, entry: Entry, observed: Pull, accepted_tip: str, live_tip: str) -> str:
    """Prove that an externally integrated pull request carries the recorded changes.

    The proof needs only the authoritative observation and reachable Git objects: it does not
    depend on the branch or the original head object still existing, and it accepts merge,
    squash and rebase integrations alike. Nothing is written.
    """
    original = entry.pull
    if observed.state != "merged" or observed.draft:
        raise Blocked("the pull request is not merged on the provider")
    try:
        dated = datetime.fromisoformat(observed.merged_at or "").tzinfo is not None
    except ValueError:
        dated = False
    commit = observed.merge_commit
    if not dated or not OID.fullmatch(commit or ""):
        raise Blocked("the provider's merge evidence lacks a merge time or a full merge commit")
    assert commit is not None
    if (observed.repository != original.repository or observed.number != original.number
            or observed.branch != original.branch or observed.head != original.head
            or observed.base != entry.target):
        raise Blocked("the provider evidence conflicts with the recorded pull request")
    if not reaches(root, accepted_tip, commit) or not reaches(root, commit, live_tip):
        raise Blocked("the merge commit is not reachable from the live target after the accepted tip")
    tree = commit_tree(root, commit)
    for path, after in entry.changes:
        if tree.get(path) != after:
            raise Blocked(f"the integrated content differs from the recorded change at {path}")
    return commit


def verify_moved_path(root: Path, original: str, current: str, since: str, live_tip: str) -> str:
    """Prove a content-preserving move to the canonical completed alias from Git history."""
    source = PurePosixPath(original)
    if current != (source.parent / "completed" / source.name).as_posix():
        raise Blocked("the move is not to the canonical completed location")
    if not OID.fullmatch(since) or not OID.fullmatch(live_tip):
        raise Blocked("the move cannot be proven without full revisions")
    tree = commit_tree(root, live_tip)
    if original in tree or current not in tree:
        raise Blocked("the move is not complete at the live target")
    listing = git(root, "log", "-z", "--format=", "-M100%", "--diff-filter=R", "--name-status",
                  f"{since}..{live_tip}").replace("\n", "").split("\0")
    for index, status in enumerate(listing[:-2]):
        if status == "R100" and listing[index + 1:index + 3] == [original, current]:
            return current
    raise Blocked("the move has no content-preserving history proof")
