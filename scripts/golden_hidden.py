"""Evaluate hidden acceptance tests and replay recorded tests against the seed."""

from __future__ import annotations

import shutil
import subprocess
import sys
import time
from collections.abc import Callable, Sequence
from pathlib import Path
from typing import NamedTuple, cast

from golden_capture import SourceError, _copy_tree, private_test_workspace, reading, record_test_command
from golden_cases import (
    JsonValue, _copy_project_file, _project_files, _test_identifier, _versioned_document,
    canonical_json, load_defects, read_json,
)


# Capture pytest's real node IDs and lifecycle reports without parsing terminal output.
_PYTEST_REPORTER = """\
import json
import os
import sys
from pathlib import Path

import pytest


class TestReports:
    def __init__(self, root):
        self.root = root
        self.items = {}

    @pytest.hookimpl(tryfirst=True)
    def pytest_load_initial_conftests(self):
        # Autoload has already been decided. Keep this control out of project code.
        os.environ.pop("PYTEST_DISABLE_PLUGIN_AUTOLOAD", None)

    def pytest_collection_finish(self, session):
        for item in session.items:
            if item.nodeid in self.items:
                raise ValueError(f"duplicate pytest node: {item.nodeid}")
            path = item.path.relative_to(self.root).as_posix()
            classes = [node.name for node in item.listchain() if isinstance(node, pytest.Class)]
            function = getattr(item, "originalname", item.name)
            self.items[item.nodeid] = ("::".join((path, *classes, function)), {})

    def pytest_runtest_logreport(self, report):
        _, phases = self.items[report.nodeid]
        if report.when in phases:
            raise ValueError(f"duplicate pytest report: {report.nodeid} ({report.when})")
        phases[report.when] = report.outcome


destination, root, *arguments = sys.argv[1:]
reports = TestReports(Path(root))
os.environ["PYTEST_DISABLE_PLUGIN_AUTOLOAD"] = "1"
code = pytest.main(arguments, plugins=[reports])
Path(destination).write_text(json.dumps(reports.items), encoding="utf-8")
sys.exit(code)
"""


class _TestEvidence(NamedTuple):
    statuses: dict[str, str]
    problems: list[str]


class _PreparedHiddenChecks(NamedTuple):
    workflow_claimed_success: bool
    defects: dict[str, dict[str, JsonValue]] | SourceError
    seed_replay: dict[str, str]
    replay_error: SourceError | None


_STATUS_PRIORITY = {"passed": 0, "skipped": 1, "error": 2, "failed": 3}


def _phase_status(phases: JsonValue) -> tuple[str, bool]:
    if not isinstance(phases, dict):
        return "error", True
    setup = phases.get("setup")
    call = phases.get("call")
    teardown_passed = phases.get("teardown") == "passed"
    if setup == "passed" and call == "failed":
        return "failed", not teardown_passed
    if teardown_passed:
        if setup == "passed" and call == "passed":
            return "passed", False
        if setup == "skipped" or (setup == "passed" and call == "skipped"):
            return "skipped", True
    return "error", True


def _pytest_statuses(report: JsonValue, expected: set[str], exit_code: int, problems: list[str]) -> _TestEvidence:
    if not isinstance(report, dict):
        problems.append("invalid pytest report")
        report = {}
    statuses: dict[str, str] = {}
    for raw_node, entry in report.items():
        if not isinstance(entry, list) or len(entry) != 2:
            problems.append(f"invalid pytest report for {raw_node}")
            continue
        node, phases = entry
        if not isinstance(node, str) or node not in expected:
            problems.append(f"unmapped pytest node: {raw_node}")
            continue
        status, incomplete = _phase_status(phases)
        if incomplete:
            problems.append(f"pytest did not complete all test phases for {raw_node}")
        if node not in statuses or _STATUS_PRIORITY[status] > _STATUS_PRIORITY[statuses[node]]:
            statuses[node] = status
    if missing := sorted(expected - statuses.keys()):
        problems.append(f"pytest did not report the expected nodes: {', '.join(missing)}")
        statuses.update(dict.fromkeys(missing, "error"))
    if not problems and ("failed" in statuses.values()) != (exit_code == 1):
        problems.append("pytest exit code does not match its reported test results")
    return _TestEvidence(statuses, problems)


def _run_pytest(
    workspace: Path, env: dict[str, str], root: Path, selection: Sequence[str],
    expected: set[str], *, capture: Path, name: str, test_python: str | None,
    command_prefix: tuple[str, ...],
) -> _TestEvidence:
    report = workspace.parent / "pytest-report.json"
    arguments = ["-q", "--rootdir", str(workspace), "--confcutdir", str(workspace.parent)]
    config = workspace / "pyproject.toml"
    if root != workspace and config.is_file():
        arguments.extend(("-c", str(config)))
    argv = [*command_prefix, test_python or sys.executable, "-I", "-B", "-c", _PYTEST_REPORTER,
            str(report), str(root), *arguments, *selection]
    stdout_name, stderr_name = f"{name}.stdout", f"{name}.stderr"
    with ((capture / stdout_name).open("xb") as stdout, (capture / stderr_name).open("xb") as stderr):
        started = time.monotonic_ns()
        result = subprocess.run(argv, cwd=workspace, env=env, stdin=subprocess.DEVNULL,
                                stdout=stdout, stderr=stderr, check=False)
        duration = (time.monotonic_ns() - started) // 1_000_000
    code = result.returncode
    record_test_command(capture, name, {"argv": argv, "duration_ms": duration, "exit_code": code,
                                      "stdout": stdout_name, "stderr": stderr_name})

    problems = []
    if code not in (0, 1):
        problems.append(f"pytest exited with status {code}. See {stdout_name} and {stderr_name}")
    try:
        reported = read_json(report)
    except (OSError, ValueError) as error:
        problems.append(f"could not read pytest report: {error}")
        reported = {}
    return _pytest_statuses(reported, expected, code, problems)


def _hidden_tests(
    capture: Path, case_root: Path, nodes: set[str], *, test_python: str | None,
    command_prefix: tuple[str, ...], temporary_parent: Path | None,
) -> _TestEvidence:
    parent = temporary_parent or capture.parent
    with private_test_workspace(parent, prefix=".hidden-tests-", test_python=test_python) as (workspace, env):
        hidden = workspace.parent / "hidden"
        _copy_tree(capture / "workspace", workspace)
        _copy_tree(case_root / "hidden" / "tests", hidden / "tests")
        return _run_pytest(workspace, env, hidden, [str(hidden / "tests")], nodes,
                           capture=capture, name="hidden_tests", test_python=test_python,
                           command_prefix=command_prefix)


def _replay_nodes(facts: dict[str, JsonValue]) -> set[str]:
    if facts["flow"] == "quick":
        quick = facts["quick"]
        groups = [cast(dict[str, JsonValue], quick["tdd"])] if isinstance(quick, dict) else []
    else:
        leaves = cast(dict[str, dict[str, JsonValue]], facts["leaves"])
        groups = list(leaves.values())
    nodes = {node for group in groups
             for matches in cast(dict[str, list[str]], group["test_nodes"]).values() for node in matches}
    if any(not _test_identifier(node, qualified=True) for node in nodes):
        raise ValueError("invalid test node in the extracted replay facts")
    return nodes


def _replay_tests(
    capture: Path, seed: Path, nodes: set[str], *, test_python: str | None,
    command_prefix: tuple[str, ...], temporary_parent: Path | None,
) -> _TestEvidence:
    if not nodes:
        return _TestEvidence({}, [])
    snapshot = capture / "workspace"
    parent = temporary_parent or capture.parent
    with private_test_workspace(parent, prefix=".seed-replay-", test_python=test_python) as (workspace, env):
        workspace.mkdir()
        for name, source in _project_files(seed.resolve(strict=True)).items():
            _copy_project_file(workspace, name, source, source.read_bytes())
        for name in sorted({node.split("::", 1)[0] for node in nodes}):
            source = (snapshot / name).resolve(strict=True)
            if not source.is_relative_to(snapshot) or not source.is_file():
                raise ValueError(f"replay test file is outside the workspace or not a file: {name}")
            destination = workspace / name
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source, destination)
        return _run_pytest(workspace, env, workspace, [str(workspace / node) for node in sorted(nodes)],
                           nodes, capture=capture, name="seed_replay", test_python=test_python,
                           command_prefix=command_prefix)


def _defect_index(case_root: Path) -> dict[str, dict[str, JsonValue]]:
    defects = cast(list[dict[str, JsonValue]], load_defects(case_root)["defects"])
    return {node: {"defect_id": defect["defect_id"], "severity": defect["severity"]}
            for defect in defects for node in cast(list[str], defect["detected_by"])}


def _test_evidence(
    source: str, expected: set[str], run: Callable[[], _TestEvidence],
) -> tuple[dict[str, str], SourceError | None]:
    try:
        with reading(source):
            evidence = run()
    except SourceError as error:
        return dict.fromkeys(expected, "error"), error
    error = SourceError(source, ". ".join(evidence.problems)) if evidence.problems else None
    return evidence.statuses, error


def prepare_hidden_checks(
    output: Path, case_root: Path, *, pytest_available: bool, test_python: str | None = None,
    command_prefix: tuple[str, ...] = (), temporary_parent: Path | None = None,
) -> _PreparedHiddenChecks:
    """Collect seed replay evidence needed by the assertions."""
    with reading("facts.json"):
        facts = _versioned_document(output / "facts.json")
        phases = facts.get("phases")
        if not isinstance(phases, dict):
            raise ValueError("expected extracted workflow phases")
        claimed = all(phases.get(phase) == "complete" for phase in ("discovery", "execution", "validation"))
        replay_nodes = _replay_nodes(facts)

    try:
        with reading("hidden/defects.json"):
            mapping = _defect_index(case_root)
    except SourceError as failure:
        return _PreparedHiddenChecks(claimed, failure, {}, None)
    if not pytest_available:
        return _PreparedHiddenChecks(claimed, mapping, {}, None)

    capture = output / "capture"
    replay, replay_error = _test_evidence(
        "seed replay", replay_nodes,
        lambda: _replay_tests(capture, case_root / "project", replay_nodes, test_python=test_python,
                              command_prefix=command_prefix, temporary_parent=temporary_parent),
    )
    return _PreparedHiddenChecks(claimed, mapping, replay, replay_error)


def evaluate_hidden_checks(
    output: Path, case_root: Path, prepared: _PreparedHiddenChecks, *, pytest_available: bool,
    test_python: str | None = None, command_prefix: tuple[str, ...] = (),
    temporary_parent: Path | None = None,
) -> tuple[dict[str, JsonValue], SourceError | None]:
    """Evaluate the final workspace and publish all hidden check evidence."""
    hidden = output / "hidden"
    with reading("hidden directory"):
        hidden.mkdir()
    capture = output / "capture"
    claimed = prepared.workflow_claimed_success
    statuses: dict[str, JsonValue] = dict.fromkeys(("HC-1", "HC-2", "HC-3"), "not-run")
    summary: dict[str, JsonValue] = {"hidden": statuses, "workflow_claimed_success": claimed, "missed_defects": []}
    details: dict[str, JsonValue] = {"hidden_tests": {}, "seed_replay": {}, "failed_defects": []}
    errors: dict[str, SourceError] = {}

    mapping = prepared.defects
    if isinstance(mapping, SourceError):
        statuses["HC-1"] = "error"
        errors["HC-1"] = mapping
    elif not pytest_available:
        statuses.update(dict.fromkeys(statuses, "skipped"))
    else:
        hidden_nodes = set(mapping)
        results, hidden_error = _test_evidence(
            "hidden tests", hidden_nodes,
            lambda: _hidden_tests(capture, case_root, hidden_nodes, test_python=test_python,
                                  command_prefix=command_prefix, temporary_parent=temporary_parent),
        )
        failures = {str(mapping[node]["defect_id"]): mapping[node]
                    for node, status in results.items() if status == "failed"}
        defects = [failures[identifier] for identifier in sorted(failures)]
        details["hidden_tests"] = {
            node: {"status": status, **(mapping[node] if status == "failed" else {})}
            for node, status in results.items()
        }
        details["failed_defects"] = cast(list[JsonValue], defects)
        if hidden_error is not None:
            errors["HC-1"] = hidden_error
        statuses["HC-1"] = "error" if hidden_error is not None else "failed" if defects else "passed"
        statuses["HC-3"] = "failed" if defects else statuses["HC-1"]
        summary["missed_defects"] = [{**defect, "source": "hidden"} for defect in defects] if claimed else []

        details["seed_replay"] = dict(prepared.seed_replay)
        statuses["HC-2"] = "passed"
        if prepared.replay_error is not None:
            statuses["HC-2"] = "error"
            errors["HC-2"] = prepared.replay_error
    if errors:
        details["errors"] = {check: {"source": error.source, "reason": error.reason} for check, error in errors.items()}
    with reading("hidden/results.json"):
        (hidden / "results.json").write_bytes(canonical_json({"schema_version": 1, **summary, **details}))
    return summary, next(iter(errors.values()), None)
