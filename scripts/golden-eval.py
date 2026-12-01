#!/usr/bin/env python3
"""Build and inspect golden-run references and authorize experiment runs."""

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
    accept = commands.add_parser("accept-expected", help="Accept a reviewed golden candidate")
    accept.add_argument("--candidate", required=True, type=Path)
    accept.add_argument("--reason", required=True)
    accept.add_argument("--reviewed-by", required=True)
    manifest = commands.add_parser("validate-manifest", help="Validate a golden experiment manifest")
    manifest.add_argument("--manifest", type=Path, required=True)
    manifest.add_argument("--print-current", action="store_true")
    approve = commands.add_parser("approve", help="Approve a golden experiment configuration from a terminal")
    approve.add_argument("--manifest", type=Path, required=True)
    approve.add_argument("--approved-by", required=True)
    approve.add_argument("--out", type=Path, required=True)
    run = commands.add_parser("run", help="Run a golden experiment with an approved manifest")
    run.add_argument("--manifest", type=Path)
    run.add_argument("--case")
    run.add_argument("--workflow")
    run.add_argument("--artifact-root", type=Path)
    run.add_argument("--update", action="store_true")
    run.add_argument("--dry-run", action="store_true")
    run.add_argument("--resume", type=Path)
    run.add_argument("--retry-incomplete", action="store_true")
    return parser.parse_args(argv)


def _diagnostic(code: int, reason: str, message: str) -> int:
    print(message, file=sys.stderr)
    print(json.dumps({"reason": reason, "schema_version": 1}, sort_keys=True, separators=(",", ":")))
    return code


def _check(case_root: Path, args: argparse.Namespace) -> tuple[int, dict[str, JsonValue]]:
    from golden_capture import SourceError, capture_workspace, evaluator_git_paths, output_directory
    from golden_cases import CASE_CATALOG_PATH, CaseInputError, JsonValue, PYTEST_PROVISIONING, load_case
    from golden_hidden import evaluate_hidden_checks, prepare_hidden_checks
    from golden_normalize import _path_normalizer, _physical_absolute, compare_projection, write_projection
    from golden_semantics import (
        derive_check_outcome, evaluate_assertions, extract_facts, unavailable_assertions, write_assertions,
    )

    case = load_case(case_root)
    workflows = cast(dict[str, dict[str, JsonValue]], case["workflows"])
    if args.workflow not in workflows:
        raise CaseInputError("unknown-workflow", f"case {case_root.name} has no workflow {args.workflow!r}")
    workflow = workflows[args.workflow]

    stages = ("launch", "capture", "extract", "assert", "evaluate", "normalize", "compare")
    steps: dict[str, JsonValue] = {stage: {"status": "not-run", "reason": None} for stage in stages}
    record: dict[str, JsonValue] = {"schema_version": 1, "case": case_root.name, "workflow": args.workflow,
                                   "out": str(args.out) if args.out is not None else None, "steps": steps,
                                   "workflow_claimed_success": None, "golden": {
                                       "status": "not-run", "expected_sha256": None, "projection_sha256": None,
                                   }}

    def mark_error(stage: str, error: SourceError) -> None:
        steps[stage] = {"status": "error", "source": error.source, "reason": error.reason}
        print(error, file=sys.stderr)

    inputs = [SOURCE / CASE_CATALOG_PATH, SOURCE / "tests" / "expected",
              SOURCE / "output" / "golden" / "candidates",
              *evaluator_git_paths(SOURCE), case_root, args.workspace]
    if args.run_log is not None:
        inputs.append(args.run_log)
    stage = "capture"
    pytest_available = True
    out: Path | None = None
    evidence = None
    extraction = None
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
        extraction = extract_facts(
            out, case_root, cast(list[str], case["test_globs"]),
            workflow_entry=cast(str, workflow["entry"]), commits=cast(bool, workflow["commits"]),
            expect_flow=cast(str, workflow["expect_flow"]),
        )
        if extraction.first_error is None:
            steps[stage] = {"status": "passed", "reason": None}
        else:
            mark_error(stage, extraction.first_error)
    except SourceError as error:
        mark_error(stage, error)
        evidence = unavailable_assertions(case, workflow, error)

    prepared_hidden = None
    preparation_error = None
    if out is not None and extraction is not None and extraction.first_error is None:
        try:
            prepared_hidden = prepare_hidden_checks(out, case_root, pytest_available=pytest_available)
        except SourceError as error:
            preparation_error = error
    if out is not None and extraction is not None:
        try:
            evidence = evaluate_assertions(
                out, case_root, case, workflow, pytest_available=pytest_available,
                normalize_path=_path_normalizer(args.workspace.absolute(), _physical_absolute),
                extraction=extraction,
                seed_replay=dict(prepared_hidden.seed_replay) if prepared_hidden is not None else {},
            )
        except SourceError as error:
            mark_error("assert", error)
            evidence = unavailable_assertions(case, workflow, error)

    assertion_statuses: dict[str, JsonValue] = {}
    if out is not None and evidence is not None:
        phases_status = evidence["SA-02"]["status"]
        if phases_status in {"passed", "failed"}:
            record["workflow_claimed_success"] = phases_status == "passed"
        try:
            assertion_statuses = write_assertions(out, evidence)
            record["assertions"] = assertion_statuses
            first_error = next((value for value in evidence.values() if value["status"] == "error"), None)
            if first_error is not None:
                steps["assert"] = {key: first_error[key] for key in ("status", "reason", "source")
                                   if key in first_error}
            elif "failed" in assertion_statuses.values():
                steps["assert"] = {"status": "failed", "reason": None}
            elif "skipped" in assertion_statuses.values():
                steps["assert"] = {"status": "skipped", "reason": "pytest-unavailable"}
            else:
                steps["assert"] = {"status": "passed", "reason": None}
        except SourceError as error:
            mark_error("assert", error)

    hidden: dict[str, JsonValue] = {}
    if preparation_error is not None:
        mark_error("evaluate", preparation_error)
    elif out is not None and prepared_hidden is not None and assertion_statuses:
        try:
            evaluation, error = evaluate_hidden_checks(out, case_root, prepared_hidden,
                                                       pytest_available=pytest_available)
            record.update(evaluation)
            hidden = cast(dict[str, JsonValue], evaluation["hidden"])
            if error is not None:
                raise error
            if pytest_available:
                steps["evaluate"] = {"status": "failed" if "failed" in hidden.values() else "passed",
                                     "reason": None}
            else:
                steps["evaluate"] = {"status": "skipped", "reason": "pytest-unavailable"}
        except SourceError as error:
            mark_error("evaluate", error)

    if out is not None and cast(dict[str, JsonValue], steps["evaluate"])["status"] in {"passed", "failed", "skipped"}:
        if not pytest_available:
            steps["normalize"] = {"status": "skipped", "reason": "pytest-unavailable"}
        else:
            try:
                write_projection(out, case=case_root.name, workflow=args.workflow, workspace=args.workspace)
                steps["normalize"] = {"status": "passed", "reason": None}
            except SourceError as error:
                mark_error("normalize", error)

    outcome = derive_check_outcome(steps, assertion_statuses, hidden)
    record["outcome"] = outcome
    if out is not None and cast(dict[str, JsonValue], steps["normalize"])["status"] == "passed":
        try:
            comparison, golden, candidate = compare_projection(
                SOURCE, out, case_root, args.workflow, workspace=args.workspace,
                run_log=args.run_log, steps=steps, update=args.update,
            )
            steps["compare"] = comparison
            record["golden"] = golden
            if candidate is not None:
                record["candidate"] = str(candidate)
        except SourceError as error:
            mark_error("compare", error)
            cast(dict[str, JsonValue], record["golden"])["status"] = "error"
    comparison_status = cast(dict[str, JsonValue], steps["compare"])["status"]
    if not pytest_available:
        return ENVIRONMENT_UNAVAILABLE, record
    if outcome == "technically-incomplete" or comparison_status == "error":
        return INCOMPLETE, record
    if outcome == "independently-accepted" and comparison_status == "passed":
        return SUCCESS, record
    return CHECK_FAILED, record


def _accept(args: argparse.Namespace) -> tuple[int, dict[str, JsonValue]]:
    from golden_normalize import CandidateRefused, accept_expected

    try:
        return SUCCESS, accept_expected(
            SOURCE, args.candidate, reason=args.reason, reviewed_by=args.reviewed_by,
        )
    except CandidateRefused as error:
        print(error, file=sys.stderr)
        return CHECK_FAILED, {"schema_version": 1, "reason": "candidate-refused"}


def _validate_manifest(args: argparse.Namespace) -> tuple[int, dict[str, JsonValue]]:
    from golden_cases import EnvironmentUnavailable
    from golden_manifest import ManifestError, current_sources, validate_manifest

    result: dict[str, JsonValue] = {"valid": False, "runnable": False, "missing": [], "errors": []}
    try:
        validation = validate_manifest(args.manifest, source=SOURCE)
        result["missing"] = list(validation.missing)
        if args.print_current:
            result.update(current_sources(validation, source=SOURCE))
    except ManifestError as error:
        print(error, file=sys.stderr)
        result["errors"] = [error.as_json()]
        return INVALID_INPUT, result
    except EnvironmentUnavailable as error:
        print(error, file=sys.stderr)
        result["errors"] = [{"path": "$.sources.source_revision", "reason": "environment-unavailable", "message": str(error)}]
        return ENVIRONMENT_UNAVAILABLE, result
    result.update(valid=True, runnable=validation.runnable)
    return SUCCESS, result


def _confirm_approval(digest: str) -> None:
    from golden_manifest import AuthorizationError

    print(f"Configuration SHA-256 {digest}", file=sys.stderr)
    print("Type the first 12 hexadecimal characters to approve.", file=sys.stderr, flush=True)
    try:
        reply = sys.stdin.readline(14)
    except (OSError, UnicodeError) as error:
        raise AuthorizationError("approval-refused", "the terminal confirmation could not be read") from error
    if reply.removesuffix("\n") != digest[:12]:
        raise AuthorizationError("approval-refused", "the confirmation does not match the configuration hash")


def _approve(args: argparse.Namespace) -> tuple[int, dict[str, JsonValue]]:
    from golden_manifest import AuthorizationError, approve_manifest

    if not (sys.stdin and sys.stdout and sys.stdin.isatty() and sys.stdout.isatty()):
        raise AuthorizationError("approval-refused", "approval requires a terminal on standard input and output")
    return SUCCESS, approve_manifest(args.manifest, args.out, args.approved_by, _confirm_approval, source=SOURCE)


def _run(args: argparse.Namespace) -> tuple[int, dict[str, JsonValue]]:
    from golden_manifest import authorize_run

    authorization = authorize_run(args.manifest, source=SOURCE)
    from golden_runner import ExperimentBusy, PreflightError, prepare_run

    try:
        planned = prepare_run(
            authorization, source=SOURCE, manifest=args.manifest, artifact_root=args.artifact_root,
            case=args.case, workflow=args.workflow, write_experiment=not args.dry_run and args.resume is None,
        )
    except ExperimentBusy as error:
        print(error, file=sys.stderr)
        return EXPERIMENT_BUSY, {"schema_version": 1, "reason": "busy"}
    except PreflightError as error:
        print(error, file=sys.stderr)
        return PREFLIGHT_FAILED, {"schema_version": 1, "reason": error.reason}
    result: dict[str, JsonValue] = {
        "schema_version": 1, "experiment_id": authorization.manifest.document["experiment_id"],
        "authorized": True, "launched": False,
    }
    if args.dry_run:
        return SUCCESS, {**result, **planned}

    print("The manifest is authorized. The experiment runner is unavailable.", file=sys.stderr)
    return ENVIRONMENT_UNAVAILABLE, {**result, "reason": "runner-unavailable"}


def main(argv: list[str] | None = None) -> int:
    if sys.version_info < (3, 11):
        return _diagnostic(ENVIRONMENT_UNAVAILABLE, "python-unavailable", "Python 3.11 or newer is required")

    sys.dont_write_bytecode = True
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
        if args.command == "accept-expected":
            code, result = _accept(args)
        elif args.command == "validate-manifest":
            code, result = _validate_manifest(args)
        elif args.command in ("approve", "run"):
            from golden_manifest import AuthorizationError

            try:
                code, result = _approve(args) if args.command == "approve" else _run(args)
            except AuthorizationError as error:
                return _diagnostic(NOT_AUTHORIZED, error.reason, str(error))
        else:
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
        reason = {
            "check": "check-incomplete", "accept-expected": "acceptance-incomplete",
            "build-reference": "reference-incomplete", "approve": "approval-incomplete", "run": "run-incomplete",
        }[args.command]
        return _diagnostic(INCOMPLETE, reason, str(error))

    print(canonical_json(result).decode("utf-8"))
    return code


if __name__ == "__main__":
    sys.exit(main())
