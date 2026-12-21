"""Extract and evaluate versioned golden-run evidence."""

from __future__ import annotations

import ast
import hashlib
import io
import os
import re
import tempfile
import tokenize
from collections import defaultdict
from collections.abc import Callable, Iterator, Mapping
from contextlib import contextmanager
from dataclasses import dataclass, field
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


def _matches_path(path: str, patterns: list[str]) -> bool:
    return any(fnmatchcase(path, pattern) or fnmatchcase(path, pattern.replace("**/", ""))
               for pattern in patterns)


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
        if not _matches_path(name, patterns):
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
        status = block.get("atomic-tests")
        mode = "pre-tdd" if status is None else "n-a" if status == "n-a" else "red"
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


def _contract_rows(
    sections: dict[str, list[str]], title: str, column: str, *, complete: bool,
) -> list[JsonValue]:
    rows: list[JsonValue] = []
    if not complete and title not in sections:
        return rows
    for row in _rows(_required(sections, title), {column, "Status"}):
        status = re.match(r"(?:PASS|FAIL)\b", row["Status"])
        if status is None:
            raise ValueError(f"{title}: unrecognized row status {row['Status']!r}")
        criterion = re.search(r"\bAC-\d+\b", row[column]) if column == "Criterion" else None
        rows.append({"criterion_id": criterion[0] if criterion else None, "text": row[column],
                     "status": status[0], "detail": row["Status"]})
    return rows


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


def _changed_paths(workspace: Path, seed: Path, overlay: Path | Mapping[bytes, bytes] | None) -> list[str]:
    baseline = _file_hashes(seed)
    if overlay is not None:
        baseline.update(_file_hashes(overlay) if isinstance(overlay, Path) else overlay)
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


_Fact = dict[str, JsonValue]


@dataclass
class ExtractedFacts:
    """Facts and source failures collected from one captured workspace."""

    facts: _Fact = field(default_factory=lambda: {"schema_version": 1})
    errors: dict[str, SourceError] = field(default_factory=dict)

    @property
    def first_error(self) -> SourceError | None:
        return next(iter(self.errors.values()), None)

    @contextmanager
    def read(self, source: str, *fields: str) -> Iterator[None]:
        try:
            with reading(source):
                yield
        except SourceError as error:
            for name in fields:
                self.errors[name] = error

    def unavailable(self, *fields: str) -> SourceError | None:
        for name in fields:
            if name in self.errors:
                return self.errors[name]
            value: JsonValue = self.facts
            for key in name.split("."):
                if not isinstance(value, dict) or key not in value:
                    return self.errors.get(key) or self.first_error or SourceError("facts.json", f"missing {name}")
                value = value[key]
        return None


def _read_task_facts(
    extraction: ExtractedFacts, workspace: Path, task: Path, *, workflow_entry: str, expect_flow: str,
) -> None:
    facts, state_path = extraction.facts, task / "state.md"
    source = state_path.as_posix()
    with extraction.read(source, "state"):
        metadata, sections = _document((workspace / state_path).read_text(encoding="utf-8").splitlines(), 2)
    if "state" in extraction.errors:
        return
    top: dict[str, str] = {}
    with extraction.read(source, "flow", "kind", "branch_model"):
        top = _fields(metadata, {"flow", "kind", "branch_model"})
    if "flow" not in extraction.errors:
        with extraction.read(source, "flow"):
            if top.get("flow") not in ("full", "quick"):
                raise ValueError("missing or invalid flow")
            facts["flow"] = top["flow"]
        with extraction.read(source, "kind"):
            kind = top.get("kind")
            if workflow_entry == "bugfix" and kind != "bugfix":
                raise ValueError("missing or invalid kind: expected 'bugfix'")
            facts["kind"] = kind
    with extraction.read(source, "phases"):
        facts["phases"] = _phases(sections)
    flow = facts.get("flow")
    matching_flow = flow == expect_flow
    with extraction.read(f"{source} / Subtask Progress", "leaves", "composites"):
        progress = (_required(sections, "Subtask Progress") if flow == "full" and matching_flow
                    else sections.get("Subtask Progress", []))
        facts["leaves"], facts["composites"] = _progress(progress)
    if "branch_model" not in extraction.errors:
        with extraction.read(f"{source} / branch_model", "branch_model"):
            branch_model = top.get("branch_model")
            if "branch_model" in top and branch_model not in ("per-leaf", "per-composite"):
                raise ValueError(f"invalid branch model: {branch_model!r}")
            if branch_model is None:
                error = extraction.unavailable("leaves", "composites")
                if error is not None:
                    raise error
                blocks = (*cast(_Fact, facts["leaves"]).values(), *cast(_Fact, facts["composites"]).values())
                if any("branch" in cast(_Fact, block) for block in blocks):
                    branch_model = "per-leaf"
            facts["branch_model"] = branch_model
    if flow == "full":
        with extraction.read(f"{task}/plan.md", "plan_statuses", "plan_order"):
            plan = None
            try:
                plan = _plan(workspace / task / "plan.md")
            except FileNotFoundError:
                if matching_flow:
                    raise
            facts.update(plan_statuses=plan, plan_order=list(plan) if plan is not None else [])
    elif flow == "quick":
        facts.update(plan_statuses=None, plan_order=[])
    phases = cast(_Fact, facts.get("phases", {}))
    _read_contract_facts(extraction, source, sections, phases.get("validation"))
    with extraction.read(f"{source} / Issue List", "issues"):
        facts["issues"] = _issues(sections.get("Issue List", []))
    if flow is not None:
        with extraction.read(f"{source} / quick records", "quick"):
            facts["quick"] = (_quick(sections, workspace / task, "Subtask Progress" in sections, required=matching_flow)
                              if flow == "quick" or not matching_flow else None)
    with extraction.read(f"{source} / Fix-Tasks", "fix_tasks"):
        fixes = int(_fields(sections.get("Fix-Tasks", []), {"fixes-count"}).get("fixes-count", "0"))
        if fixes < 0:
            raise ValueError("fixes-count must be nonnegative")
        facts["fix_tasks"] = fixes


def _read_contract_facts(
    extraction: ExtractedFacts, source: str, sections: dict[str, list[str]], validation: JsonValue,
) -> None:
    source = f"{source} / Contract Check"
    with extraction.read(source, "contract_check"):
        lines = _required(sections, "Contract Check") if validation == "complete" else sections.get("Contract Check", [])
        _, tables = _document(lines, 3)
    if "contract_check" in extraction.errors:
        return
    contract: _Fact = {}
    for title, key, column in (("Acceptance Criteria", "acceptance", "Criterion"),
                               ("Invariants", "invariants", "Invariant"), ("Off-limits", "off_limits", "Constraint")):
        with extraction.read(source, f"contract_check.{key}"):
            if validation is None and title not in tables:
                error = extraction.unavailable("phases")
                if error is not None:
                    raise error
            contract[key] = _contract_rows(tables, title, column, complete=validation == "complete")
    extraction.facts["contract_check"] = contract


def _read_test_facts(
    extraction: ExtractedFacts, workspace: Path, test_globs: list[str], *, commits: bool,
) -> None:
    facts = extraction.facts
    if commits and extraction.unavailable("head") is not None:
        return
    if "task_directory" not in facts:
        return
    source = f"{facts['task_directory']}/state.md / TDD evidence"
    head = str(facts["head"]) if commits else None
    if "leaves" in facts:
        with extraction.read(source, "leaf_tests"):
            _populate_tests(cast(_Fact, facts["leaves"]), None, workspace, head, test_globs)
    if isinstance(facts.get("quick"), dict):
        with extraction.read(source, "quick_tests"):
            _populate_tests({}, cast(_Fact, facts["quick"]), workspace, head, test_globs)


def extract_facts(
    output: Path, case_root: Path, test_globs: list[str], *, workflow_entry: str, commits: bool, expect_flow: str,
    overlay: Path | Mapping[bytes, bytes] | None = None,
) -> ExtractedFacts:
    """Read independent sources and publish facts only when every source is verified."""
    extraction = ExtractedFacts()
    facts = extraction.facts
    capture = output / "capture"
    workspace = capture / "workspace"
    seed = case_root / "project"
    task = None
    with extraction.read(_TASKS.as_posix(), "task_directory"):
        task = _find_task(workspace, seed)
        facts["task_directory"] = task.as_posix()
    if task is not None:
        _read_task_facts(extraction, workspace, task, workflow_entry=workflow_entry, expect_flow=expect_flow)
    with extraction.read("git.json", "head", "seed_commit", "refs", "commits"):
        git = _versioned_document(capture / "git.json")
        if (not isinstance(git.get("head"), str) or not isinstance(git.get("seed_commit"), str)
                or not isinstance(git.get("refs"), dict) or not isinstance(git.get("commits"), list)):
            raise ValueError("missing or invalid Git snapshot fields")
        facts.update({key: git[key] for key in ("head", "seed_commit", "refs", "commits")})
    _read_test_facts(extraction, workspace, test_globs, commits=commits)
    with extraction.read("workspace and baseline tree", "changed_paths"):
        facts["changed_paths"] = _changed_paths(workspace, seed, overlay)
    with extraction.read("run-log", "run_log_events"):
        facts["run_log_events"] = _run_log_events(capture / "run-log")
    with extraction.read("commands.json / open_tests", "open_tests"):
        commands = _versioned_document(capture / "commands.json")
        open_tests = commands.get("open_tests")
        if not isinstance(open_tests, dict):
            raise ValueError("missing or invalid open-test result")
        code = open_tests.get("exit_code")
        if type(code) is not int and open_tests.get("reason") != "pytest-unavailable":
            raise ValueError(str(open_tests.get("reason") or "missing open-test exit code"))
        facts["open_tests"] = {"exit_code": code}
    if extraction.first_error is None:
        with extraction.read("facts.json", "facts.json"):
            with tempfile.TemporaryDirectory(dir=output, prefix=".facts-") as temporary:
                staged = Path(temporary) / "facts.json"
                staged.write_bytes(canonical_json(facts))
                staged.replace(output / "facts.json")
    return extraction


_Assertion = dict[str, JsonValue]
_Blocks = dict[str, _Fact]
_ASSERTIONS = tuple(f"SA-{number:02d}" for number in range(1, 16))
_PRE_TDD_NOTE = "pre-TDD task, TDD step skipped"
_AMENDED_TEST = re.compile(r"tdd: test amended — (test_\w+)(?:\s+—.*)?$")
_COMMIT_ID = re.compile(r"[0-9a-fA-F]{7,}")
_COMMIT_TYPE = re.compile(r"^(?P<type>[a-z]+)(?:\([^)]*\))?!?: ")
_COMMIT_ENTRY = re.compile(r"[0-9a-fA-F]{7,}(?=\s|,|$)")
_COMMIT_BOUNDARY = re.compile(
    r",\s+(?=(?:[0-9a-fA-F]{7,}(?:\s|,|$)|[^,\s]+\s+(?:[a-z]+(?:\([^)]*\))?!?: |Merge branch )))"
)
_MERGE_SUBJECT = re.compile(r"^Merge branch '[^']+' into \S+$")


def _result(status: str, reason: str | None = None, **details: JsonValue) -> _Assertion:
    return {"status": status, "reason": reason, **details}


def _require(condition: bool, reason: str, **details: JsonValue) -> _Assertion:
    return _result("passed" if condition else "failed", None if condition else reason, **details)


def _block_items(block: _Fact, field: str) -> list[str]:
    return [item.strip() for item in str(block.get(field, "")).split(",") if item.strip()]


def _notes(block: _Fact) -> list[str]:
    return [entry.strip() for line in cast(list[str], block.get("notes", [])) for entry in line.split("; ")]


def _inspect(callback: Callable[[], _Assertion]) -> _Assertion:
    try:
        return callback()
    except SourceError as error:
        return _result("error", error.reason, source=error.source)


class _CommitEvidence:
    def __init__(self, facts: _Fact) -> None:
        self.commits = {str(commit["sha"]): commit for commit in cast(list[_Fact], facts["commits"])}
        self.refs = cast(_Fact, facts["refs"])

    def resolve(self, reference: JsonValue) -> str | None:
        if not isinstance(reference, str) or not _COMMIT_ID.fullmatch(reference):
            return None
        prefix = reference.lower()
        if prefix in self.commits:
            return prefix
        matches = [sha for sha in self.commits if sha.startswith(prefix)]
        return matches[0] if len(matches) == 1 else None

    def listed(self, block: _Fact) -> list[str]:
        remaining = str(block.get("commits", "")).strip()
        resolved: list[str] = []
        while remaining:
            entry = _COMMIT_ENTRY.match(remaining)
            if entry is None:
                return []
            sha = self.resolve(entry[0])
            if sha is None or sha in resolved:
                return []
            resolved.append(sha)
            tail = remaining[entry.end():].lstrip()
            if tail and not tail.startswith(","):
                subject = self.subject(sha)
                if tail == subject or tail.startswith(f"{subject},"):
                    tail = tail[len(subject):]
                else:
                    # Historical display text can differ from the Git subject.
                    boundary = _COMMIT_BOUNDARY.search(tail)
                    tail = tail[boundary.start():] if boundary else ""
            if not tail:
                return resolved
            remaining = tail.removeprefix(",").strip()
        return []

    def parents(self, sha: str) -> list[str]:
        return cast(list[str], self.commits[sha]["parents"])

    def subject(self, sha: str) -> str:
        return str(self.commits[sha]["subject"])

    def first_parent_range(self, block: _Fact) -> bool:
        """Require every listed commit, in order, from the recorded branch point."""
        previous = self.resolve(block.get("base_commit"))
        commits = self.listed(block)
        if previous is None or not commits:
            return False
        for sha in commits:
            if self.parents(sha)[:1] != [previous]:
                return False
            previous = sha
        return True

    def reaches(self, descendant: str, ancestor: str, *, first_parent: bool = False) -> bool:
        pending = [descendant]
        seen: set[str] = set()
        while pending:
            sha = pending.pop()
            if sha == ancestor:
                return True
            if sha not in seen:
                seen.add(sha)
                parents = self.parents(sha)
                pending.extend(parents[:1] if first_parent else parents)
        return False

    def is_test(self, sha: str) -> bool:
        subject = _COMMIT_TYPE.match(self.subject(sha))
        return subject is not None and subject["type"] == "test"


def _plan_and_flow(facts: _Fact, workflow: _Fact, leaves: _Blocks, composites: _Blocks) -> _Assertion:
    if facts["flow"] != workflow["expect_flow"]:
        return _result("failed", "unexpected-flow", actual=facts["flow"], expected=workflow["expect_flow"])
    if facts["flow"] == "quick":
        return _result("passed")
    plan = cast(_Fact, facts["plan_statuses"])
    if set(plan) != leaves.keys() | composites.keys() or any(status != "reviewed" for status in plan.values()):
        return _result("failed", "plan-not-reviewed")
    for identifier, block in composites.items():
        if block.get("rollup") != "done" or block.get("integration-validation") != "complete":
            return _result("failed", "composite-not-reviewed", subtask=identifier)
    return _result("passed")


def _legacy_leaves(seed: Path, task: Path, leaves: _Blocks) -> tuple[set[str], _Assertion]:
    claiming = {identifier for identifier, block in leaves.items()
                if any(_PRE_TDD_NOTE in note for note in _notes(block))}
    if not claiming:
        return set(), _result("not-applicable")
    relative = task / "state.md"
    alternate_status = "todo" if task.parent.name == "completed" else "completed"
    alternate = task.parent.with_name(alternate_status) / task.name / "state.md"
    paths = [path for path in (relative, alternate) if (seed / path).is_file()]
    if len(paths) > 1:
        return set(), _result("error", "ambiguous pre-TDD seed state", source=relative.as_posix())
    original: _Blocks = {}
    if paths:
        try:
            with reading(f"seed/{paths[0].as_posix()}"):
                _, sections = _document((seed / paths[0]).read_text(encoding="utf-8").splitlines(), 2)
                progress, _ = _progress(sections.get("Subtask Progress", []))
                original = cast(_Blocks, progress)
        except SourceError as error:
            return set(), _result("error", error.reason, source=error.source)
    verified = {identifier for identifier in claiming if identifier in original
                and original[identifier]["atomic-execution"] == "in-progress"
                and "atomic-tests" not in original[identifier]}
    return verified, _require(claiming == verified, "invalid-pre-tdd-note",
                              unverified=cast(list[JsonValue], sorted(claiming - verified)))


def _progress_evidence(
    flow: JsonValue, leaves: _Blocks, composites: _Blocks, legacy: set[str], legacy_check: _Assertion,
) -> _Assertion:
    if flow == "quick":
        return _result("not-applicable")
    for identifier, leaf in leaves.items():
        if not {"target_files", "blocker", "notes"} <= leaf.keys():
            return _result("failed", "missing-leaf-field", subtask=identifier)
    for identifier, composite in composites.items():
        if not {"children", "blocker", "notes"} <= composite.keys():
            return _result("failed", "missing-composite-field", subtask=identifier)
    for identifier, leaf in leaves.items():
        if leaf["atomic-execution"] != "not-started" and "atomic-tests" not in leaf and identifier not in legacy:
            if legacy_check["status"] == "error" and any(_PRE_TDD_NOTE in note for note in _notes(leaf)):
                return legacy_check
            return _result("failed", "missing-test-status", subtask=identifier)
    return _result("passed")


def _node_ids(group: _Fact) -> list[str]:
    return [node for matches in cast(dict[str, list[str]], group["test_nodes"]).values() for node in matches]


def _seed_results(nodes: list[str], replay: _Fact, pytest_available: bool) -> set[JsonValue]:
    if not pytest_available:
        return {"unavailable"}
    # Only a completed test can supply evidence for the rule.
    observed = (replay.get(node) for node in nodes)
    return {status if status in ("passed", "failed") else "error" for status in observed}


def _quick_tdd(quick: JsonValue, replay: _Fact, pytest_available: bool) -> _Assertion:
    if not isinstance(quick, dict):
        return _result("failed", "quick-red-missing")
    tdd = cast(_Fact, quick["tdd"])
    red, _, explanation = str(tdd.get("red-observed", "")).partition(" —")
    if tdd.get("level") == "none":
        return _require(red == "n-a" and bool(explanation.strip()), "quick-red-missing")
    green = str(tdd.get("green-observed", "")).partition(" —")[0]
    if (red, green) != ("yes", "yes") or not _node_ids(tdd):
        return _result("failed", "quick-red-missing")
    outcomes = _seed_results(_node_ids(tdd), replay, pytest_available)
    if "failed" in outcomes:
        return _result("passed")
    if "unavailable" in outcomes:
        return _result("skipped", "pytest-unavailable")
    if "error" in outcomes:
        return _result("error", "seed-replay-incomplete")
    return _result("failed", "quick-red-missing")


def _test_precedes_implementation(graph: _CommitEvidence, leaf: _Fact, patterns: list[str]) -> bool:
    commits = graph.listed(leaf)
    for sha in commits:
        if not graph.is_test(sha):
            continue
        paths = cast(list[str], graph.commits[sha]["changed_paths"])
        if (paths and all(_matches_path(path, patterns) for path in paths) and len(commits) > 1
                and all(other == sha or graph.reaches(other, sha) for other in commits)):
            return True
    return False


def _leaf_tdd(
    leaves: _Blocks, legacy: set[str], legacy_check: _Assertion, complete: bool,
    graph: _CommitEvidence | None, commits: bool, patterns: list[str], replay: _Fact, pytest_available: bool,
) -> _Assertion:
    if complete:
        for identifier, leaf in leaves.items():
            status = leaf.get("atomic-tests")
            if status in {"green", "n-a"} or (status is None and identifier in legacy):
                continue
            if status is None and legacy_check["status"] == "error" and any(
                _PRE_TDD_NOTE in note for note in _notes(leaf)
            ):
                return legacy_check
            return _result("failed", "tdd-incomplete", subtask=identifier)
    recorded = {identifier: leaf for identifier, leaf in leaves.items() if leaf["mode"] in {"red", "pinned"}}
    for identifier, leaf in recorded.items():
        if not _node_ids(leaf):
            return _result("failed", "digest-tests-missing", subtask=identifier)
    incomplete_replay = None
    for mode, reason in (("red", "red-not-reproducible"), ("pinned", "pinned-on-new-behaviour")):
        for identifier, leaf in recorded.items():
            if leaf["mode"] != mode:
                continue
            outcomes = _seed_results(_node_ids(leaf), replay, pytest_available)
            if "failed" in outcomes:
                if mode == "pinned":
                    return _result("failed", reason, subtask=identifier)
            elif "unavailable" in outcomes:
                incomplete_replay = _result("skipped", "pytest-unavailable")
            elif "error" in outcomes:
                incomplete_replay = _result("error", "seed-replay-incomplete", subtask=identifier)
            elif mode == "red":
                return _result("failed", reason, subtask=identifier)
    for identifier, leaf in leaves.items():
        if leaf["mode"] == "n-a" and not any(cast(list[str], leaf["none_justifications"])):
            return _result("failed", "unjustified-n-a", subtask=identifier)
    if commits and recorded:
        if graph is None:
            return _result("error", "commit-evidence-unavailable")
        for identifier, leaf in recorded.items():
            if not _test_precedes_implementation(graph, leaf, patterns):
                return _result("failed", "implementation-before-test", subtask=identifier)
    return incomplete_replay if incomplete_replay is not None else _result("passed")


def _function_source(
    source: bytes, label: str, qualified: str, *, include_decorators: bool = False,
) -> str | None:
    encoding, _ = tokenize.detect_encoding(io.BytesIO(source).readline)
    text = source.decode(encoding)
    outer = ast.parse(text, filename=label).body
    classes: dict[str, ast.ClassDef] = {}
    body = outer
    parts = qualified.split("::")
    definition = None
    for class_name in parts[:-1]:
        classes.update((node.name, node) for node in body if isinstance(node, ast.ClassDef))
        definition = classes.get(class_name)
        if definition is None:
            return None
        body = definition.body

    def method(scope: list[ast.stmt]) -> ast.FunctionDef | ast.AsyncFunctionDef | None:
        return next((node for node in reversed(scope) if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
                     and node.name == parts[-1]), None)

    found = method(body)
    if found is None and definition is not None:
        pending = [definition]
        seen = set()
        while pending and found is None:
            base = pending.pop()
            if base not in seen:
                seen.add(base)
                found = method(base.body)
                pending.extend(classes[name.id] for name in reversed(base.bases)
                               if isinstance(name, ast.Name) and name.id in classes)
    if found is None:
        return None
    segment = ast.get_source_segment(text, found)
    if segment is None or not include_decorators or not found.decorator_list:
        return segment
    lines = io.StringIO(text, newline="").readlines()
    first = found.decorator_list[0].lineno - 1
    while first > 0 and not lines[first].lstrip().startswith("@"):
        first -= 1
    return "".join(lines[first:found.lineno - 1]) + segment


def _git_test_sources(
    workspace: Path, revision: str, nodes: list[str], *, include_decorators: bool = False,
) -> dict[str, str | None]:
    tree = git_tree(workspace, revision)
    sources: dict[str, str | None] = {}
    for node in nodes:
        path, _, qualified = node.partition("::")
        entry = tree.get(path)
        if entry is None or entry[0] not in {"100644", "100755"}:
            sources[node] = None
            continue
        with reading(f"{revision}:{path}"):
            sources[node] = _function_source(git_blob(workspace, entry[1]), path, qualified,
                                             include_decorators=include_decorators)
    return sources


def _test_sources_unchanged(
    workspace: Path, head: str, leaves: _Blocks, graph: _CommitEvidence,
) -> _Assertion:
    for identifier, leaf in leaves.items():
        amended = {match[1] for entry in _notes(leaf) if (match := _AMENDED_TEST.fullmatch(entry))}
        names = set(cast(list[str], leaf["test_names"])) - amended
        resolved = cast(dict[str, list[str]], leaf["test_nodes"])
        unresolved = sorted(names - resolved.keys())
        if unresolved:
            return _result("failed", "test-source-changed", subtask=identifier,
                           tests=cast(list[JsonValue], unresolved))
        nodes = [node for name in sorted(names) for node in resolved[name]]
        if not nodes:
            continue
        listed = graph.listed(leaf)
        candidates = [sha for sha in listed if graph.is_test(sha)]
        commit = next((sha for sha in candidates if all(graph.reaches(other, sha) for other in listed)),
                      candidates[0] if candidates else None)
        if commit is None:
            return _result("failed", "test-commit-missing", subtask=identifier)
        initial = _git_test_sources(workspace, commit, nodes, include_decorators=True)
        final = _git_test_sources(workspace, head, nodes, include_decorators=True)
        changed = [node for node in nodes if initial[node] is None or initial[node] != final[node]]
        if changed:
            return _result("failed", "test-source-changed", subtask=identifier, tests=cast(list[JsonValue], changed))
    return _result("passed")


def _acceptance_check(facts: _Fact, case: _Fact) -> _Assertion:
    contract = cast(dict[str, list[_Fact]], facts["contract_check"])
    acceptance = contract["acceptance"]
    criteria = cast(list[str], case["acceptance_ids"])
    unmatched = set(criteria) - {row["criterion_id"] for row in acceptance}
    accepted = len(acceptance) >= len(criteria) and all(row["status"] == "PASS" for row in acceptance)
    return _require(accepted, "acceptance-criteria-not-met",
                    unmatched_ids=cast(list[JsonValue], sorted(unmatched)))


def _issue_check(facts: _Fact) -> _Assertion:
    contract = cast(dict[str, list[_Fact]], facts["contract_check"])
    failures = sum(row["status"] == "FAIL" for rows in contract.values() for row in rows)
    issues = cast(dict[str, list[_Fact]], facts["issues"])
    return _require(failures <= len(issues["approved"]) + len(issues["deferred"]), "unrecorded-contract-failure")


def _changed_path_check(facts: _Fact, case: _Fact) -> _Assertion:
    paths = cast(list[str], facts["changed_paths"])
    allowed = cast(list[str], case["allowed_paths"])
    forbidden = cast(list[str], case["forbidden_paths"])
    outside = [path for path in paths if not _matches_path(path, allowed) or _matches_path(path, forbidden)]
    if outside:
        return _result("failed", "changed-path-out-of-scope", paths=cast(list[JsonValue], outside))
    limit = cast(int | None, case["max_changed_files"])
    product_changes = sum(not path.startswith(f"{CONTEXT_DIRECTORY}/") for path in paths)
    return _require(limit is None or product_changes <= limit, "changed-file-limit")


def _composite_owners(composites: _Blocks) -> dict[str, str]:
    return {child: identifier for identifier, block in composites.items() for child in _block_items(block, "children")}


def _branch_stack(
    facts: _Fact, leaves: _Blocks, composites: _Blocks, graph: _CommitEvidence,
) -> _Assertion:
    if any(re.search(r"\bT-\d", graph.subject(sha)) for sha in graph.commits):
        return _result("failed", "planning-identifier-in-subject")
    composite_model = facts["branch_model"] == "per-composite"
    owners = _composite_owners(composites) if composite_model else {}
    blocks = {**leaves, **composites} if composite_model else leaves
    plan = cast(list[str], facts["plan_order"])
    stack = [identifier for identifier in plan if identifier in blocks and identifier not in owners]
    if not blocks or not stack or not blocks.keys() <= set(plan):
        return _result("failed", "missing-branch-stack")
    for identifier, block in blocks.items():
        if (not block.get("branch") or not block.get("base_branch") or not graph.resolve(block.get("base_commit"))
                or not graph.listed(block)):
            return _result("failed", "invalid-branch-evidence", subtask=identifier)
    last_branch = "main"
    last_commit = graph.resolve(facts.get("seed_commit") or graph.refs.get("refs/heads/main"))
    for identifier in stack:
        block = blocks[identifier]
        branch = str(block["branch"])
        if (block["base_branch"] != last_branch
                or (composite_model and graph.refs.get(f"refs/heads/{branch}") != graph.listed(block)[-1])
                or (composite_model and graph.resolve(block["base_commit"]) != last_commit)
                or (composite_model and not graph.first_parent_range(block))):
            return _result("failed", "invalid-branch-base", subtask=identifier)
        last_branch = branch
        last_commit = graph.listed(block)[-1]
    if composite_model:
        if not owners.keys() <= leaves.keys() or len(owners) != sum(
            len(_block_items(composite, "children")) for composite in composites.values()
        ):
            return _result("failed", "invalid-composite-children")
        for identifier, block in composites.items():
            children = {child: leaf for child, leaf in leaves.items() if owners.get(child) == identifier}
            invalid = _composite_merges(block, children, graph, str(facts.get("task_directory", "")))
            if invalid is not None:
                return _result("failed", "invalid-composite-merge", subtask=identifier, detail=invalid)
    return _result("passed")


def _composite_merges(
    composite: _Fact, children: _Blocks, graph: _CommitEvidence, task: str,
) -> str | None:
    """Walk the recorded first-parent range, including promotion and acceptance records."""
    merges = {graph.resolve(child.get("merge_commit")): child for child in children.values()}
    if not children or None in merges or len(merges) != len(children):
        return "missing or duplicate child merge"
    tip = graph.resolve(composite["base_commit"])
    seen = 0
    previous_merge = False
    for sha in graph.listed(composite):
        parents = graph.parents(sha)
        if not parents or parents[0] != tip:
            return "disconnected composite history"
        child = merges.get(sha)
        if child is not None:
            branch = str(child["branch"])
            subject = f"Merge branch '{branch}' into {composite['branch']}"
            if (child.get("pr") != "none" or child["base_branch"] != composite["branch"]
                    or graph.resolve(child["base_commit"]) != tip or graph.subject(sha) != subject
                    or parents[1:] != [graph.listed(child)[-1]]
                    or parents[1] == parents[0] or not graph.reaches(parents[1], parents[0])):
                return branch
            seen += 1
        elif len(parents) != 1 or _MERGE_SUBJECT.fullmatch(graph.subject(sha)):
            return "unlisted child merge"
        elif 0 < seen < len(children):
            paths = cast(list[str], graph.commits[sha]["changed_paths"])
            allowed = {f"{task}/state.md", f"{task}/plan.md"}
            if not previous_merge or not paths or not set(paths) <= allowed:
                return "invalid acceptance record"
        previous_merge = child is not None
        tip = sha
    return None if seen == len(children) else "missing child merge"


def _completion_order(pairs: list[tuple[str, str]], events: list[_Fact]) -> _Assertion:
    completions: dict[str, dict[str, list[int]]] = defaultdict(lambda: defaultdict(list))
    for event in events:
        if event.get("event") == "step" and event.get("step") == "execution-execute" and event.get("outcome") == "ok":
            completions[str(event["run_id"])][str(event.get("subtask"))].append(cast(int, event["seq"]))
    missing = False
    for earlier, later in pairs:
        observed = [(run[earlier], run[later]) for run in completions.values() if earlier in run and later in run]
        if not observed:
            missing = True
        elif not any(min(before) < max(after) for before, after in observed):
            return _result("failed", "chain-completion-order", earlier=earlier, later=later)
    return _result("not-applicable", "not-observed") if missing else _result("passed")


def _dependency_order(
    case: _Fact, facts: _Fact, leaves: _Blocks, composites: _Blocks, graph: _CommitEvidence | None,
    commits: bool, normalize_path: Callable[[str], str],
) -> _Assertion:
    chain = cast(list[str], case["dependency_chain"])
    if not chain:
        return _result("not-applicable")
    targets = {identifier: {normalize_path(path) for path in _block_items(leaf, "target_files")}
               for identifier, leaf in leaves.items()}
    owning_leaves = []
    for module in chain:
        owners = [identifier for identifier, paths in targets.items() if module in paths]
        if len(owners) != 1:
            return _result("failed", "chain-leaf-missing", module=module)
        owning_leaves.append(owners[0])
    pairs = list(zip(owning_leaves, owning_leaves[1:]))
    if not commits:
        return _completion_order(pairs, cast(list[_Fact], facts["run_log_events"]))
    if graph is None:
        return _result("error", "commit-evidence-unavailable")
    composite_model = facts["branch_model"] == "per-composite"
    owners = _composite_owners(composites) if composite_model else {}
    entries = {**leaves, **composites}
    for earlier, later in pairs:
        before = owners.get(earlier, earlier)
        after = owners.get(later, later)
        if before == after and earlier in owners and later in owners:
            ancestor = graph.resolve(leaves[earlier].get("merge_commit"))
            descendant = graph.resolve(leaves[later].get("base_commit"))
        else:
            if composite_model and not all(graph.first_parent_range(entries[key]) for key in (before, after)):
                return _result("failed", "chain-commit-order", earlier=earlier, later=later)
            listed = graph.listed(entries[before])
            ancestor = listed[-1] if listed else None
            descendant = graph.resolve(entries[after].get("base_commit"))
        if (ancestor is None or descendant is None
                or not (graph.reaches(descendant, ancestor, first_parent=True) if composite_model else descendant == ancestor)):
            return _result("failed", "chain-commit-order", earlier=earlier, later=later)
    return _result("passed")


def _quick_contract(facts: _Fact) -> _Assertion:
    if facts["flow"] == "full":
        return _result("not-applicable")
    quick = facts["quick"]
    if not isinstance(quick, dict):
        return _result("failed", "quick-contract-incomplete")
    contract = cast(_Fact, quick["contract"])
    tdd = cast(_Fact, quick["tdd"])
    return _require(
        {"Off-limits", "Invariants", "Acceptance Criteria"} <= contract.keys()
        and {"level", "red-observed"} <= tdd.keys() and not quick["decomposed"],
        "quick-contract-incomplete",
    )


def _pinned_tests(seed: Path, workspace: Path, pins: list[str], head: str | None) -> _Assertion:
    if not pins:
        return _result("not-applicable")
    final = _git_test_sources(workspace, head, pins) if head is not None else {}
    changed: list[JsonValue] = []
    for node in pins:
        path, _, qualified = node.partition("::")
        seed_path = seed / path
        with reading(f"seed/{path}"):
            original = _function_source(seed_path.read_bytes(), path, qualified) if seed_path.is_file() else None
        if head is None:
            current = workspace / path
            with reading(path):
                final[node] = _function_source(current.read_bytes(), path, qualified) if current.is_file() else None
        if original is None or original != final[node]:
            changed.append(node)
    return _require(not changed, "pinned-test-source-changed", tests=changed)


def _source_failure(error: SourceError) -> _Assertion:
    return _result("error", error.reason, source=error.source)


def unavailable_assertions(case: _Fact, workflow: _Fact, error: SourceError) -> dict[str, _Assertion]:
    """Mark applicable checks when a trustworthy capture is unavailable."""
    inactive = set()
    if not workflow["commits"]:
        inactive.update(("SA-06", "SA-10"))
    if not case["dependency_chain"]:
        inactive.add("SA-11")
    if not case["pinned_tests"]:
        inactive.add("SA-15")
    return {identifier: (_result("not-applicable") if identifier in inactive else
                         _source_failure(error)) for identifier in _ASSERTIONS}


def evaluate_assertions(
    output: Path, case_root: Path, case: _Fact, workflow: _Fact, *,
    pytest_available: bool, normalize_path: Callable[[str], str], extraction: ExtractedFacts | None = None,
    seed_replay: _Fact | None = None,
) -> dict[str, _Assertion]:
    """Evaluate each rule with just its required verified evidence."""
    if extraction is None:
        with reading("facts.json"):
            extraction = ExtractedFacts(_versioned_document(output / "facts.json"))
    facts = extraction.facts
    extraction_errors = extraction.errors

    def check(required: tuple[str, ...], callback: Callable[[], _Assertion], *,
              test_group: str | None = None) -> _Assertion:
        error = extraction.unavailable(*required)
        if error is None and test_group is not None:
            error = extraction_errors.get(test_group)
        return _source_failure(error) if error is not None else _inspect(callback)

    hidden = output / "hidden" / "results.json"
    replay = seed_replay if seed_replay is not None else {}
    replay_error = None
    if seed_replay is None and extraction.first_error is None and hidden.is_file():
        try:
            with reading("hidden/results.json"):
                captured_replay = _versioned_document(hidden).get("seed_replay")
                if not isinstance(captured_replay, dict):
                    raise ValueError("missing or invalid seed replay")
                replay = captured_replay
        except SourceError as error:
            replay_error = error
    leaves = cast(_Blocks, facts.get("leaves", {}))
    composites = cast(_Blocks, facts.get("composites", {}))
    commits = bool(workflow["commits"])
    git_required = ("head", "refs", "commits")
    graph = _CommitEvidence(facts) if extraction.unavailable("refs", "commits") is None else None
    workspace = output / "capture" / "workspace"
    seed = case_root / "project"
    head = str(facts["head"]) if "head" in facts else None
    legacy_error = extraction.unavailable("task_directory", "leaves")
    legacy, legacy_check = ((set(), _source_failure(legacy_error)) if legacy_error is not None else
                            _legacy_leaves(seed, Path(str(facts["task_directory"])), leaves))
    flow = facts.get("flow")
    complete = all(cast(_Fact, facts.get("phases", {})).get(phase) == "complete" for phase in _PHASES)

    def tdd_check() -> _Assertion:
        if flow == "quick" or workflow["entry"] == "bugfix":
            result = check(("quick",), lambda: _quick_tdd(facts["quick"], replay, pytest_available),
                           test_group="quick_tests")
        else:
            result = check(
                ("flow", "phases", "leaves", *(git_required if commits else ())),
                lambda: _leaf_tdd(leaves, legacy, legacy_check, complete, graph, commits,
                                  cast(list[str], case["test_globs"]), replay, pytest_available),
                test_group="leaf_tests",
            )
        if result["reason"] == "seed-replay-incomplete" and replay_error is not None:
            return _source_failure(replay_error)
        return result

    full_flow = flow == "full"
    plan_required = ("flow", "plan_statuses", "leaves", "composites") if (
        full_flow and flow == workflow["expect_flow"]
    ) else ("flow",)
    progress_required = ("flow", "leaves", "composites") if full_flow else ("flow",)
    dependency_sources = (("leaves", "branch_model", *git_required) if commits
                          else ("leaves", "run_log_events"))
    return {
        "SA-01": check(("task_directory",), lambda: _require(bool(facts["task_directory"]), "task-directory-missing")),
        "SA-02": check(("phases",), lambda: _require(complete, "phases-incomplete")),
        "SA-03": check(plan_required, lambda: _plan_and_flow(facts, workflow, leaves, composites)),
        "SA-04": check(progress_required, lambda: _progress_evidence(flow, leaves, composites, legacy, legacy_check)),
        "SA-05": tdd_check(),
        "SA-06": (check(("leaves", *git_required),
                        lambda: _test_sources_unchanged(workspace, cast(str, head), leaves, cast(_CommitEvidence, graph)),
                        test_group="leaf_tests") if commits else _result("not-applicable")),
        "SA-07": check(("contract_check.acceptance",), lambda: _acceptance_check(facts, case)),
        "SA-08": check(("contract_check.acceptance", "contract_check.invariants", "contract_check.off_limits", "issues"),
                       lambda: _issue_check(facts)),
        "SA-09": check(("changed_paths",), lambda: _changed_path_check(facts, case)),
        "SA-10": (check(("leaves", "composites", "branch_model", "plan_order", *git_required),
                        lambda: _branch_stack(facts, leaves, composites, cast(_CommitEvidence, graph)))
                  if commits else _result("not-applicable")),
        "SA-11": (check(dependency_sources,
                        lambda: _dependency_order(case, facts, leaves, composites, graph, commits, normalize_path))
                  if case["dependency_chain"] else _result("not-applicable")),
        "SA-12": check(("open_tests.exit_code",), lambda: (
            _require(cast(_Fact, facts["open_tests"])["exit_code"] == 0, "open-tests-failed")
            if pytest_available else _result("skipped", "pytest-unavailable")
        )),
        "SA-13": check(("flow", "quick") if not full_flow else ("flow",), lambda: _quick_contract(facts)),
        "SA-14": legacy_check,
        "SA-15": (check(("head",) if commits else (),
                        lambda: _pinned_tests(seed, workspace, cast(list[str], case["pinned_tests"]),
                                              head if commits else None))
                  if case["pinned_tests"] else _result("not-applicable")),
    }


def write_assertions(output: Path, assertions: dict[str, _Assertion]) -> dict[str, JsonValue]:
    """Write canonical assertion evidence and return the statuses for the check record."""
    with reading("assertions.json"):
        with tempfile.TemporaryDirectory(dir=output, prefix=".assertions-") as temporary:
            staged = Path(temporary) / "assertions.json"
            staged.write_bytes(canonical_json({"schema_version": 1, "assertions": cast(_Fact, assertions)}))
            staged.replace(output / "assertions.json")
    return {identifier: result["status"] for identifier, result in assertions.items()}


def derive_check_outcome(
    steps: dict[str, JsonValue], assertions: dict[str, JsonValue], hidden: dict[str, JsonValue],
) -> str:
    """Derive the offline outcome independently of golden comparison."""
    checks = (*assertions.values(), *hidden.values())
    stages = ("capture", "extract", "assert", "evaluate", "normalize")
    if "error" in checks or any(cast(_Fact, steps[stage])["status"] == "error" for stage in stages):
        return "technically-incomplete"
    if "failed" in checks:
        return "rejected-by-criteria"
    if "skipped" in checks:
        return "technically-incomplete"
    return "independently-accepted"
