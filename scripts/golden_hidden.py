"""Evaluate hidden acceptance tests and replay recorded tests against the seed."""

from __future__ import annotations

import shutil
import subprocess
import sys
from collections.abc import Sequence
from pathlib import Path
from typing import cast

from golden_capture import SourceError, _copy_tree, private_test_workspace, reading
from golden_cases import (
    JsonValue, _copy_project_file, _project_files, _test_identifier, _versioned_document,
    canonical_json, load_defects, read_json,
)


# Capture pytest's real node IDs and lifecycle reports without parsing terminal output.
_PYTEST_REPORTER = """\
import json
import sys
from pathlib import Path

import pytest


class TestReports:
    def __init__(self, root):
        self.root = root
        self.items = {}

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
code = pytest.main(arguments, plugins=[reports])
Path(destination).write_text(json.dumps(reports.items), encoding="utf-8")
sys.exit(code)
"""


def _pytest_statuses(path: Path, expected: set[str], exit_code: int) -> dict[str, str]:
    report = read_json(path)
    if not isinstance(report, dict):
        raise ValueError("invalid pytest report")
    statuses: dict[str, str] = {}
    for raw_node, entry in report.items():
        if not isinstance(entry, list) or len(entry) != 2:
            raise ValueError(f"invalid pytest report for {raw_node}")
        node, phases = entry
        if not isinstance(node, str) or node not in expected:
            raise ValueError(f"unmapped pytest node: {raw_node}")
        if (not isinstance(phases, dict) or phases.get("setup") != "passed"
                or phases.get("teardown") != "passed" or phases.get("call") not in ("passed", "failed")):
            raise ValueError(f"pytest did not record a definitive test result for {raw_node}")
        status = str(phases["call"])
        if statuses.get(node) != "failed":
            statuses[node] = status
    if missing := sorted(expected - statuses.keys()):
        raise ValueError(f"pytest did not report the expected nodes: {', '.join(missing)}")
    if ("failed" in statuses.values()) != (exit_code == 1):
        raise ValueError("pytest exit code does not match its reported test results")
    return statuses


def _run_pytest(
    workspace: Path, env: dict[str, str], root: Path, selection: Sequence[str],
    expected: set[str], log: Path,
) -> dict[str, str]:
    report = workspace.parent / "pytest-report.json"
    arguments = ["-q", "--rootdir", str(workspace), "--confcutdir", str(workspace.parent)]
    config = workspace / "pyproject.toml"
    if root != workspace and config.is_file():
        arguments.extend(("-c", str(config)))
    with (log.with_suffix(".stdout").open("wb") as stdout, log.with_suffix(".stderr").open("wb") as stderr):
        result = subprocess.run(
            [sys.executable, "-I", "-B", "-c", _PYTEST_REPORTER, str(report), str(root),
             *arguments, *selection], cwd=workspace, env=env, stdin=subprocess.DEVNULL,
            stdout=stdout, stderr=stderr, check=False,
        )
    if result.returncode not in (0, 1):
        raise ValueError(f"pytest exited with status {result.returncode}; see {log.name}.stdout and .stderr")
    return _pytest_statuses(report, expected, result.returncode)


def _hidden_tests(output: Path, case_root: Path, snapshot: Path, nodes: set[str]) -> dict[str, str]:
    with private_test_workspace(output, prefix=".hidden-tests-") as (workspace, env):
        hidden = workspace.parent / "hidden"
        _copy_tree(snapshot, workspace)
        _copy_tree(case_root / "hidden" / "tests", hidden / "tests")
        return _run_pytest(workspace, env, hidden, [str(hidden / "tests")], nodes, output / "hidden-tests")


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


def _replay_tests(output: Path, seed: Path, snapshot: Path, nodes: set[str]) -> dict[str, str]:
    if not nodes:
        return {}
    with private_test_workspace(output, prefix=".seed-replay-") as (workspace, env):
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
                           nodes, output / "seed-replay")


def _defect_index(case_root: Path) -> dict[str, dict[str, JsonValue]]:
    defects = cast(list[dict[str, JsonValue]], load_defects(case_root)["defects"])
    return {node: {"defect_id": defect["defect_id"], "severity": defect["severity"]}
            for defect in defects for node in cast(list[str], defect["detected_by"])}


def evaluate_hidden_checks(
    output: Path, case_root: Path, *, pytest_available: bool,
) -> tuple[dict[str, JsonValue], SourceError | None]:
    """Write hidden test evidence and return the evaluation summary and any source error."""
    with reading("facts.json"):
        facts = _versioned_document(output / "facts.json")
        phases = facts.get("phases")
        if not isinstance(phases, dict):
            raise ValueError("expected extracted workflow phases")
        claimed = all(phases.get(phase) == "complete" for phase in ("discovery", "execution", "validation"))
        replay_nodes = _replay_nodes(facts)

    hidden = output / "hidden"
    with reading("hidden directory"):
        hidden.mkdir()
    snapshot = output / "capture" / "workspace"
    statuses: dict[str, JsonValue] = dict.fromkeys(("HC-1", "HC-2", "HC-3"), "not-run")
    summary: dict[str, JsonValue] = {"hidden": statuses, "workflow_claimed_success": claimed, "missed_defects": []}
    details: dict[str, JsonValue] = {"hidden_tests": {}, "seed_replay": {}, "failed_defects": []}

    check = "HC-1"
    error = None
    try:
        with reading("hidden/defects.json"):
            mapping = _defect_index(case_root)
        if not pytest_available:
            statuses.update(dict.fromkeys(statuses, "skipped"))
        else:
            with reading("hidden tests"):
                results = _hidden_tests(hidden, case_root, snapshot, set(mapping))
            failures = {str(mapping[node]["defect_id"]): mapping[node]
                        for node, status in results.items() if status == "failed"}
            defects = [failures[identifier] for identifier in sorted(failures)]
            details["hidden_tests"] = {
                node: {"status": status, **(mapping[node] if status == "failed" else {})}
                for node, status in results.items()
            }
            details["failed_defects"] = cast(list[JsonValue], defects)
            statuses["HC-1"] = statuses["HC-3"] = "failed" if defects else "passed"
            summary["missed_defects"] = [{**defect, "source": "hidden"} for defect in defects] if claimed else []

            check = "HC-2"
            with reading("seed replay"):
                replay = _replay_tests(hidden, case_root / "project", snapshot, replay_nodes)
            details["seed_replay"] = dict(replay)
            statuses[check] = "passed"
    except SourceError as failure:
        statuses[check] = "error"
        error = failure
    with reading("hidden/results.json"):
        (hidden / "results.json").write_bytes(canonical_json({"schema_version": 1, **summary, **details}))
    return summary, error
