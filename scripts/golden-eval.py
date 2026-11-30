#!/usr/bin/env python3
"""Build and inspect offline golden-run references."""

from __future__ import annotations

import argparse
import importlib
import json
import sys
from pathlib import Path
from typing import TYPE_CHECKING, cast

if TYPE_CHECKING:
    from golden_cases import JsonValue

SUCCESS = 0
CHECK_FAILED = 1
INVALID_INPUT = 2
ENVIRONMENT_UNAVAILABLE = 3
NOT_AUTHORIZED = 4
PREFLIGHT_FAILED = 5
STOPPED_BY_POLICY = 6
CANCELLED = 7
INCOMPLETE = 8
EXPERIMENT_BUSY = 9

SOURCE = Path(__file__).resolve().parents[1]


class Parser(argparse.ArgumentParser):
    """Send help and invocation diagnostics to stderr."""

    def error(self, message: str) -> None:
        raise ValueError(message)

    def print_help(self, file=None) -> None:
        super().print_help(sys.stderr if file is None else file)


def _arguments(argv: list[str] | None) -> argparse.Namespace:
    parser = Parser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    build = commands.add_parser("build-reference", help="Build one offline reference")
    build.add_argument("--case", required=True, help="Catalog case name or path to a case directory")
    build.add_argument("--workflow", required=True)
    build.add_argument("--out", required=True, type=Path)
    build.add_argument("--date-base")
    check = commands.add_parser("check", help="Inspect a finished offline workspace")
    check.add_argument("--case", required=True, help="Catalog case name or path to a case directory")
    check.add_argument("--workflow", required=True)
    check.add_argument("--workspace", required=True, type=Path)
    check.add_argument("--run-log", type=Path)
    check.add_argument("--out", type=Path)
    check.add_argument("--update", action="store_true")
    return parser.parse_args(argv)


def _diagnostic(code: int, reason: str, message: str) -> int:
    print(message, file=sys.stderr)
    print(json.dumps({"reason": reason, "schema_version": 1}, sort_keys=True, separators=(",", ":")))
    return code


def _check(case_root: Path, args: argparse.Namespace) -> tuple[int, dict[str, JsonValue]]:
    from golden_capture import SourceError, capture_workspace, evaluator_git_paths, output_directory
    from golden_cases import CASE_CATALOG_PATH, CaseInputError, JsonValue, PYTEST_PROVISIONING, load_case
    from golden_hidden import evaluate_hidden_checks
    from golden_normalize import write_projection
    from golden_semantics import extract_facts

    case = load_case(case_root)
    workflows = cast(dict[str, dict[str, JsonValue]], case["workflows"])
    if args.workflow not in workflows:
        raise CaseInputError("unknown-workflow", f"case {case_root.name} has no workflow {args.workflow!r}")
    workflow = workflows[args.workflow]

    stages = ("launch", "capture", "extract", "assert", "evaluate", "normalize", "compare")
    steps: dict[str, JsonValue] = {stage: {"status": "not-run", "reason": None} for stage in stages}
    record: dict[str, JsonValue] = {"schema_version": 1, "case": case_root.name, "workflow": args.workflow,
                                   "out": str(args.out) if args.out is not None else None, "steps": steps}
    inputs = [SOURCE / CASE_CATALOG_PATH, SOURCE / "tests" / "expected",
              *evaluator_git_paths(SOURCE), case_root, args.workspace]
    if args.run_log is not None:
        inputs.append(args.run_log)
    stage = "capture"
    pytest_available = True
    try:
        out = output_directory(args.out, inputs)
        record["out"] = str(out)
        try:
            importlib.import_module("pytest")
        except ImportError:
            pytest_available = False
            print(f"pytest is unavailable. Provision it with {PYTEST_PROVISIONING}", file=sys.stderr)

        capture_workspace(out / "capture", args.workspace, args.run_log, case_root,
                          cast(list[str], case["test_command"]), pytest_available=pytest_available)
        steps[stage] = {"status": "passed", "reason": None}
        stage = "extract"
        extract_facts(out, case_root, cast(list[str], case["test_globs"]),
                      workflow_entry=cast(str, workflow["entry"]), commits=cast(bool, workflow["commits"]),
                      expect_flow=cast(str, workflow["expect_flow"]))
        steps[stage] = {"status": "passed", "reason": None}
        stage = "evaluate"
        evaluation, error = evaluate_hidden_checks(out, case_root, pytest_available=pytest_available)
        record.update(evaluation)
        if error is not None:
            raise error
        if pytest_available:
            hidden = cast(dict[str, JsonValue], evaluation["hidden"])
            steps[stage] = {"status": "failed" if "failed" in hidden.values() else "passed", "reason": None}
        else:
            steps[stage] = {"status": "skipped", "reason": "pytest-unavailable"}
        stage = "normalize"
        if not pytest_available:
            steps[stage] = {"status": "skipped", "reason": "pytest-unavailable"}
            return ENVIRONMENT_UNAVAILABLE, record
        write_projection(out, case=case_root.name, workflow=args.workflow, workspace=args.workspace)
        steps[stage] = {"status": "passed", "reason": None}
    except SourceError as error:
        steps[stage] = {"status": "error", "source": error.source, "reason": error.reason}
        print(error, file=sys.stderr)
        return (INCOMPLETE if pytest_available else ENVIRONMENT_UNAVAILABLE), record
    return SUCCESS, record


def main(argv: list[str] | None = None) -> int:
    if sys.version_info < (3, 11):
        return _diagnostic(ENVIRONMENT_UNAVAILABLE, "python-unavailable", "Python 3.11 or newer is required")

    sys.path.insert(0, str(SOURCE / "scripts"))
    from golden_cases import (
        CASE_CATALOG_PATH, CaseInputError, EnvironmentUnavailable, WorkspaceLocationError,
        build_reference, canonical_json,
    )

    try:
        try:
            args = _arguments(argv)
        except SystemExit as help_exit:
            if help_exit.code != SUCCESS:
                raise
            print(canonical_json({"help": True, "schema_version": 1}).decode("utf-8"))
            return SUCCESS
        case = Path(args.case)
        if "/" not in args.case:
            case = SOURCE / CASE_CATALOG_PATH / case
        if not (case / "case.json").is_file():
            raise CaseInputError("unknown-case", f"unknown case {args.case!r}")
        if args.command == "check":
            code, result = _check(case, args)
        else:
            code, result = SUCCESS, build_reference(SOURCE, case, args.workflow, args.out, args.date_base)
    except CaseInputError as error:
        return _diagnostic(INVALID_INPUT, error.reason, str(error))
    except WorkspaceLocationError as error:
        return _diagnostic(PREFLIGHT_FAILED, "workspace-location", str(error))
    except (ValueError, OverflowError) as error:
        return _diagnostic(INVALID_INPUT, "invalid-input", str(error))
    except EnvironmentUnavailable as error:
        return _diagnostic(ENVIRONMENT_UNAVAILABLE, "environment-unavailable", str(error))
    except OSError as error:
        reason = "check-incomplete" if args.command == "check" else "reference-incomplete"
        return _diagnostic(INCOMPLETE, reason, str(error))

    print(canonical_json(result).decode("utf-8"))
    return code


if __name__ == "__main__":
    sys.exit(main())
