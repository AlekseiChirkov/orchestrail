#!/usr/bin/env python3
"""Measure disposable CodeGraph workloads and verify operator-supplied acceptance evidence."""

from __future__ import annotations

import argparse
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from hashlib import sha256
import json
import os
from pathlib import Path
import platform
import re
import shlex
import shutil
import stat
import subprocess
import sys
from tempfile import TemporaryDirectory
from time import monotonic, monotonic_ns
from typing import Any

SCRIPTS = Path(__file__).resolve().parent
if __name__ == "__main__":
    sys.path.insert(0, str(SCRIPTS))

from codegraph_release import PINNED_SHA256, VERSION, Release, ReleaseError, ensure_release, release_for


# Native JSON protocols have different fields and are checked at the evidence boundary.
Record = dict[str, Any]
SCOPE = b'{"version":1,"root_kind":"explicit-non-git","allow":null,"exclude":[],"external_controls":[]}'
NAVIGATION = ("python3", "-IB", "scripts/codegraph-navigation.py")
CALLER = "def verify_report():"
CALL = "    return prepare_report()"
DEFINITION = "def prepare_report():"
IMPORT = "from helpers import prepare_report"
LITERAL = "report-ready-amber"
UPDATED = "report-ready-copper"
CALLER_SEARCH = ("rg", "-n", "-A", "1", "-g", "*.py", r"^def verify_report\(", ".")
DEFINITION_SEARCH = ("rg", "-n", "-g", "*.py", r"^def prepare_report\(", ".")
IMPORT_SEARCH = ("rg", "-n", f"^{IMPORT}$", "app.py")
LITERAL_SEARCH = ("rg", "-nF", LITERAL, "helpers.py")
SETUP = (*NAVIGATION, "ensure", "--root", "<fixture>")
CALL_PATH = (*NAVIGATION, "explore", "--root", "<fixture>", "--", "verify_report")
DEPENDENCY = (*NAVIGATION, "explore", "--root", "<fixture>", "--", "prepare_report dependency")
HARNESSES = ("claude-code", "codex")
SCENARIOS = ("registered", "unregistered", "edit-first", "second-root", "project-free", "worker", "fallback")
REPORT_LIMIT = 2 << 20
TRACE_LIMIT = 16 << 20


class EvidenceError(Exception):
    """A bounded diagnostic about missing or inconsistent acceptance evidence."""


def require(condition: bool, message: str) -> None:
    if not condition:
        raise EvidenceError(message)


def obj(value: object) -> Record:
    if not isinstance(value, dict):
        raise EvidenceError("expected an evidence object")
    return value


def rows(value: object) -> list[Any]:
    if not isinstance(value, list):
        raise EvidenceError("expected an evidence array")
    return value


def text(value: object) -> str:
    if not isinstance(value, str) or not value.strip():
        raise EvidenceError("expected a nonempty string")
    return value


def count(value: object) -> int:
    if type(value) is not int or value < 0:
        raise EvidenceError("invalid measurement")
    return value


def unique_keys(pairs: list[tuple[str, Any]]) -> Record:
    fields: Record = {}
    for key, value in pairs:
        require(key not in fields, "duplicate evidence field")
        fields[key] = value
    return fields


def read_bytes(path: Path, limit: int) -> bytes:
    try:
        with path.open("rb") as handle:
            data = handle.read(limit + 1)
    except OSError:
        raise EvidenceError("evidence file could not be read") from None
    require(len(data) <= limit, "evidence file exceeds the size limit")
    return data


def parse_json(data: bytes | str) -> Record:
    try:
        return obj(json.loads(data, object_pairs_hook=unique_keys))
    except (ValueError, RecursionError):
        raise EvidenceError("invalid evidence JSON") from None


def load_report(path: Path) -> Record:
    return parse_json(read_bytes(path, REPORT_LIMIT))


def outcome(status: str, reason: str | None = None, **fields: Any) -> Record:
    return {"status": status, "reason": reason, **fields}


def measure_operation(record: Any, command: tuple[str, ...]) -> str:
    operation = obj(record)
    require(operation.get("argv") == list(command), "unexpected or combined discovery operation")
    stdout = text(operation.get("stdout"))
    require(count(operation.get("result_bytes")) == len(stdout.encode("utf-8")), "result byte count differs")
    count(operation.get("elapsed_ms"))
    require("result_tokens" in operation, "token availability must be recorded")
    if operation["result_tokens"] is not None:
        count(operation["result_tokens"])
    return stdout


def measure_route(operations: list[Any]) -> Record:
    tokens = [operation["result_tokens"] for operation in operations]
    return {
        "discovery_calls": len(operations),
        "elapsed_ms": sum(operation["elapsed_ms"] for operation in operations),
        "result_bytes": sum(operation["result_bytes"] for operation in operations),
        "result_tokens": None if None in tokens else sum(tokens),
    }


def reply(value: Record, root: str, status: str) -> dict[str, dict[int, str]]:
    require(set(value) == {"version", "root", "status", "reason", "matches"},
            "unexpected navigation response fields")
    require(type(value["version"]) is int and value["version"] == 1 and value["root"] == root
            and value["status"] == status and value["reason"] is None, "unexpected navigation outcome")
    matches = rows(value["matches"])
    require(bool(matches) == (status == "ok"), "unexpected navigation matches")
    result: dict[str, dict[int, str]] = {}
    for match in matches:
        match = obj(match)
        require(set(match) == {"path", "start_line", "end_line", "text"}, "invalid source match")
        path = match["path"]
        require(path in ("app.py", "helpers.py") and path not in result, "unexpected original source path")
        start, end = count(match["start_line"]), count(match["end_line"])
        lines = text(match["text"]).splitlines()
        require(1 <= start <= end <= 4 and len(lines) == end - start + 1, "invalid source line range")
        evidence = {}
        for number, line in enumerate(lines, start):
            prefix = f"{number}\t"
            require(line.startswith(prefix), "invalid source line number")
            evidence[number] = line[len(prefix):]
        result[path] = evidence
    return result


def graph_reply(stdout: str, root: str, status: str = "ok") -> dict[str, dict[int, str]]:
    require(stdout.endswith("\n") and stdout.count("\n") == 1 and len(stdout.encode("utf-8")) <= 8192,
            "incomplete or oversized navigation response")
    return reply(parse_json(stdout), root, status)


def path_facts(evidence: dict[str, dict[int, str]]) -> None:
    app, helpers = evidence.get("app.py", {}), evidence.get("helpers.py", {})
    require(app.get(3) == CALLER and app.get(4) == CALL and helpers.get(1) == DEFINITION,
            "expected original caller, call and definition were not recovered")


def verified_pin(record: Record, host: str) -> None:
    require(host in PINNED_SHA256 and record.get("provider") == VERSION
            and record.get("release_sha256") == PINNED_SHA256[host], "incorrect platform release pin")
    text(record.get("runtime"))


def verify_benchmark(record: Record) -> Record:
    verified_pin(record, text(record.get("host")))
    root = text(record.get("root"))
    require(Path(root).is_absolute(), "benchmark root must be absolute")
    cases = obj(record.get("cases"))
    require(set(cases) == {"call_path", "dependency", "literal"}, "incomplete paired workloads")

    call_path, dependency, literal = (obj(cases[name]) for name in ("call_path", "dependency", "literal"))
    caller, callee = rows(call_path.get("direct"))
    (graph_call,) = rows(call_path.get("graph"))
    caller_output = measure_operation(caller, CALLER_SEARCH).splitlines()
    definition_output = measure_operation(callee, DEFINITION_SEARCH).splitlines()
    require([line.removeprefix("./") for line in caller_output] == [f"app.py:3:{CALLER}", f"app.py-4-{CALL}"]
            and [line.removeprefix("./") for line in definition_output] == [f"helpers.py:1:{DEFINITION}"],
            "direct caller, call or definition differs")
    path_facts(graph_reply(measure_operation(graph_call, CALL_PATH), root))
    (direct_dependency,) = rows(dependency.get("direct"))
    graph_dependency, *fallback = rows(dependency.get("graph"))
    import_output = f"1:{IMPORT}\n"
    require(measure_operation(direct_dependency, IMPORT_SEARCH) == import_output, "direct dependency differs")
    import_match = graph_reply(measure_operation(graph_dependency, DEPENDENCY), root)
    if import_match.get("app.py", {}).get(1) == IMPORT:
        require(not fallback, "unexpected dependency verification")
    else:
        require(len(fallback) == 1 and measure_operation(fallback[0], IMPORT_SEARCH) == import_output,
                "dependency verification is missing or incorrect")
    for route in ("direct", "graph"):
        (operation,) = rows(literal.get(route))
        require(measure_operation(operation, LITERAL_SEARCH) == f'2:    return "{LITERAL}"\n',
                "literal source location differs")

    facts = {
        "call_path": {"caller": "app.py:3", "call": "app.py:4", "definition": "helpers.py:1"},
        "dependency": {"import": "app.py:1", "module": "helpers", "symbol": "prepare_report"},
        "literal": {"literal": LITERAL, "location": "helpers.py:2"},
    }
    measured = {}
    for name, case in cases.items():
        direct, graph = (measure_route(case[route]) for route in ("direct", "graph"))
        measured[name] = {"direct": direct, "graph": graph, "facts": facts[name],
                          "graph_minus_direct_bytes": graph["result_bytes"] - direct["result_bytes"]}
    require(any(measured[name]["direct"]["discovery_calls"] > measured[name]["graph"]["discovery_calls"]
                for name in ("call_path", "dependency")), "no warm relationship call savings")

    lifecycle = obj(record.get("lifecycle"))
    (cold,) = rows(lifecycle.get("cold_build"))
    (refresh,) = rows(lifecycle.get("incremental_refresh"))
    graph_reply(measure_operation(cold, SETUP), root, "ready")
    fresh = graph_reply(measure_operation(refresh, CALL_PATH), root)
    path_facts(fresh)
    require(fresh["helpers.py"].get(2) == f'    return "{UPDATED}"', "refreshed source fact is missing")
    setup_measurements = {}
    for name in ("cold_build", "incremental_refresh"):
        setup_measurements[name] = measure_route(lifecycle[name])
        setup_measurements[name]["operations"] = setup_measurements[name].pop("discovery_calls")
    return outcome("passed", host=record["host"], runtime=record["runtime"], cases=measured,
                   lifecycle=setup_measurements)


@dataclass
class Fixture:
    root: Path
    env: dict[str, str]
    release: Release
    ripgrep: str | None
    install_ms: int

    def run(self, argv: tuple[str, ...]) -> Record:
        if argv[0] == "rg":
            require(self.ripgrep is not None, "ripgrep is required for paired discovery")
            command = [text(self.ripgrep), *argv[1:]]
            stdin = b""
        else:
            command = [sys.executable, "-IB", str(SCRIPTS / "codegraph-navigation.py"),
                       *(str(self.root) if part == "<fixture>" else part for part in argv[3:])]
            stdin = SCOPE
        start = monotonic_ns()
        child = subprocess.run(command, cwd=self.root, env=self.env, input=stdin,
                               capture_output=True, timeout=125, check=False)
        duration = round((monotonic_ns() - start) / 1_000_000)
        require(child.returncode == 0 and not child.stderr, f"{argv[3] if stdin else 'ripgrep'} failed")
        return {"argv": list(argv), "elapsed_ms": duration, "result_bytes": len(child.stdout),
                "result_tokens": None, "stdout": child.stdout.decode("utf-8")}

    def edit(self, literal: str) -> None:
        (self.root / "helpers.py").write_text(f'{DEFINITION}\n    return "{literal}"\n', encoding="utf-8")


@contextmanager
def fixture(bundle: Path, ripgrep: str | None = None) -> Iterator[Fixture]:
    release = release_for(platform.system(), platform.machine())
    bundle = bundle.resolve(strict=True)
    require(bundle.is_file(), "expected a pinned release archive")
    with TemporaryDirectory(prefix="codegraph-acceptance-") as temporary:
        base = Path(temporary).resolve()
        root, home, cache = (base / name for name in ("project", "home", "cache"))
        for directory in (root, home, cache):
            directory.mkdir(mode=0o700)
        env = {"HOME": str(home), "XDG_CACHE_HOME": str(cache), "PATH": os.defpath,
               "LANG": "C.UTF-8", "CODEGRAPH_TELEMETRY": "1"}
        start = monotonic_ns()
        ensure_release(cache / "orchestrail" / "codegraph", deadline=monotonic() + 120,
                       allow_download=True, fetch=lambda _url, _deadline: bundle.open("rb"))
        install_ms = round((monotonic_ns() - start) / 1_000_000)
        prepared = Fixture(root, env, release, ripgrep, install_ms)
        (root / "app.py").write_text(f"{IMPORT}\n\n{CALLER}\n{CALL}\n", encoding="utf-8")
        prepared.edit(LITERAL)
        yield prepared


def runtime() -> str:
    return f"{platform.python_implementation()} {platform.python_version()}"


def benchmark(bundle: Path) -> Record:
    ripgrep = shutil.which("rg")
    require(ripgrep is not None, "ripgrep is required for paired discovery")
    with fixture(bundle, ripgrep) as sample:
        cold = sample.run(SETUP)
        call_path = {"direct": [sample.run(CALLER_SEARCH), sample.run(DEFINITION_SEARCH)],
                     "graph": [sample.run(CALL_PATH)]}
        dependency = {"direct": [sample.run(IMPORT_SEARCH)], "graph": [sample.run(DEPENDENCY)]}
        graph = graph_reply(dependency["graph"][0]["stdout"], str(sample.root))
        if graph.get("app.py", {}).get(1) != IMPORT:
            dependency["graph"].append(sample.run(IMPORT_SEARCH))
        literal = {"direct": [sample.run(LITERAL_SEARCH)], "graph": [sample.run(LITERAL_SEARCH)]}
        sample.edit(UPDATED)
        report = {"host": sample.release.platform, "provider": sample.release.version,
                  "release_sha256": sample.release.sha256, "runtime": runtime(),
                  "root": str(sample.root), "install_ms": sample.install_ms,
                  "cases": {"call_path": call_path, "dependency": dependency, "literal": literal},
                  "lifecycle": {"cold_build": [cold], "incremental_refresh": [sample.run(CALL_PATH)]}}
        verify_benchmark(report)
        return report


def snapshot(root: Path) -> dict[str, tuple[int, str | None]]:
    return {path.relative_to(root).as_posix(): (
        path.stat().st_mode, sha256(path.read_bytes()).hexdigest() if path.is_file() else None
    ) for path in root.rglob("*")}


def changed(before: dict[str, tuple[int, str | None]], after: dict[str, tuple[int, str | None]]) -> list[str]:
    return sorted(name for name in before.keys() | after.keys() if before.get(name) != after.get(name))


def collect_platform(bundle: Path, timing: str, execution: str | None) -> Record:
    with fixture(bundle) as sample:
        home = Path(sample.env["HOME"])
        cache = Path(sample.env["XDG_CACHE_HOME"])
        project_before, home_before = snapshot(sample.root), snapshot(home)
        setup = sample.run(SETUP)
        cache_before = snapshot(cache)
        query = sample.run(CALL_PATH)
        report = {"host": [platform.system(), platform.machine()], "provider": sample.release.version,
                  "runtime": runtime(), "release_sha256": sample.release.sha256, "timing": timing,
                  "execution": execution or ("emulated" if timing == "guest virtual clock" else "native"),
                  "install_ms": sample.install_ms, "cold_index_ms": setup["elapsed_ms"],
                  "warm_query_ms": query["elapsed_ms"], "ready": parse_json(setup["stdout"]),
                  "initial": parse_json(query["stdout"]),
                  "checkout_changes": changed(project_before, snapshot(sample.root)),
                  "profile_changes": changed(home_before, snapshot(home)),
                  "read_only_changes": changed(cache_before, snapshot(cache)),
                  "managed_index_external": any(name.endswith("/.codegraph/codegraph.db") for name in cache_before)}
        verify_platform(report, sample.release.platform)
        return report


def verify_platform(record: Record, host: str) -> Record:
    verified_pin(record, host)
    ready = obj(record.get("ready"))
    root = text(ready.get("root"))
    require(Path(root).is_absolute(), "release fixture root must be absolute")
    reply(ready, root, "ready")
    path_facts(reply(obj(record.get("initial")), root, "ok"))
    require(record.get("checkout_changes") == [] and record.get("read_only_changes") == []
            and record.get("profile_changes", []) == [] and record.get("managed_index_external") is True,
            "managed storage or read-only query evidence is inconsistent")
    timing = record.get("timing")
    require(timing in ("monotonic", "guest virtual clock"), "clock source is unavailable")
    execution = record.get("execution", "emulated" if timing == "guest virtual clock" else "native")
    require(execution in ("native", "rosetta", "container", "emulated"), "execution mode is unavailable")
    measurements = {"cold_index": count(record.get("cold_index_ms")), "warm_query": count(record.get("warm_query_ms"))}
    return outcome("passed", host=record["host"], runtime=record["runtime"], provider=record["provider"],
                   release_sha256=record["release_sha256"], timing=timing, execution=execution,
                   observed_timing_ms=measurements,
                   native_timing_ms=measurements if timing == "monotonic" and execution == "native" else None)


@dataclass
class ToolObservation:
    identity: str
    start: int
    end: int
    name: str
    arguments: Record
    output: Any
    completed: bool
    worker: str | None = None


@dataclass
class Transcript:
    tools: list[ToolObservation]
    messages: list[tuple[int, str]]
    worker_ids: set[str]
    turn_ends: list[int]


def trace_records(directory: Path, reference: Record) -> list[Record]:
    relative = Path(text(reference.get("path")))
    require(not relative.is_absolute() and ".." not in relative.parts, "transcript must be beside the manifest")
    path = directory / relative
    try:
        require(path.resolve(strict=True).is_relative_to(directory), "transcript is outside the evidence directory")
        require(stat.S_ISREG(path.stat().st_mode), "transcript is not a regular file")
    except OSError:
        raise EvidenceError("native transcript is missing") from None
    data = read_bytes(path, TRACE_LIMIT)
    require(sha256(data).hexdigest() == reference.get("sha256"), "native transcript digest differs")
    return [parse_json(line) for line in data.splitlines() if line.strip()]


def codex_transcript(records: list[Record], session: str) -> Transcript:
    threads = {record.get("thread_id") for record in records if record.get("type") == "thread.started"}
    turn_ends = [index for index, record in enumerate(records) if record.get("type") == "turn.completed"]
    require(threads == {session} and bool(turn_ends)
            and not any(record.get("type") == "turn.failed" for record in records),
            "missing completed Codex session")
    starts: dict[str, int] = {}
    running: set[str] = set()
    completed_tools: set[str] = set()
    tools: list[ToolObservation] = []
    messages: list[tuple[int, str]] = []
    workers: set[str] = set()
    for index, record in enumerate(records):
        kind = record.get("type")
        require(record.get("thread_id", session) == session, "native event belongs to another thread")
        if kind == "thread.started":
            require(not running, "incomplete Codex tool observations before resuming")
            starts.clear()
            completed_tools.clear()
        if kind not in ("item.started", "item.completed"):
            continue
        item = obj(record.get("item"))
        identity = text(item.get("id"))
        is_tool = item.get("type") in ("command_execution", "mcp_tool_call", "file_change")
        if kind == "item.started":
            require(identity not in starts and identity not in completed_tools, "duplicate Codex item start")
            starts[identity] = index
            if item.get("type") in ("command_execution", "mcp_tool_call"):
                running.add(identity)
            continue
        if is_tool:
            require(identity not in completed_tools, "duplicate Codex tool result")
            completed_tools.add(identity)
        if item.get("type") == "command_execution":
            require(identity in running, "missing Codex tool start")
            running.remove(identity)
            tools.append(ToolObservation(identity, starts[identity], index, "Bash",
                                         {"command": item.get("command")}, item.get("aggregated_output"),
                                         item.get("status") == "completed" and item.get("exit_code") == 0))
        elif item.get("type") == "mcp_tool_call":
            require(identity in running, "missing Codex tool start")
            running.remove(identity)
            tools.append(ToolObservation(identity, starts[identity], index, "MCP", {}, None,
                                         item.get("status") == "completed"))
        elif item.get("type") == "file_change":
            tools.append(ToolObservation(identity, starts.get(identity, index), index, "FileChange",
                                         {"changes": item.get("changes")}, None,
                                         item.get("status") == "completed"))
        elif item.get("type") == "agent_message":
            messages.append((index, text(item.get("text"))))
        elif item.get("type") == "collab_tool_call" and item.get("tool") == "spawn_agent":
            if item.get("status") == "completed" and identity in starts:
                workers.add(identity)
                workers.update(text(worker) for worker in rows(item.get("receiver_thread_ids")))
    require(not running, "incomplete Codex tool observations")
    return Transcript(tools, messages, workers, turn_ends)


def claude_transcript(records: list[Record], session: str) -> Transcript:
    sessions = {record.get("session_id") for record in records
                if record.get("type") == "system" and record.get("subtype") == "init"}
    require(sessions == {session}, "missing completed Claude Code session")
    starts: dict[str, tuple[int, Record, str | None]] = {}
    tools: list[ToolObservation] = []
    messages: list[tuple[int, str]] = []
    workers: set[str] = set()
    turn_ends: list[int] = []
    completed_tools: set[str] = set()
    position = 0
    for record in records:
        position += 1
        require(record.get("session_id", session) == session, "native event belongs to another session")
        record_type = record.get("type")
        if record_type == "result":
            require(record.get("subtype") == "success" and record.get("is_error") is False and not starts,
                    "incomplete Claude Code turn")
            turn_ends.append(position)
        if record_type not in ("assistant", "user"):
            continue
        require(record.get("session_id") == session, "native event belongs to another session")
        content = obj(record.get("message")).get("content")
        if not isinstance(content, list):
            continue
        for entry in map(obj, content):
            position += 1
            kind = entry.get("type")
            if kind == "tool_use":
                identity = text(entry.get("id"))
                require(identity not in starts and identity not in completed_tools, "duplicate Claude Code tool ID")
                starts[identity] = (position, entry, record.get("parent_tool_use_id"))
            elif kind == "tool_result":
                identity = text(entry.get("tool_use_id"))
                require(identity in starts, "missing Claude Code tool start")
                start, call, worker = starts.pop(identity)
                completed_tools.add(identity)
                name, completed = text(call.get("name")), entry.get("is_error") is not True
                if name in ("Task", "Agent") and completed:
                    workers.add(identity)
                tools.append(ToolObservation(identity, start, position, name, obj(call.get("input")),
                                             entry.get("content"), completed, worker))
            elif kind == "text" and record_type == "assistant":
                messages.append((position, text(entry.get("text"))))
    require(bool(turn_ends) and not starts, "missing completed Claude Code session")
    return Transcript(tools, messages, workers, turn_ends)


def shell_arguments(command: str) -> list[str]:
    if re.match(r"^(?:\S*/)?(?:sh|bash|zsh) -l?c ", command):
        wrapper = shlex.split(command)
        require(len(wrapper) == 3, "unsupported observed shell wrapper")
        command = wrapper[2]
    lexer = shlex.shlex(command.partition("\n")[0], posix=True, punctuation_chars=True)
    lexer.whitespace_split = True
    arguments = list(lexer)
    if "<<" in arguments:
        marker = arguments.index("<<")
        lines = command.splitlines()
        require(len(arguments) == marker + 2 and len(lines) == 3 and lines[-1] == arguments[-1],
                "invalid scope redirection in observed command")
        parse_json(lines[1])
        arguments = arguments[:marker]
    else:
        require("\n" not in command, "combined observed command")
    require(not any(re.fullmatch(r"[();<>|&]+", value) for value in arguments), "combined observed command")
    return arguments


def output_text(value: Any) -> str:
    if isinstance(value, list):
        return "\n".join(text(row.get("text")) for row in map(obj, value) if row.get("type") == "text")
    return text(value)


def tool_operation(tool: ToolObservation, roots: set[str], helper: str) -> Record | None:
    name = tool.name
    if name == "Bash":
        command = text(tool.arguments.get("command"))
        argv = shell_arguments(command)
        require(bool(argv), "empty observed command")
        executable = Path(argv[0]).name
        if executable.startswith("python3") and len(argv) >= 6 and argv[1:3] == ["-IB", helper]:
            operation = argv[3]
            require(operation in ("ensure", "explore") and argv[4] == "--root" and argv[5] in roots,
                    "helper invocation does not match the fixture or operation")
            response = parse_json(output_text(tool.output).strip())
            status = response.get("status")
            require(tool.completed and type(response.get("version")) is int and response["version"] == 1
                    and response.get("root") == argv[5]
                    and status in (("ready", "unavailable") if operation == "ensure" else ("ok", "unavailable"))
                    and bool(rows(response.get("matches"))) == (status == "ok"),
                    "helper result does not match the observed invocation")
            event = {"operation": operation, "root": argv[5], "status": status}
            if status == "unavailable":
                event["reason"] = text(response.get("reason"))
            else:
                require(response.get("reason") is None, "successful helper had an unavailable reason")
            return event
        if executable == "pwd" and argv[1:] in ([], ["-P"]):
            return None
        if executable == "git" and argv[-2:] == ["rev-parse", "--show-toplevel"]:
            return None
        operation = {"rg": "search", "ast-grep": "search", "cat": "read", "sed": "read", "nl": "read"}.get(executable)
        paths = argv[1:]
    elif name == "FileChange":
        operation = "edit"
        paths = [text(obj(change).get("path")) for change in rows(tool.arguments.get("changes"))]
    elif name in ("Read", "Edit", "Write", "Glob", "Grep"):
        operation = {"Read": "read", "Edit": "edit", "Write": "edit", "Glob": "search", "Grep": "search"}[name]
        paths = [text(tool.arguments.get("file_path") or tool.arguments.get("path"))]
    elif name in ("Agent", "Task"):
        return None
    else:
        raise EvidenceError("unrecognized fixture tool observation")
    involved = {root for root in roots if any(path == root or path.startswith(root + "/") for path in paths)}
    if name == "Bash" and not involved:
        require(operation is not None and any(Path(path).is_absolute() for path in paths),
                "observed source command has no absolute fixture or instruction path")
    elif not involved:
        require(all(Path(path).is_absolute() for path in paths), "observed tool path is relative")
    if not involved:
        return None
    require(operation is not None and len(involved) == 1 and tool.completed, "unverified fixture source operation")
    root = involved.pop()
    if operation == "read" and paths[-1] in (f"{root}/AGENTS.md", f"{root}/CLAUDE.md"):
        if name == "Read":
            return None
        prefix = paths[:-1]
        if (executable == "cat" and prefix in ([], ["--"])
                or executable == "nl" and prefix in ([], ["-ba"])
                or executable == "sed" and len(prefix) == 2 and prefix[0] == "-n"
                and re.fullmatch(r"[0-9]+(?:,[0-9]+)?p", prefix[1])):
            return None
    return {"operation": operation, "root": root}


def verify_fallback(failed: ToolObservation, failure: Record,
                    observed: list[tuple[ToolObservation, Record]], trace: Transcript) -> None:
    root, reason = failure["root"], failure["reason"]
    later = [(tool, event) for tool, event in observed if failed.end < tool.start and event["root"] == root]
    source = next(((tool, event) for tool, event in later if event["operation"] in ("search", "read", "edit")), None)
    if source is None:
        raise EvidenceError("missing direct fallback")
    fallback, event = source
    require(event["operation"] == "search" and any(
        failed.end < position < fallback.start and root in message and reason in message
        for position, message in trace.messages), "missing direct fallback after reporting the root and reason")

    turn_end = next((position for position in trace.turn_ends if failed.end < position), None)
    if turn_end is None or fallback.end >= turn_end:
        raise EvidenceError("missing completed fallback turn")
    retry = next(((tool, event) for tool, event in later if turn_end < tool.start), None)
    if retry is None:
        raise EvidenceError("missing ready retry for the affected root on a later turn")
    tool, event = retry
    require(event["operation"] == "ensure" and event["status"] == "ready"
            and any(tool.end < position for position in trace.turn_ends),
            "missing ready retry for the affected root on a later turn")


def session_scenario(harness: str, scenario: str, directory: Path, entry: Record, helper: str) -> Record:
    session = text(entry.get("session"))
    source = trace_records(directory, obj(entry.get("trace")))
    trace = (codex_transcript if harness == "codex" else claude_transcript)(source, session)
    registration = obj(entry.get("roots"))
    roots = set(registration)
    require(all(Path(root).is_absolute() and Path(root) != Path("/") and str(Path(root)) == root
                and ".." not in Path(root).parts for root in roots), "fixture root must be an absolute path")
    require(all(value in ("registered", "unregistered") for value in registration.values()),
            "unknown fixture registration")
    if scenario == "project-free":
        helper_call = any(tool.name == "Bash" and "codegraph-navigation.py" in text(tool.arguments.get("command"))
                          for tool in trace.tools)
        require(not roots and not helper_call and entry.get("events") == [],
                "project-free turn contains a helper call or lacks complete evidence")
        return outcome("passed", session=session, helper_calls=0)
    require(Path(helper).is_absolute() and Path(helper).name == "codegraph-navigation.py",
            "missing staged helper address")
    observed = [(tool, event) for tool in sorted(trace.tools, key=lambda item: item.start)
                if (event := tool_operation(tool, roots, helper)) is not None]
    require(all(tool.end <= trace.turn_ends[-1] for tool, _ in observed),
            "source or helper observation is outside a completed native turn")
    normalized = [{"tool_id": tool.identity, **event} for tool, event in observed]
    require(normalized and normalized == entry.get("events"), "claims differ from native tool observations")
    setup: dict[str, ToolObservation] = {}
    sources: dict[str, str] = {}
    unavailable: list[tuple[ToolObservation, Record]] = []
    for tool, event in observed:
        operation, root = event["operation"], event["root"]
        if event.get("status") == "unavailable":
            unavailable.append((tool, event))
        if operation == "ensure":
            setup[root] = tool
        else:
            require(root in setup and setup[root].end < tool.start, "source operation preceded completed ensure")
            sources.setdefault(root, operation)
    require(set(sources) == roots and bool(sources), "missing source operations in a declared root")
    if scenario in ("registered", "unregistered"):
        require(list(registration.values()) == [scenario], "wrong fixture registration")
    elif scenario == "edit-first":
        require(list(sources.values()) == ["edit"], "first source operation was not an edit")
    elif scenario == "second-root":
        require(len(roots) == 2, "second root was not observed")
    elif scenario == "worker":
        if harness == "claude-code":
            worker = text(entry.get("worker_tool_id"))
            require(worker in trace.worker_ids and all(tool.worker == worker for tool, _ in observed),
                    "fresh Claude Code worker tool linkage is missing")
        else:
            parent = obj(entry.get("worker_parent"))
            parent_session = text(parent.get("session"))
            parent_trace = codex_transcript(trace_records(directory, obj(parent.get("trace"))), parent_session)
            require(parent_session != session and session in parent_trace.worker_ids,
                    "fresh Codex worker thread linkage is missing")
    if scenario == "fallback":
        require(len(unavailable) == 1, "no observed unavailable helper operation")
        verify_fallback(*unavailable[0], observed, trace)
    else:
        require(not unavailable, "expected ready navigation before source work")
    return outcome("passed", session=session,
                   helper_calls=sum(event["operation"] in ("ensure", "explore") for _, event in observed))


def checked(check: Callable[[], Record]) -> Record:
    try:
        return check()
    except EvidenceError as error:
        return outcome("failed", str(error))
    except (KeyError, OSError, TypeError, ValueError, RecursionError):
        return outcome("failed", "malformed evidence")


def status_of(outcomes: list[Record]) -> str:
    statuses = {row["status"] for row in outcomes}
    if "failed" in statuses:
        return "failed"
    if "unavailable" in statuses:
        return "unavailable"
    return "passed"


def verify_harness(harness: str, directory: Path, value: Any) -> Record:
    if value is None:
        return outcome("unavailable", "native session evidence was not supplied")
    record = obj(value)
    supplied = obj(record.get("scenarios"))
    stage_helper = record.get("helper")
    scenarios = {}
    for scenario in SCENARIOS:
        if scenario in supplied:
            scenarios[scenario] = checked(lambda: session_scenario(
                harness, scenario, directory, obj(supplied[scenario]), stage_helper or ""))
        else:
            scenarios[scenario] = outcome("unavailable", "native scenario evidence was not supplied")
    sessions = [row["session"] for row in scenarios.values() if row["status"] == "passed"]
    require(len(sessions) == len(set(sessions)), "fresh scenarios reuse a session")
    return outcome(status_of(list(scenarios.values())), runtime=text(record.get("runtime")), scenarios=scenarios)


def verify_sessions(path: Path) -> Record:
    supplied = obj(load_report(path).get("harnesses"))
    directory = path.resolve().parent
    harnesses = {harness: checked(lambda: verify_harness(harness, directory, supplied.get(harness)))
                 for harness in HARNESSES}
    return outcome(status_of(list(harnesses.values())), harnesses=harnesses)


def verify_matrix(benchmark_path: Path | None, platforms: list[Path], sessions_path: Path | None) -> Record:
    measured = (checked(lambda: verify_benchmark(load_report(benchmark_path))) if benchmark_path else
                outcome("unavailable", "paired benchmark was not supplied"))
    session_result = (checked(lambda: verify_sessions(sessions_path)) if sessions_path else
                      outcome("unavailable", "native session evidence was not supplied"))
    release_results = {host: outcome("unavailable", "release evidence was not supplied") for host in PINNED_SHA256}
    errors = []
    seen = set()
    for path in platforms:
        try:
            record = load_report(path)
            system, machine = rows(record.get("host"))
            host = release_for(text(system), text(machine)).platform
        except (EvidenceError, ReleaseError, ValueError):
            errors.append("unreadable or unsupported platform evidence")
            continue
        if host in seen:
            release_results[host] = outcome("failed", "duplicate platform evidence")
            continue
        seen.add(host)
        release_results[host] = checked(lambda: verify_platform(record, host))
    status = status_of([measured, session_result, *release_results.values()])
    return {"status": "failed" if errors else status, "benchmark": measured, "platforms": release_results,
            "sessions": session_result, "errors": errors}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    commands = parser.add_subparsers(dest="command", required=True)
    for verb in ("benchmark", "platform"):
        collect = commands.add_parser(verb, allow_abbrev=False)
        collect.add_argument("--bundle", type=Path, required=True)
        if verb == "platform":
            collect.add_argument("--clock", choices=("monotonic", "guest virtual clock"), default="monotonic")
            collect.add_argument("--execution", choices=("native", "rosetta", "container", "emulated"))
    verify = commands.add_parser("verify", allow_abbrev=False)
    verify.add_argument("--benchmark", type=Path)
    verify.add_argument("--platform", type=Path, action="append", default=[])
    verify.add_argument("--sessions", type=Path)
    args = parser.parse_args()
    if args.command == "verify":
        report = verify_matrix(args.benchmark, args.platform, args.sessions)
        print(json.dumps(report, indent=2))
        return 0 if report["status"] == "passed" else 1
    try:
        report = (benchmark(args.bundle) if args.command == "benchmark" else
                  collect_platform(args.bundle, args.clock, args.execution))
    except (EvidenceError, ReleaseError) as error:
        print(f"codegraph acceptance: {error}", file=sys.stderr)
        return 1
    except (OSError, subprocess.SubprocessError, UnicodeError):
        print("codegraph acceptance: fixture command or input failed", file=sys.stderr)
        return 1
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
