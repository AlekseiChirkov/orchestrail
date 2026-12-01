"""Extract versioned facts from golden-run evidence."""

from __future__ import annotations

import ast
import hashlib
import os
import re
from collections import defaultdict
from fnmatch import fnmatchcase
from pathlib import Path
from typing import cast

from golden_capture import SourceError, git_blob, git_tree, reading
from golden_cases import (
    CONTEXT_DIRECTORY, JsonValue, _declared_test_nodes, _tree_files, _versioned_document, canonical_json, loads_json,
)


_TASKS = Path(CONTEXT_DIRECTORY) / "tasks"
_PHASES = ("discovery", "execution", "validation")
_PHASE_STATUSES = {"not-started", "in-progress", "complete"}
_PROGRESS_STATUSES = _PHASE_STATUSES | {"blocked", "skipped", "failed"}
_TEST_STATUSES = {"not-started", "red", "pinned", "green", "n-a", "failed"}
_PLAN_STATUSES = {"not-started", "in-progress", "done", "reviewed", "deferred", "blocked", "not-reached"}
_SUBTASK_ID = r"T-[0-9]{2,}[a-z]?(?:-fix-[a-z0-9]+(?:-[a-z0-9]+)*)?"
_BLOCK = re.compile(rf"(?:(\[[^\]]+\]) )?({_SUBTASK_ID}) \| ([^|]+) \| (.+)")
_FIELD = re.compile(r"([a-z][a-z0-9_-]*):\s*(.*)")
_FENCE = re.compile(r" {0,3}(`{3,}|~{3,})")
_DIGEST_NAMES = r"test_\w+(?:, test_\w+)*"
_DIGEST_FRAGMENT = re.compile(rf".+ → ({_DIGEST_NAMES})")
_DIGEST_PREFIX = "tdd: red digest — "
_ISSUE = re.compile(r"^\s*(?:[-*]\s*)?\[?(\d+)\]?[.):]?\s")


def _document(lines: list[str], heading_level: int) -> tuple[list[str], dict[str, list[str]]]:
    preamble: list[str] = []
    sections: dict[str, list[str]] = {}
    current = preamble
    fence = ""
    prefix = "#" * heading_level + " "
    for line in lines:
        marker = _FENCE.match(line)
        if marker:
            symbol = marker[1]
            if not fence:
                fence = symbol
            elif symbol.startswith(fence) and not line[marker.end():].strip():
                fence = ""
            continue
        if fence:
            continue
        if line.startswith(prefix):
            title = line[len(prefix):].strip()
            if title in sections:
                raise ValueError(f"ambiguous duplicate heading: {title}")
            current = sections[title] = []
        else:
            current.append(line)
    if fence:
        raise ValueError("unclosed Markdown code fence")
    return preamble, sections


def _fields(lines: list[str], expected: set[str], *, prefix: str = "") -> dict[str, str]:
    values = {}
    for line in lines:
        if not line.startswith(prefix):
            continue
        field = _FIELD.fullmatch(line[len(prefix):])
        if field and field[1] in expected:
            key, value = field.groups()
            if key in values:
                raise ValueError(f"ambiguous duplicate field: {key}")
            values[key] = value.strip()
    return values


def _required(sections: dict[str, list[str]], title: str) -> list[str]:
    if title not in sections:
        raise ValueError(f"missing section: {title}")
    return sections[title]


def _find_task(workspace: Path, seed: Path) -> Path:
    candidates = []
    for status in ("todo", "completed"):
        for state in (workspace / _TASKS / status).glob("*/state.md"):
            relative = state.relative_to(workspace)
            baseline = seed / relative
            if not baseline.exists() or state.read_bytes() != baseline.read_bytes():
                candidates.append(relative.parent)
    if len(candidates) != 1:
        raise ValueError(f"expected exactly one new or changed task state, found {len(candidates)}")
    return candidates[0]


def _phases(sections: dict[str, list[str]]) -> dict[str, str]:
    phases = _fields(_required(sections, "Phases"), set(_PHASES), prefix="- ")
    for name in _PHASES:
        if phases.get(name) not in _PHASE_STATUSES:
            raise ValueError(f"missing or invalid phase status: {name}")
    return phases


def _block_header(line: str) -> tuple[bool, str, dict[str, JsonValue]]:
    match = _BLOCK.fullmatch(line)
    if not match:
        raise ValueError(f"unparsable block header: {line}")
    prefix, identifier, name, fields = match.groups()
    composite = prefix == "[composite]"
    expected = ({"rollup": {"not-started", "in-progress", "done", "blocked"},
                 "integration-validation": {"not-started", "in-progress", "complete", "failed"}}
                if composite else {"atomic-execution": _PROGRESS_STATUSES,
                                   "atomic-validation": _PROGRESS_STATUSES,
                                   "atomic-tests": _TEST_STATUSES})
    block: dict[str, JsonValue] = {"name": name.strip()}
    for field in fields.split("|"):
        parsed = _FIELD.fullmatch(field.strip())
        if not parsed or parsed[1] in block:
            raise ValueError(f"unparsable block header: {line}")
        block[parsed[1]] = parsed[2]
    for field, choices in expected.items():
        if field == "atomic-tests" and field not in block:
            continue
        if block.get(field) not in choices:
            raise ValueError(f"unparsable block header for {identifier}: missing or invalid {field}")
    return composite, identifier, block


def _progress(lines: list[str]) -> tuple[dict[str, JsonValue], dict[str, JsonValue]]:
    leaves: dict[str, JsonValue] = {}
    composites: dict[str, JsonValue] = {}
    block: dict[str, JsonValue] | None = None
    field = ""
    for line in lines:
        if not line.strip():
            continue
        if not line[0].isspace():
            composite, identifier, block = _block_header(line)
            if identifier in leaves or identifier in composites:
                raise ValueError(f"ambiguous duplicate progress block: {identifier}")
            (composites if composite else leaves)[identifier] = block
            field = ""
        elif line.startswith("  ") and not line[2:3].isspace() and block is not None:
            parsed = _FIELD.fullmatch(line[2:])
            if not parsed:
                raise ValueError(f"unparsable progress field: {line.strip()}")
            field, value = parsed.groups()
            if field == "notes":
                cast(list[JsonValue], block.setdefault("notes", [])).append(value)
            elif field != "repo":
                if field in block:
                    raise ValueError(f"ambiguous duplicate progress field: {field}")
                block[field] = value
        elif block is not None and line.startswith("   ") and field == "notes":
            cast(list[JsonValue], block["notes"]).append(line.strip())
        elif block is None or not line.startswith("   ") or not field:
            raise ValueError(f"unparsable progress line: {line.strip()}")
    return leaves, composites


def _leaf_notes(lines: list[str]) -> tuple[set[str], set[str], list[str]]:
    modes: set[str] = set()
    justification = []
    names: set[str] = set()
    for line in lines:
        digest = False
        for raw_piece in line.split("; "):
            piece = raw_piece.strip()
            if piece.startswith(_DIGEST_PREFIX):
                digest = True
                for group in re.findall(rf"→\s*({_DIGEST_NAMES})(?!\w)", piece[len(_DIGEST_PREFIX):]):
                    names.update(group.split(", "))
                continue
            continuation = _DIGEST_FRAGMENT.fullmatch(piece)
            if digest and continuation and not piece.startswith(("tdd:", "context-", "verification:")):
                names.update(continuation[1].split(", "))
                continue
            digest = False
            if piece.startswith("tdd: characterize —"):
                modes.add("pinned")
            elif piece.startswith("tdd: none —"):
                modes.add("n-a")
                justification.append(piece.removeprefix("tdd: none —").strip())
    return names, modes, justification


def _test_nodes(
    workspace: Path, head: str | None, patterns: list[str], names: set[str],
) -> dict[str, list[str]]:
    nodes: dict[str, list[str]] = defaultdict(list)
    if not names:
        return nodes
    tracked = git_tree(workspace, head) if head is not None else {}
    paths = (tracked if head is not None else
             {os.fsdecode(relative): path for relative, path in _tree_files(workspace, workspace)})
    for name in sorted(paths):
        if not any(fnmatchcase(name, pattern) or fnmatchcase(name, pattern.replace("**/", ""))
                   for pattern in patterns):
            continue
        with reading(name):
            if head is not None:
                mode, object_id = tracked[name]
                if mode not in {"100644", "100755"}:
                    raise ValueError("expected a Git blob containing test source")
                content = git_blob(workspace, object_id)
            else:
                content = cast(Path, paths[name]).read_bytes()
            body = ast.parse(content, filename=name).body
        for node in _declared_test_nodes(body, name):
            function = node.rsplit("::", 1)[-1]
            if function in names:
                nodes[function].append(node)
    for name, matches in nodes.items():
        if len({node.split("::", 1)[0] for node in matches}) > 1:
            raise SourceError(f"test_globs: {name}", f"ambiguous test definitions: {', '.join(matches)}")
    return nodes


def _populate_tests(
    leaves: dict[str, JsonValue], quick: dict[str, JsonValue] | None,
    workspace: Path, head: str | None, patterns: list[str],
) -> None:
    targets = []
    for identifier, value in leaves.items():
        block = cast(dict[str, JsonValue], value)
        names, modes, justification = _leaf_notes(cast(list[str], block.get("notes", [])))
        if len(modes) > 1:
            raise ValueError(f"ambiguous TDD mode for {identifier}")
        mode = "red" if "atomic-tests" in block else "pre-tdd"
        block.update(mode=next(iter(modes), mode), none_justifications=justification,
                     order="git" if head is not None else "not-observed")
        targets.append((block, names))
    if quick is not None:
        tdd = cast(dict[str, JsonValue], quick["tdd"])
        targets.append((tdd, set(cast(list[str], tdd["tests"]))))
    all_names = {name for _, names in targets for name in names}
    nodes = _test_nodes(workspace, head, patterns, all_names)
    for target, names in targets:
        resolved = {name: nodes[name] for name in sorted(names) if name in nodes}
        target["test_names"] = sorted(names)
        target["test_nodes"] = resolved
        if quick is None or target is not quick["tdd"]:
            target["tests"] = {name: matches[0].split("::", 1)[0] for name, matches in resolved.items()}


def _rows(lines: list[str], required: set[str]) -> list[dict[str, str]]:
    table = []
    for line in lines:
        if line.lstrip().startswith("|"):
            cells = re.split(r"(?<!\\)\|", line.strip().removeprefix("|").removesuffix("|"))
            table.append([cell.strip() for cell in cells])
    if len(table) < 2 or not required.issubset(table[0]) or len(set(table[0])) != len(table[0]):
        raise ValueError(f"missing or malformed table for columns {', '.join(sorted(required))}")
    columns, divider, *body = table
    if len(divider) != len(columns) or not all(re.fullmatch(r":?-{2,}:?", cell) for cell in divider):
        raise ValueError("malformed table delimiter")
    if any(len(row) != len(columns) for row in body):
        raise ValueError("malformed table row")
    return [dict(zip(columns, row)) for row in body]


def _plan(path: Path) -> dict[str, str]:
    _, sections = _document(path.read_text(encoding="utf-8").splitlines(), 2)
    statuses = {}
    for row in _rows(_required(sections, "Subtasks"), {"ID", "Status"}):
        identifier, status = row["ID"], row["Status"]
        if not re.fullmatch(_SUBTASK_ID, identifier) or status not in _PLAN_STATUSES:
            raise ValueError(f"invalid subtask ID or status: {identifier}, {status}")
        if identifier in statuses:
            raise ValueError(f"ambiguous duplicate subtask status: {identifier}")
        statuses[identifier] = status
    return statuses


def _contract_check(lines: list[str], *, complete: bool) -> dict[str, JsonValue]:
    _, sections = _document(lines, 3)
    checks: dict[str, JsonValue] = {}
    for title, key, column in (("Acceptance Criteria", "acceptance", "Criterion"),
                               ("Invariants", "invariants", "Invariant"),
                               ("Off-limits", "off_limits", "Constraint")):
        rows: list[JsonValue] = []
        checks[key] = rows
        if not complete and title not in sections:
            continue
        for row in _rows(_required(sections, title), {column, "Status"}):
            status = re.match(r"(?:PASS|FAIL)\b", row["Status"])
            if status is None:
                raise ValueError(f"{title}: unrecognized row status {row['Status']!r}")
            criterion = re.search(r"\bAC-\d+\b", row[column]) if key == "acceptance" else None
            rows.append({"criterion_id": criterion[0] if criterion else None, "text": row[column],
                         "status": status[0], "detail": row["Status"]})
    return checks


def _issues(lines: list[str]) -> dict[str, JsonValue]:
    _, sections = _document(lines, 3)
    issues: dict[str, JsonValue] = {}
    seen: set[int] = set()
    for title in ("Approved", "Deferred"):
        entries: list[JsonValue] = []
        issues[title.lower()] = entries
        for line in sections.get(title, []):
            if line.strip() in {"", "None"}:
                continue
            entry = _ISSUE.match(line)
            if entry is None:
                raise SourceError(f"Issue List / {title}", f"unrecognized entry: {line.strip()}")
            identifier = int(entry[1])
            if identifier in seen:
                raise SourceError(f"Issue List / {title}", f"ambiguous duplicate issue number: {identifier}")
            seen.add(identifier)
            entries.append({"id": identifier, "text": line[entry.end():].strip()})
    return issues


def _quick(
    sections: dict[str, list[str]], task: Path, has_progress: bool, *, required: bool,
) -> dict[str, JsonValue] | None:
    contract_title, tdd_title = "Contract (quick)", "TDD (quick)"
    if not required and contract_title not in sections and tdd_title not in sections:
        return None
    contract_lines = _required(sections, contract_title) if required else sections.get(contract_title, [])
    tdd_lines = _required(sections, tdd_title) if required else sections.get(tdd_title, [])
    _, contract = _document(contract_lines, 3)
    tdd: dict[str, JsonValue] = dict(_fields(tdd_lines, {
        "level", "tests", "red-observed", "green-observed", "target_files",
    }))
    tdd["tests"] = [name.strip() for name in str(tdd.get("tests", "")).split(",") if name.strip()]
    return {"contract": contract, "tdd": tdd,
            "decomposed": has_progress or any(path.is_dir() for path in task.glob("T-*"))}


def _file_hashes(root: Path) -> dict[bytes, bytes]:
    resolved = root.resolve(strict=True)
    hashes = {}
    for name, path in _tree_files(resolved, resolved, ignored_directories={".git"}):
        with path.open("rb") as source:
            hashes[name] = hashlib.file_digest(source, "sha256").digest()
    return hashes


def _changed_paths(workspace: Path, seed: Path, overlay: Path | None) -> list[str]:
    baseline = _file_hashes(seed)
    if overlay is not None:
        baseline.update(_file_hashes(overlay))
    final = _file_hashes(workspace)
    return [name.decode("utf-8") for name in sorted(baseline.keys() | final.keys())
            if baseline.get(name) != final.get(name)]


def _run_log_events(run_log: Path) -> list[JsonValue]:
    events: dict[tuple[str, int], JsonValue] = {}
    for path in sorted(run_log.rglob("*.jsonl")):
        source = f"run-log/{path.relative_to(run_log).as_posix()}"
        with reading(source):
            lines = path.read_text(encoding="utf-8").splitlines()
        for number, line in enumerate(lines, 1):
            with reading(f"{source}:{number}"):
                event = loads_json(line)
                if not isinstance(event, dict):
                    raise ValueError("run-log event must be a JSON object")
                run, seq = event.get("run_id"), event.get("seq")
                if not isinstance(run, str) or not run or type(seq) is not int or seq < 0:
                    raise ValueError("run-log event needs a run identity and integer sequence")
                if (run, seq) in events:
                    raise ValueError(f"ambiguous duplicate event for {run} at sequence {seq}")
                events[run, seq] = event
    return [events[key] for key in sorted(events)]


def extract_facts(
    output: Path, case_root: Path, test_globs: list[str], *, workflow_entry: str, commits: bool, expect_flow: str,
    overlay: Path | None = None,
) -> None:
    """Read the capture and publish deterministic raw facts for later evaluation stages."""
    capture = output / "capture"
    workspace = capture / "workspace"
    seed = case_root / "project"
    with reading(_TASKS.as_posix()):
        task = _find_task(workspace, seed)
    state_path = task / "state.md"
    with reading(state_path.as_posix()):
        metadata, sections = _document((workspace / state_path).read_text(encoding="utf-8").splitlines(), 2)
        top = _fields(metadata, {"flow", "kind", "branch_model"})
        flow = top.get("flow")
        if flow not in ("full", "quick"):
            raise ValueError("missing or invalid flow")
        kind = top.get("kind")
        if workflow_entry == "bugfix" and kind != "bugfix":
            raise ValueError("missing or invalid kind: expected 'bugfix'")
        phases = _phases(sections)
    matching_flow = flow == expect_flow
    with reading(f"{state_path} / Subtask Progress"):
        progress = (_required(sections, "Subtask Progress") if flow == "full" and matching_flow
                    else sections.get("Subtask Progress", []))
        leaves, composites = _progress(progress)
    with reading(f"{state_path} / branch_model"):
        branch_model = top.get("branch_model")
        if "branch_model" in top and branch_model not in ("per-leaf", "per-composite"):
            raise ValueError(f"invalid branch model: {branch_model!r}")
        blocks = (*leaves.values(), *composites.values())
        if branch_model is None and any("branch" in cast(dict[str, JsonValue], block) for block in blocks):
            branch_model = "per-leaf"
    plan = None
    if flow == "full":
        with reading(f"{task}/plan.md"):
            try:
                plan = _plan(workspace / task / "plan.md")
            except FileNotFoundError:
                if matching_flow:
                    raise
    with reading(f"{state_path} / Contract Check"):
        completed_validation = phases["validation"] == "complete"
        contract_lines = (_required(sections, "Contract Check") if completed_validation
                          else sections.get("Contract Check", []))
        contract = _contract_check(contract_lines, complete=completed_validation)
    with reading(f"{state_path} / Issue List"):
        issues = _issues(sections.get("Issue List", []))
    with reading(f"{state_path} / quick records"):
        quick = (_quick(sections, workspace / task, bool(leaves or composites), required=matching_flow)
                 if flow == "quick" or not matching_flow else None)
    with reading(f"{state_path} / Fix-Tasks"):
        fields = _fields(sections.get("Fix-Tasks", []), {"fixes-count"})
        fix_tasks = int(fields.get("fixes-count", "0"))
        if fix_tasks < 0:
            raise ValueError("fixes-count must be nonnegative")
    with reading("git.json"):
        git = _versioned_document(capture / "git.json")
        if (not isinstance(git.get("head"), str) or not isinstance(git.get("seed_commit"), str)
                or not isinstance(git.get("refs"), dict) or not isinstance(git.get("commits"), list)):
            raise ValueError("missing or invalid Git snapshot fields")
    with reading(f"{state_path} / TDD evidence"):
        head = str(git["head"]) if commits else None
        _populate_tests(leaves, quick, workspace, head, test_globs)
    with reading("workspace and baseline tree"):
        paths = _changed_paths(workspace, seed, overlay)
    with reading("run-log"):
        events = _run_log_events(capture / "run-log")
    with reading("commands.json / open_tests"):
        commands = _versioned_document(capture / "commands.json")
        open_tests = commands.get("open_tests")
        if not isinstance(open_tests, dict):
            raise ValueError("missing or invalid open-test result")
        code = open_tests.get("exit_code")
        if type(code) is not int and open_tests.get("reason") != "pytest-unavailable":
            raise ValueError(str(open_tests.get("reason") or "missing open-test exit code"))
    facts: dict[str, JsonValue] = {
        "schema_version": 1, "task_directory": task.as_posix(), "flow": flow, "kind": kind,
        "phases": phases, "leaves": leaves, "composites": composites, "plan_statuses": plan,
        "plan_order": list(plan) if plan is not None else [],
        "contract_check": contract, "issues": issues, "fix_tasks": fix_tasks, "quick": quick,
        "head": git["head"], "seed_commit": git["seed_commit"], "commits": git["commits"],
        "refs": git["refs"], "branch_model": branch_model, "changed_paths": paths,
        "run_log_events": events, "open_tests": {"exit_code": code},
    }
    with reading("facts.json"):
        (output / "facts.json").write_bytes(canonical_json(facts))
