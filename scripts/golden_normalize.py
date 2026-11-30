"""Project captured golden-run facts into canonical semantic evidence."""

from __future__ import annotations

import posixpath
import re
import tempfile
from collections.abc import Callable
from pathlib import Path, PurePosixPath

from golden_capture import SourceError, reading
from golden_cases import JsonValue, _strings, _versioned_document, canonical_json
from golden_semantics import _SUBTASK_ID


_PHASES = ("discovery", "execution", "validation")
_COMMIT_ID = re.compile(r"[0-9a-fA-F]{7,}")
_COMMIT_TYPE = re.compile(r"^(?P<type>[a-z]+)(?:\([^)]*\))?!?: ")
_HEAD_REF = "refs/heads/"
_SEED_BRANCH = "main"
_TDD_LEVELS = {"unit", "integration", "contract", "smoke", "none"}
_RUN_END_OUTCOMES = {"completed", "stopped", "failed", "abandoned"}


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
