"""Project captured golden-run facts into canonical semantic evidence."""

from __future__ import annotations

import fcntl
import hashlib
import json
import os
import posixpath
import re
import stat
import tempfile
from collections.abc import Callable, Collection, Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import datetime, timezone
from difflib import unified_diff
from pathlib import Path, PurePosixPath

from golden_capture import SourceError, reading
from golden_cases import (
    REFERENCE_RECEIPT, JsonValue, _git, _relative_path, _strings, _versioned_document,
    canonical_json, case_digest, loads_json, tree_digest,
)
from golden_semantics import (
    _PHASE_STATUSES, _PHASES, _PLAN_STATUSES, _PROGRESS_STATUSES, _SUBTASK_ID, _TEST_STATUSES,
)


_COMMIT_ID = re.compile(r"[0-9a-fA-F]{7,}")
_COMMIT_TYPE = re.compile(r"^(?P<type>[a-z]+)(?:\([^)]*\))?!?: ")
_HEAD_REF = "refs/heads/"
_SEED_BRANCH = "main"
_TDD_LEVELS = {"unit", "integration", "contract", "smoke", "none"}
_RUN_END_OUTCOMES = {"completed", "stopped", "failed", "abandoned"}
_EXPECTED = ("tests", "expected")
_ARTIFACTS = ("output", "golden", "candidates")
_EVIDENCE_STAGES = ("capture", "extract", "assert", "evaluate")
_PROJECTION_FIELDS = {
    "schema_version", "normalization_version", "case", "workflow", "flow", "branch_model",
    "phases", "leaves", "composites", "contract_check", "issues", "fix_tasks", "commits",
    "branches", "changed_paths", "open_tests", "stops", "quick",
}


class CandidateRefused(ValueError):
    """The candidate did not pass every required evidence stage."""


def _object(value: JsonValue, name: str) -> dict[str, JsonValue]:
    if not isinstance(value, dict):
        raise ValueError(f"{name}: expected an object")
    return value


def _array(value: JsonValue, name: str) -> list[JsonValue]:
    if not isinstance(value, list):
        raise ValueError(f"{name}: expected a list")
    return value


def _text(value: JsonValue, name: str) -> str:
    if not isinstance(value, str):
        raise ValueError(f"{name}: expected a string")
    return value


def _optional_text(value: JsonValue, name: str) -> str | None:
    return None if value is None else _text(value, name)


def _integer(value: JsonValue, name: str) -> int:
    if type(value) is not int:
        raise ValueError(f"{name}: expected an integer")
    return value


def _comma_list(value: JsonValue, name: str) -> list[str]:
    text = _optional_text(value, name) or ""
    return [item for part in text.split(",") if (item := part.strip())]


def _lexical_absolute(path: str) -> PurePosixPath:
    return PurePosixPath("/" + posixpath.normpath(path).lstrip("/"))


def _physical_absolute(path: str) -> PurePosixPath:
    try:
        return Path("/" + path.lstrip("/")).resolve()
    except (OSError, RuntimeError):
        return _lexical_absolute(path)


def _path_normalizer(
    workspace: Path, resolve_absolute: Callable[[str], PurePosixPath] | None,
) -> Callable[[str], str]:
    supplied_root = _lexical_absolute(workspace.as_posix())
    physical_root = resolve_absolute(workspace.as_posix()) if resolve_absolute is not None else supplied_root

    def normalize(path: str) -> str:
        if not posixpath.isabs(path):
            return path
        absolute = _lexical_absolute(path)
        for root in (supplied_root, physical_root):
            if absolute.is_relative_to(root):
                return absolute.relative_to(root).as_posix()
        if resolve_absolute is not None:
            # Resolve only to identify a workspace root. Keep the recorded path beneath it.
            for prefix in (absolute, *absolute.parents):
                if resolve_absolute(prefix.as_posix()) == physical_root:
                    return absolute.relative_to(prefix).as_posix()
        return f"<EXTERNAL>/{absolute.name}"

    return normalize


def _paths(paths: list[str], normalize_path: Callable[[str], str]) -> list[JsonValue]:
    return sorted(map(normalize_path, paths))


def resolve_commit_alias(identifier: str, aliases: dict[str, str]) -> str:
    """Replace a hexadecimal commit identifier when it names one captured commit."""
    if not _COMMIT_ID.fullmatch(identifier):
        return identifier
    identifier_lower = identifier.lower()
    if identifier_lower in aliases:
        return aliases[identifier_lower]
    matches = [alias for sha, alias in aliases.items() if sha.startswith(identifier_lower)]
    return matches[0] if len(matches) == 1 else identifier


def _required_commit(identifier: str, aliases: dict[str, str]) -> str:
    alias = resolve_commit_alias(identifier, aliases)
    if alias == identifier:
        raise ValueError(f"unresolved Git commit: {identifier}")
    return alias


def _commit_aliases(commits: list[dict[str, JsonValue]]) -> dict[str, str]:
    aliases = {}
    for index, commit in enumerate(commits, 1):
        sha = _text(commit.get("sha"), "commit sha").lower()
        if not _COMMIT_ID.fullmatch(sha) or len(sha) not in (40, 64):
            raise ValueError(f"invalid captured Git commit: {sha}")
        if sha in aliases:
            raise ValueError(f"duplicate captured Git commit: {sha}")
        aliases[sha] = f"<C{index}>"
    return aliases


def _commit_type(subject: str, *, is_seed: bool) -> str:
    if is_seed:
        return "seed"
    match = _COMMIT_TYPE.match(subject)
    return match["type"] if match else "unknown"


def _project_commits(
    commits: list[dict[str, JsonValue]], aliases: dict[str, str], seed: str, normalize_path: Callable[[str], str],
) -> list[JsonValue]:
    projected: list[JsonValue] = []
    for commit in commits:
        alias = _required_commit(_text(commit.get("sha"), "commit sha"), aliases)
        subject = _text(commit.get("subject"), "commit subject")
        parents = _strings(commit.get("parents"), "commit parents")
        projected.append({
            "id": alias,
            "parents": [_required_commit(parent, aliases) for parent in parents],
            "type": _commit_type(subject, is_seed=alias == seed),
            "paths": _paths(_strings(commit.get("changed_paths"), "commit changed_paths"), normalize_path),
        })
    return projected


def _project_branches(refs: dict[str, JsonValue], aliases: dict[str, str], seed: str) -> dict[str, JsonValue]:
    tips = {ref.removeprefix(_HEAD_REF): _required_commit(_text(tip, f"ref {ref}"), aliases)
            for ref, tip in refs.items() if ref.startswith(_HEAD_REF)}
    branches: dict[str, JsonValue] = {}
    seed_names = [name for name, tip in tips.items() if tip == seed]
    if _SEED_BRANCH in tips:
        branches[_SEED_BRANCH] = tips.pop(_SEED_BRANCH)
    elif len(seed_names) == 1:
        name, = seed_names
        branches[name] = tips.pop(name)

    tip_order = {alias: index for index, alias in enumerate(aliases.values())}
    names = sorted(tips, key=lambda name: (tip_order[tips[name]], name))
    for index, name in enumerate(names, 1):
        alias = f"<B{index}>"
        if alias in branches:
            raise ValueError(f"seed branch conflicts with branch alias: {alias}")
        branches[alias] = tips[name]
    return branches


def _project_git(facts: dict[str, JsonValue], normalize_path: Callable[[str], str]) -> dict[str, JsonValue]:
    commits = [_object(commit, "commit") for commit in _array(facts.get("commits"), "commits")]
    aliases = _commit_aliases(commits)
    seed = _required_commit(_text(facts.get("seed_commit"), "seed_commit"), aliases)
    refs = _object(facts.get("refs"), "refs")
    return {"commits": _project_commits(commits, aliases, seed, normalize_path),
            "branches": _project_branches(refs, aliases, seed)}


def _project_leaves(facts: dict[str, JsonValue], normalize_path: Callable[[str], str]) -> list[JsonValue]:
    leaves = _object(facts.get("leaves"), "leaves")
    plan = facts.get("plan_statuses")
    statuses = {} if plan is None else _object(plan, "plan_statuses")
    projected: list[JsonValue] = []
    for identifier, value in sorted(leaves.items()):
        leaf = _object(value, f"leaf {identifier}")
        projected.append({
            "id": identifier,
            "mode": _text(leaf.get("mode"), "leaf mode"),
            "atomic_tests": _optional_text(leaf.get("atomic-tests"), "atomic-tests"),
            "atomic_execution": _text(leaf.get("atomic-execution"), "atomic-execution"),
            "atomic_validation": _text(leaf.get("atomic-validation"), "atomic-validation"),
            "plan_status": _optional_text(statuses.get(identifier), "plan status"),
            "tdd_order": _text(leaf.get("order"), "test order"),
            "target_files": _paths(_comma_list(leaf.get("target_files"), "target_files"), normalize_path),
        })
    return projected


def _project_composites(blocks: JsonValue) -> list[JsonValue]:
    projected: list[JsonValue] = []
    for identifier, value in sorted(_object(blocks, "composites").items()):
        composite = _object(value, f"composite {identifier}")
        children = _comma_list(composite.get("children"), "children")
        if any(not re.fullmatch(_SUBTASK_ID, child) for child in children):
            raise ValueError(f"invalid child identifier in composite {identifier}")
        projected.append({
            "id": identifier,
            "rollup": _text(composite.get("rollup"), "rollup"),
            "integration_validation": _text(composite.get("integration-validation"), "integration-validation"),
            "children": children,
        })
    return projected


def _contract_outcome(row: dict[str, JsonValue]) -> str:
    status = _text(row.get("status"), "contract check status")
    if status not in {"PASS", "FAIL"}:
        raise ValueError(f"invalid contract check status: {status}")
    return status


def _contract_failures(value: JsonValue, name: str) -> int:
    return sum(_contract_outcome(_object(row, name)) == "FAIL" for row in _array(value, name))


def _project_contract(value: JsonValue) -> dict[str, JsonValue]:
    contract = _object(value, "contract_check")
    acceptance: dict[str, JsonValue] = {}
    unnumbered = {"pass": 0, "fail": 0}
    for entry in _array(contract.get("acceptance"), "acceptance"):
        row = _object(entry, "acceptance row")
        identifier = _optional_text(row.get("criterion_id"), "criterion_id")
        status = _contract_outcome(row)
        if identifier is None:
            unnumbered[status.lower()] += 1
        elif acceptance.setdefault(identifier, status) != status:
            raise ValueError(f"conflicting contract checks for criterion {identifier}")
    return {"acceptance": acceptance,
            "unnumbered": {"pass": unnumbered["pass"], "fail": unnumbered["fail"]},
            "invariants_failed": _contract_failures(contract.get("invariants"), "invariants"),
            "off_limits_failed": _contract_failures(contract.get("off_limits"), "off_limits")}


def _project_stops(value: JsonValue) -> list[JsonValue]:
    projected: list[JsonValue] = []
    for event in _array(value, "run_log_events"):
        record = _object(event, "run-log event")
        if record.get("event") == "run-end":
            outcome = _text(record.get("outcome"), "run-end outcome")
            if outcome not in _RUN_END_OUTCOMES:
                raise ValueError("invalid run-end outcome")
            projected.append({"step": "run-end", "outcome": outcome})
        elif record.get("event") == "step" and record.get("outcome") in ("blocked", "failed"):
            step = _text(record.get("step"), "step name")
            if not step:
                raise ValueError("empty workflow step name")
            projected.append({"step": step, "outcome": record["outcome"]})
    return projected


def _project_quick(value: JsonValue) -> dict[str, JsonValue] | None:
    if value is None:
        return None
    quick = _object(value, "quick")
    contract = _object(quick.get("contract"), "quick contract")
    tdd = _object(quick.get("tdd"), "quick TDD")
    level = _optional_text(tdd.get("level"), "TDD level")
    if level is not None and level not in _TDD_LEVELS:
        raise ValueError("invalid quick TDD level")
    red = _optional_text(tdd.get("red-observed"), "red-observed") or ""
    observed = red.partition(" —")[0].strip()
    decomposed = quick.get("decomposed")
    if type(decomposed) is not bool:
        raise ValueError("quick decomposed: expected a boolean")
    return {"contract_sections": sorted(contract), "tdd_level": level,
            "red_observed": observed if observed in {"yes", "n-a"} else "absent", "decomposed": decomposed}


def _project_state(facts: dict[str, JsonValue], normalize_path: Callable[[str], str]) -> dict[str, JsonValue]:
    flow = _text(facts.get("flow"), "flow")
    if flow not in {"full", "quick"}:
        raise ValueError(f"invalid flow: {flow}")
    branch_model = _optional_text(facts.get("branch_model"), "branch_model")
    if branch_model not in (None, "per-leaf", "per-composite"):
        raise ValueError(f"invalid branch model: {branch_model}")
    phases = _object(facts.get("phases"), "phases")
    issues = _object(facts.get("issues"), "issues")
    fix_tasks = _integer(facts.get("fix_tasks"), "fix_tasks")
    if fix_tasks < 0:
        raise ValueError("fix_tasks must be nonnegative")
    return {
        "flow": flow,
        "branch_model": branch_model,
        "phases": {phase: _text(phases.get(phase), phase) for phase in _PHASES},
        "leaves": _project_leaves(facts, normalize_path),
        "composites": _project_composites(facts.get("composites")),
        "contract_check": _project_contract(facts.get("contract_check")),
        "issues": {kind: len(_array(issues.get(kind), f"{kind} issues")) for kind in ("approved", "deferred")},
        "fix_tasks": fix_tasks,
        "quick": _project_quick(facts.get("quick")) if flow == "quick" else None,
    }


def project_facts(
    facts: dict[str, JsonValue], *, case: str, workflow: str, workspace: Path,
    resolve_absolute: Callable[[str], PurePosixPath] | None = None,
) -> dict[str, JsonValue]:
    """Build a versioned semantic projection from already captured facts."""
    if not workspace.is_absolute():
        raise ValueError("projection requires the original absolute workspace path")
    normalize_path = _path_normalizer(workspace, resolve_absolute)
    commands = _object(facts.get("open_tests"), "open_tests")
    return {
        "schema_version": 1,
        "normalization_version": 1,
        "case": case,
        "workflow": workflow,
        **_project_state(facts, normalize_path),
        **_project_git(facts, normalize_path),
        "changed_paths": _paths(_strings(facts.get("changed_paths"), "changed_paths"), normalize_path),
        "open_tests": {"exit_code": _integer(commands.get("exit_code"), "open-test exit code")},
        "stops": _project_stops(facts.get("run_log_events")),
    }


def write_projection(output: Path, *, case: str, workflow: str, workspace: Path) -> None:
    """Read the facts document and write the projection for this check."""
    with reading("facts.json"):
        facts = _versioned_document(output / "facts.json")
        try:
            projection = project_facts(facts, case=case, workflow=workflow, workspace=workspace.absolute(),
                                       resolve_absolute=_physical_absolute)
        except Exception as error:
            raise SourceError("facts.json", str(error) or type(error).__name__) from error
    with reading("projection.json"):
        with tempfile.TemporaryDirectory(dir=output, prefix=".projection-") as temporary:
            staged = Path(temporary) / "projection.json"
            staged.write_bytes(canonical_json(projection))
            staged.replace(output / "projection.json")


def _pair_part(value: JsonValue, name: str) -> str:
    part = _text(value, name)
    if not _relative_path(part) or "/" in part or not part.isprintable():
        raise ValueError(f"{name}: expected a single path component")
    return part


def _store_directory(source: Path, parts: tuple[str, ...], *, create: bool = False) -> Path:
    directory = source
    for part in parts:
        directory /= part
        if create:
            directory.mkdir(mode=0o700, exist_ok=True)
        if not stat.S_ISDIR(directory.lstat().st_mode):
            raise ValueError(f"{directory}: expected a real directory")
    return directory


def _regular_bytes(path: Path) -> bytes:
    if not stat.S_ISREG(path.lstat().st_mode):
        raise ValueError(f"{path}: expected a regular file")
    with os.fdopen(os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK), "rb") as stream:
        if not stat.S_ISREG(os.fstat(stream.fileno()).st_mode):
            raise ValueError(f"{path}: expected a regular file")
        return stream.read()


def _canonical_document(path: Path) -> tuple[bytes, JsonValue]:
    body = _regular_bytes(path)
    try:
        value = loads_json(body.decode("utf-8"))
        if canonical_json(value) != body:
            raise ValueError("expected canonical JSON")
    except (ValueError, RecursionError) as error:
        raise ValueError(f"{path}: {error}") from error
    return body, value


def _closed_object(value: JsonValue, name: str, *fields: str) -> dict[str, JsonValue]:
    document = _object(value, name)
    if set(document) != set(fields):
        raise ValueError(f"{name}: invalid fields")
    return document


def _choice(value: JsonValue, name: str, choices: Collection[str], *, optional: bool = False) -> None:
    if optional and value is None:
        return
    if _text(value, name) not in choices:
        raise ValueError(f"{name}: invalid value")


def _counter(value: JsonValue, name: str) -> None:
    if _integer(value, name) < 0:
        raise ValueError(f"{name}: expected a nonnegative integer")


def _sorted_paths(value: JsonValue, name: str) -> None:
    paths = _strings(value, name)
    if paths != sorted(paths) or any(posixpath.isabs(path) for path in paths):
        raise ValueError(f"{name}: expected sorted normalized paths")


def _validate_progress(leaves: JsonValue, composites: JsonValue) -> None:
    leaf_ids = []
    for value in _array(leaves, "leaves"):
        leaf = _closed_object(value, "leaf", "id", "mode", "atomic_tests", "atomic_execution",
                              "atomic_validation", "plan_status", "tdd_order", "target_files")
        leaf_ids.append(_text(leaf["id"], "leaf id"))
        _choice(leaf["mode"], "leaf mode", {"red", "pinned", "n-a", "pre-tdd"})
        _choice(leaf["atomic_tests"], "atomic_tests", _TEST_STATUSES, optional=True)
        _choice(leaf["atomic_execution"], "atomic_execution", _PROGRESS_STATUSES)
        _choice(leaf["atomic_validation"], "atomic_validation", _PROGRESS_STATUSES)
        _choice(leaf["plan_status"], "plan_status", _PLAN_STATUSES, optional=True)
        _choice(leaf["tdd_order"], "tdd_order", {"git", "not-observed"})
        _sorted_paths(leaf["target_files"], "target_files")
    composite_ids = []
    for value in _array(composites, "composites"):
        composite = _closed_object(value, "composite", "id", "rollup", "integration_validation", "children")
        composite_ids.append(_text(composite["id"], "composite id"))
        _choice(composite["rollup"], "rollup", {"not-started", "in-progress", "done", "blocked"})
        _choice(composite["integration_validation"], "integration_validation", _PHASE_STATUSES | {"failed"})
        if any(not re.fullmatch(_SUBTASK_ID, child) for child in _strings(composite["children"], "children")):
            raise ValueError("children: invalid identifier")
    if (leaf_ids != sorted(set(leaf_ids)) or composite_ids != sorted(set(composite_ids))
            or set(leaf_ids).intersection(composite_ids)
            or any(not re.fullmatch(_SUBTASK_ID, identifier) for identifier in (*leaf_ids, *composite_ids))):
        raise ValueError("progress: expected sorted, distinct subtask identifiers")


def _validate_git_projection(commits: JsonValue, branches: JsonValue) -> None:
    aliases: dict[str, int] = {}
    seeds: set[str] = set()
    for number, value in enumerate(_array(commits, "commits"), 1):
        commit = _closed_object(value, "commit", "id", "parents", "type", "paths")
        alias = f"<C{number}>"
        if commit["id"] != alias or not set(_strings(commit["parents"], "parents")) <= aliases.keys():
            raise ValueError("commits: invalid commit alias or parent")
        kind = _text(commit["type"], "commit type")
        if not re.fullmatch(r"[a-z]+", kind):
            raise ValueError("commits: invalid commit type")
        _sorted_paths(commit["paths"], "commit paths")
        if kind == "seed":
            seeds.add(alias)
        aliases[alias] = number
    if not seeds:
        raise ValueError("commits: missing seed")

    tips = {name: _text(tip, "branch tip") for name, tip in _object(branches, "branches").items()}
    if "" in tips or not set(tips.values()) <= aliases.keys():
        raise ValueError("branches: invalid branch name or commit alias")

    def ordered_aliases() -> bool:
        names = [f"<B{index}>" for index in range(1, len(tips) + 1)]
        if not tips.keys() == set(names):
            return False
        positions = [aliases[tips[name]] for name in names]
        return positions == sorted(positions)

    if _SEED_BRANCH in tips:
        tips.pop(_SEED_BRANCH)
    elif not ordered_aliases():
        numbered = {f"<B{index}>" for index in range(1, len(tips))}
        unaliased = tips.keys() - numbered
        if len(unaliased) != 1 or tips[unaliased.pop()] not in seeds:
            raise ValueError("branches: invalid unaliased seed branch")
        # A seed branch can have an alias-shaped name. Ignore its original name when checking the sequence.
        tips = {name: tip for name, tip in tips.items() if name in numbered}
    if not ordered_aliases():
        raise ValueError("branches: expected aliases in commit order")


def _validate_validation_projection(document: dict[str, JsonValue]) -> None:
    contract = _closed_object(document["contract_check"], "contract_check", "acceptance", "unnumbered",
                              "invariants_failed", "off_limits_failed")
    for identifier, status in _object(contract["acceptance"], "acceptance").items():
        if not re.fullmatch(r"AC-\d+", identifier):
            raise ValueError("acceptance: invalid criterion identifier")
        _choice(status, "acceptance status", {"PASS", "FAIL"})
    counts = _closed_object(contract["unnumbered"], "unnumbered", "pass", "fail")
    for name, count in counts.items():
        _counter(count, f"unnumbered {name}")
    for name in ("invariants_failed", "off_limits_failed"):
        _counter(contract[name], name)
    for name, count in _closed_object(document["issues"], "issues", "approved", "deferred").items():
        _counter(count, f"{name} issues")
    _counter(document["fix_tasks"], "fix_tasks")


def _validate_projection(document: dict[str, JsonValue]) -> None:
    _choice(document["flow"], "flow", {"full", "quick"})
    _choice(document["branch_model"], "branch_model", {"per-leaf", "per-composite"}, optional=True)
    for name, status in _closed_object(document["phases"], "phases", *_PHASES).items():
        _choice(status, name, _PHASE_STATUSES)
    _validate_progress(document["leaves"], document["composites"])
    _validate_validation_projection(document)
    _validate_git_projection(document["commits"], document["branches"])
    _sorted_paths(document["changed_paths"], "changed_paths")
    open_tests = _closed_object(document["open_tests"], "open_tests", "exit_code")
    _integer(open_tests["exit_code"], "open-test exit code")

    for value in _array(document["stops"], "stops"):
        stop = _closed_object(value, "stop", "step", "outcome")
        step = _text(stop["step"], "stop step")
        if not step:
            raise ValueError("stop: empty workflow step name")
        outcomes = {"blocked", "failed"}
        _choice(stop["outcome"], "stop outcome", outcomes | _RUN_END_OUTCOMES if step == "run-end" else outcomes)

    if document["quick"] is not None:
        if document["flow"] != "quick":
            raise ValueError("quick: inconsistent with recorded flow")
        quick = _closed_object(document["quick"], "quick", "contract_sections", "tdd_level",
                               "red_observed", "decomposed")
        sections = [_text(title, "quick contract section")
                    for title in _array(quick["contract_sections"], "contract_sections")]
        if sections != sorted(set(sections)):
            raise ValueError("contract_sections: expected sorted, distinct headings")
        _choice(quick["tdd_level"], "tdd_level", _TDD_LEVELS, optional=True)
        _choice(quick["red_observed"], "red_observed", {"yes", "n-a", "absent"})
        if type(quick["decomposed"]) is not bool:
            raise ValueError("quick decomposed: expected a boolean")


def _projection_document(path: Path, case: str, workflow: str) -> tuple[bytes, dict[str, JsonValue]]:
    body, value = _canonical_document(path)
    document = _object(value, "projection")
    if (set(document) != _PROJECTION_FIELDS
            or any(type(document[key]) is not int or document[key] != 1
                   for key in ("schema_version", "normalization_version"))):
        raise ValueError(f"{path}: invalid projection shape or version")
    if (document["case"], document["workflow"]) != (case, workflow):
        raise ValueError(f"{path}: projection case or workflow differs")
    try:
        _validate_projection(document)
    except ValueError as error:
        raise ValueError(f"{path}: {error}") from error
    return body, document


def _unified_projection_diff(expected: dict[str, JsonValue], projection: dict[str, JsonValue]) -> bytes:
    def indented(value: JsonValue) -> list[str]:
        source = json.dumps(value, sort_keys=True, ensure_ascii=False, indent=2)
        return [line + "\n" for line in source.split("\n")]

    return "".join(unified_diff(indented(expected), indented(projection),
                                "expected/projection.json", "observed/projection.json")).encode("utf-8")


@contextmanager
def _locked_directory(directory: Path, operation: int) -> Iterator[None]:
    lock = os.open(directory, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        fcntl.flock(lock, operation)
        yield
    finally:
        os.close(lock)


def _publish_documents(parent: Path, name: str, documents: dict[str, bytes], *, candidate: bool = False) -> None:
    """Stage complete documents and serialize replacements in the store."""
    directory = parent / name
    with (_locked_directory(parent, fcntl.LOCK_EX),
          tempfile.TemporaryDirectory(dir=parent, prefix=".golden-") as temporary):
        stage = Path(temporary) / "documents"
        stage.mkdir(mode=0o700)
        for filename, contents in documents.items():
            (stage / filename).write_bytes(contents)
        try:
            _store_directory(parent, (name,))
        except FileNotFoundError:
            stage.rename(directory)
            return

        backup = Path(temporary) / "backup"
        backup.mkdir(mode=0o700)
        for filename in documents:
            try:
                old = _regular_bytes(directory / filename)
            except FileNotFoundError:
                continue
            if candidate and filename == "projection.json" and old != documents[filename]:
                raise ValueError(f"{directory}: candidate projection digest prefix already exists")
            (backup / filename).write_bytes(old)
        attempted: list[str] = []
        try:
            for filename in documents:
                attempted.append(filename)
                (stage / filename).replace(directory / filename)
        except (OSError, KeyboardInterrupt):
            for filename in reversed(attempted):
                original = backup / filename
                if original.exists():
                    original.replace(directory / filename)
                else:
                    (directory / filename).unlink(missing_ok=True)
            raise


def _candidate_origin(
    output: Path, case_root: Path, workflow: str, workspace: Path, run_log: Path | None, revision: str,
) -> str:
    if run_log is None:
        return "check"
    try:
        build = workspace.resolve().parent
        if workspace.resolve() != build / "workspace" or run_log.resolve() != build / "run-log":
            return "check"
        _, receipt = _canonical_document(build / REFERENCE_RECEIPT)
        if not isinstance(receipt, dict) or receipt.get("source_revision") != revision:
            return "check"
        capture = output / "capture"
        metadata = _versioned_document(capture / "capture.json")
        git = _versioned_document(capture / "git.json")
        evidence = {
            "schema_version": 1, "case": case_root.name, "workflow": workflow,
            "source_revision": revision, "case_sha256": case_digest(case_root),
            "workspace_sha256": metadata["tree_digest"], "run_log_sha256": tree_digest(capture / "run-log"),
            "head": git["head"], "refs": git["refs"],
        }
    except (OSError, ValueError, RuntimeError, KeyError):
        return "check"
    return "synthetic-reference" if receipt == evidence else "check"


@dataclass(frozen=True)
class AttemptCandidate:
    artifact_root: Path
    origin: str
    source_revision: str


def compare_projection(
    source: Path, output: Path, case_root: Path, workflow: str, *, workspace: Path,
    run_log: Path | None, steps: dict[str, JsonValue], update: bool, attempt: AttemptCandidate | None = None,
) -> tuple[dict[str, JsonValue], dict[str, JsonValue], Path | None]:
    """Compare a normalized check and optionally stage it for review."""
    case = _pair_part(case_root.name, "case")
    _pair_part(workflow, "workflow")
    with reading("projection.json"):
        body, projection = _projection_document(output / "projection.json", case, workflow)
    with reading("expected projection"):
        try:
            directory = _store_directory(source, (*_EXPECTED, case, workflow))
            expected_body, expected = _projection_document(directory / "projection.json", case, workflow)
        except FileNotFoundError:
            expected_body, expected = None, {}

    reason = None
    diff = b""
    if expected_body != body:
        reason = "missing-expected" if expected_body is None else "golden-mismatch"
        diff = _unified_projection_diff(expected, projection)
        with reading("compare/diff.txt"):
            comparison = _store_directory(output, ("compare",), create=True)
            (comparison / "diff.txt").write_bytes(diff)
    elif attempt is not None:
        with reading("compare"):
            comparison = _store_directory(output, ("compare",), create=True)
            comparison.chmod(0o700, follow_symlinks=False)
    status = "failed" if reason is not None else "passed"
    digest = hashlib.sha256(body).hexdigest()
    expected_digest = hashlib.sha256(expected_body).hexdigest() if expected_body is not None else None
    candidate = None
    if update:
        with reading("update candidate"):
            if attempt is None:
                revision = _git(source, "rev-parse", "--verify", "HEAD^{commit}").strip().decode("ascii")
                origin = _candidate_origin(output, case_root, workflow, workspace, run_log, revision)
                root, parts = source, _ARTIFACTS
            else:
                revision, origin = attempt.source_revision, attempt.origin
                root, parts = attempt.artifact_root, ("candidates",)
            metadata = {
                "schema_version": 1, "case": case, "workflow": workflow, "projection_sha256": digest,
                "steps": {stage: steps[stage] for stage in _EVIDENCE_STAGES},
                "origin": origin, "source_revision": revision,
            }
            missing = object()
            changed = sorted(key for key in expected.keys() | projection.keys()
                             if expected.get(key, missing) != projection.get(key, missing))
            parent = _store_directory(root, (*parts, case, workflow), create=True)
            prefix = digest[:12]
            _publish_documents(parent, prefix, {
                "projection.json": body, "diff.txt": diff,
                "changed-facts.json": canonical_json(changed), "candidate.json": canonical_json(metadata),
            }, candidate=True)
            candidate = parent / prefix
    return {"status": status, "reason": reason}, {
        "status": status, "expected_sha256": expected_digest, "projection_sha256": digest,
    }, candidate


def _read_candidate(candidate: Path) -> tuple[bytes, str, str, str, str, str]:
    if not stat.S_ISDIR(candidate.lstat().st_mode):
        raise ValueError("candidate must be a real directory")
    with _locked_directory(candidate.parent.resolve(), fcntl.LOCK_SH):
        _, value = _canonical_document(candidate / "candidate.json")
        metadata = _object(value, "candidate")
        version = metadata.get("schema_version")
        if type(version) is not int or version != 1:
            raise ValueError("candidate: unsupported schema_version")

        steps = metadata.get("steps")
        for name in _EVIDENCE_STAGES:
            stage = steps.get(name) if isinstance(steps, dict) else None
            if not isinstance(stage, dict) or stage.get("status") != "passed":
                raise CandidateRefused(f"candidate evidence did not pass: {name}")

        case = _pair_part(metadata.get("case"), "case")
        workflow = _pair_part(metadata.get("workflow"), "workflow")
        origin = _text(metadata.get("origin"), "origin")
        revision = _text(metadata.get("source_revision"), "source_revision")
        if origin not in {"check", "synthetic-reference"} and not re.fullmatch(
            r"attempt:[a-z0-9][a-z0-9-]{0,63}/a-[0-9a-f]{16}", origin,
        ):
            raise ValueError("candidate: invalid origin")
        if not re.fullmatch(r"[0-9a-f]{40}", revision):
            raise ValueError("candidate: invalid source_revision")
        body, projection = _projection_document(candidate / "projection.json", case, workflow)
        digest = hashlib.sha256(body).hexdigest()
        if metadata.get("projection_sha256") != digest:
            raise ValueError("candidate: projection digest differs")
        _, changed_facts = _canonical_document(candidate / "changed-facts.json")
        changed = _strings(changed_facts, "changed-facts.json")
        if len(set(changed)) != len(changed) or not set(changed) <= projection.keys():
            raise ValueError("candidate: invalid changed projection fields")
        _regular_bytes(candidate / "diff.txt").decode("utf-8")
    return body, case, workflow, digest, origin, revision


def accept_expected(source: Path, candidate: Path, *, reason: str, reviewed_by: str) -> dict[str, JsonValue]:
    """Publish a reviewed projection only after its required evidence passed."""
    if not reason.strip() or not reviewed_by.strip():
        raise ValueError("acceptance requires a nonempty reason and reviewer")
    try:
        body, case, workflow, digest, origin, revision = _read_candidate(candidate)
    except FileNotFoundError as error:
        raise ValueError(f"missing candidate evidence: {error.filename}") from error

    timestamp = datetime.now(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")
    review = {
        "schema_version": 1, "projection_sha256": digest, "normalization_version": 1,
        "source_revision": revision, "origin": origin, "reason": reason,
        "reviewed_by": reviewed_by, "reviewed_at": timestamp,
    }
    parent = _store_directory(source, (*_EXPECTED, case), create=True)
    _publish_documents(parent, workflow, {"projection.json": body, "review.json": canonical_json(review)})
    return {"schema_version": 1, "case": case, "workflow": workflow, "projection_sha256": digest}
